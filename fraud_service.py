from datetime import datetime, timedelta, timezone
from app.models import db, FraudAlert, Transaction, Notification

class FraudService:
    HIGH_VALUE_THRESHOLD = 50000.0  # ₹50,000
    VELOCITY_TIME_WINDOW_MINUTES = 5
    VELOCITY_TXN_COUNT_THRESHOLD = 3

    @classmethod
    def evaluate_transaction(cls, transaction, account):
        """
        Runs real-time rule-based heuristics on an executed transaction.
        Flags anomalies and creates FraudAlert records if rules are triggered.
        """
        alerts_triggered = []

        # Rule 1: High-Value Transaction Alert
        if transaction.amount >= cls.HIGH_VALUE_THRESHOLD:
            alerts_triggered.append({
                'rule': 'HIGH_VALUE_TRANSACTION',
                'severity': 'HIGH',
                'details': f"Transaction amount ₹{transaction.amount:,.2f} exceeds threshold limit of ₹{cls.HIGH_VALUE_THRESHOLD:,.2f}."
            })

        # Rule 2: Rapid Velocity (Transfer Frequency) Check
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        window_start = now - timedelta(minutes=cls.VELOCITY_TIME_WINDOW_MINUTES)
        
        recent_txns_count = Transaction.query.filter(
            Transaction.account_id == account.id,
            Transaction.created_at >= window_start,
            Transaction.id != transaction.id
        ).count()

        if recent_txns_count >= cls.VELOCITY_TXN_COUNT_THRESHOLD:
            alerts_triggered.append({
                'rule': 'HIGH_TRANSFER_VELOCITY',
                'severity': 'CRITICAL',
                'details': f"Unusual velocity: {recent_txns_count + 1} transactions detected within a {cls.VELOCITY_TIME_WINDOW_MINUTES}-minute window."
            })

        # Rule 3: Rapid Balance Depletion Check (>90% depleted in one shot)
        prior_balance = transaction.balance_after + transaction.amount + transaction.fee
        if prior_balance > 0 and (transaction.amount / prior_balance) >= 0.90:
            alerts_triggered.append({
                'rule': 'RAPID_BALANCE_DEPLETION',
                'severity': 'MEDIUM',
                'details': f"Sudden balance drawdown: Single transfer drained {(transaction.amount / prior_balance) * 100:.1f}% of total account balance."
            })

        # Rule 4: Suspicious Off-Hours Large Transfer (11:00 PM to 05:00 AM)
        txn_hour = datetime.now().hour
        if (txn_hour >= 23 or txn_hour < 5) and transaction.amount >= 25000.0:
            alerts_triggered.append({
                'rule': 'OFF_HOURS_HIGH_VALUE_TRANSFER',
                'severity': 'HIGH',
                'details': f"High-value transfer of ₹{transaction.amount:,.2f} initiated during nocturnal hours ({txn_hour}:00)."
            })

        # Save all alerts to database and trigger notifications
        for alert_data in alerts_triggered:
            alert = FraudAlert(
                transaction_id=transaction.id,
                user_id=account.user_id,
                rule_triggered=alert_data['rule'],
                severity=alert_data['severity'],
                details=alert_data['details'],
                status='open'
            )
            db.session.add(alert)
            
            # If critical or high, mark transaction as flagged
            if alert_data['severity'] in ['HIGH', 'CRITICAL']:
                transaction.status = 'flagged'

            # Notify user about security event
            db.session.add(Notification(
                user_id=account.user_id,
                title="Security Alert on Transaction",
                message=f"A security flag ({alert_data['rule']}) was recorded on Ref {transaction.txn_reference}. Our security desk has been notified.",
                category='security'
            ))

        return len(alerts_triggered) > 0

    @classmethod
    def resolve_alert(cls, alert_id, admin_user, resolution_action, notes=""):
        """Administrator resolves or dismisses a fraud alert."""
        alert = FraudAlert.query.get(alert_id)
        if not alert:
            return False, "Fraud alert not found."
            
        alert.status = resolution_action  # 'resolved', 'dismissed', 'under_review'
        alert.resolved_by_id = admin_user.id
        alert.resolution_notes = notes
        alert.resolved_at = datetime.now(timezone.utc)
        
        # If resolving positively, update associated transaction if applicable
        if resolution_action == 'resolved' and alert.transaction:
            if alert.transaction.status == 'flagged':
                alert.transaction.status = 'completed'

        db.session.commit()
        return True, f"Alert #{alert.id} status updated to '{resolution_action}'."
