import random
from datetime import datetime, timezone
from app.models import db, BankAccount, Transaction, AuditLog, Notification
from .fraud_service import FraudService

class BankingService:
    TRANSFER_FEES = {
        'INTERNAL': 0.0,
        'NEFT': 2.50,
        'RTGS': 15.0,
        'IMPS': 5.0,
        'UPI': 0.0,
        'CASH': 0.0
    }

    MIN_BALANCE = {
        'savings': 1000.0,
        'current': 5000.0
    }

    @staticmethod
    def generate_account_number():
        """Generates a unique 12-digit bank account number."""
        while True:
            prefix = "4020"
            random_digits = "".join([str(random.randint(0, 9)) for _ in range(8)])
            acc_num = prefix + random_digits
            existing = BankAccount.query.filter_by(account_number=acc_num).first()
            if not existing:
                return acc_num

    @classmethod
    def calculate_transfer_fee(cls, mode, amount):
        """Calculate transfer fee based on mode and amount."""
        mode = mode.upper()
        if mode == 'RTGS' and amount < 200000.0:
            # RTGS minimum requirement is 200,000
            return None, "RTGS requires a minimum transfer amount of ₹2,00,000. Use NEFT or IMPS."
        fee = cls.TRANSFER_FEES.get(mode, 0.0)
        return fee, None

    @classmethod
    def deposit(cls, account, amount, description="Cash Deposit", ip_address=None):
        """Process deposit into account."""
        if amount <= 0:
            return False, "Deposit amount must be strictly greater than zero.", None
        
        if account.status != 'active':
            return False, f"Account is currently {account.status}. Cannot deposit funds.", None

        try:
            account.balance += amount
            txn_ref = Transaction.generate_reference()
            
            txn = Transaction(
                txn_reference=txn_ref,
                account_id=account.id,
                type='deposit',
                transfer_mode='CASH',
                recipient_account_no=account.account_number,
                amount=amount,
                fee=0.0,
                balance_after=account.balance,
                status='completed',
                description=description,
                ip_address=ip_address
            )
            db.session.add(txn)
            
            # Create in-app notification
            notif = Notification(
                user_id=account.user_id,
                title="Funds Deposited",
                message=f"₹{amount:,.2f} successfully deposited into {account.account_type.title()} A/C {account.account_number[-4:]}. Balance: ₹{account.balance:,.2f}.",
                category='transaction'
            )
            db.session.add(notif)
            
            audit = AuditLog(
                user_id=account.user_id,
                username=account.user.username if account.user else 'SYSTEM',
                role=account.user.role if account.user else 'customer',
                action='DEPOSIT',
                ip_address=ip_address,
                status='SUCCESS',
                details=f"Deposited ₹{amount} into A/C {account.account_number}. Ref: {txn_ref}"
            )
            db.session.add(audit)
            db.session.commit()
            return True, "Deposit completed successfully.", txn
        except Exception as e:
            db.session.rollback()
            return False, f"Database transaction failed: {str(e)}", None

    @classmethod
    def withdraw(cls, account, amount, description="ATM / Cash Withdrawal", ip_address=None):
        """Process withdrawal from account."""
        if amount <= 0:
            return False, "Withdrawal amount must be greater than zero.", None
        
        if account.status != 'active':
            return False, f"Account is currently {account.status}. Cannot withdraw.", None
            
        min_req = cls.MIN_BALANCE.get(account.account_type, 1000.0)
        if (account.balance - amount) < 0:
            return False, f"Insufficient funds. Current balance: ₹{account.balance:,.2f}.", None

        try:
            account.balance -= amount
            txn_ref = Transaction.generate_reference()
            
            txn = Transaction(
                txn_reference=txn_ref,
                account_id=account.id,
                type='withdrawal',
                transfer_mode='CASH',
                sender_account_no=account.account_number,
                amount=amount,
                fee=0.0,
                balance_after=account.balance,
                status='completed',
                description=description,
                ip_address=ip_address
            )
            db.session.add(txn)
            
            notif = Notification(
                user_id=account.user_id,
                title="Funds Withdrawn",
                message=f"₹{amount:,.2f} withdrawn from {account.account_type.title()} A/C {account.account_number[-4:]}. Remaining balance: ₹{account.balance:,.2f}.",
                category='transaction'
            )
            db.session.add(notif)

            audit = AuditLog(
                user_id=account.user_id,
                username=account.user.username if account.user else 'SYSTEM',
                role=account.user.role if account.user else 'customer',
                action='WITHDRAWAL',
                ip_address=ip_address,
                status='SUCCESS',
                details=f"Withdrew ₹{amount} from A/C {account.account_number}. Ref: {txn_ref}"
            )
            db.session.add(audit)
            db.session.commit()
            return True, "Withdrawal completed successfully.", txn
        except Exception as e:
            db.session.rollback()
            return False, f"Withdrawal transaction failed: {str(e)}", None

    @classmethod
    def transfer(cls, sender_account, recipient_account_no, recipient_name, recipient_ifsc, amount, mode='INTERNAL', description="Fund Transfer", ip_address=None):
        """Execute fund transfer with fee calculation, atomic ledger updates, and fraud engine evaluation."""
        if amount <= 0:
            return False, "Transfer amount must be strictly greater than zero.", None
            
        if sender_account.status != 'active':
            return False, f"Your account is currently {sender_account.status}.", None

        if sender_account.account_number == recipient_account_no:
            return False, "Sender and recipient accounts cannot be the same.", None

        mode = mode.upper()
        fee, err = cls.calculate_transfer_fee(mode, amount)
        if err:
            return False, err, None
            
        total_deduction = amount + fee
        if sender_account.balance < total_deduction:
            return False, f"Insufficient balance. Transfer requires ₹{total_deduction:,.2f} (including ₹{fee:,.2f} fee), but balance is ₹{sender_account.balance:,.2f}.", None

        # Check daily transfer limit
        if amount > sender_account.daily_transfer_limit:
            return False, f"Transfer exceeds your daily limit of ₹{sender_account.daily_transfer_limit:,.2f}.", None

        # Check internal destination account if matching
        internal_recipient = BankAccount.query.filter_by(account_number=recipient_account_no).first()

        try:
            # Deduct from sender
            sender_account.balance -= total_deduction
            txn_ref = Transaction.generate_reference()
            
            sender_txn = Transaction(
                txn_reference=txn_ref,
                account_id=sender_account.id,
                type='transfer',
                transfer_mode=mode,
                sender_account_no=sender_account.account_number,
                recipient_account_no=recipient_account_no,
                recipient_name=recipient_name,
                recipient_ifsc=recipient_ifsc,
                amount=amount,
                fee=fee,
                balance_after=sender_account.balance,
                status='completed',
                description=f"{mode} to {recipient_name} ({recipient_account_no}): {description}",
                ip_address=ip_address
            )
            db.session.add(sender_txn)

            # Credit internal recipient if within bank
            if internal_recipient and internal_recipient.status == 'active':
                internal_recipient.balance += amount
                recipient_txn_ref = Transaction.generate_reference()
                recipient_txn = Transaction(
                    txn_reference=recipient_txn_ref,
                    account_id=internal_recipient.id,
                    type='transfer',
                    transfer_mode=mode,
                    sender_account_no=sender_account.account_number,
                    recipient_account_no=recipient_account_no,
                    recipient_name=sender_account.user.full_name,
                    amount=amount,
                    fee=0.0,
                    balance_after=internal_recipient.balance,
                    status='completed',
                    description=f"Received via {mode} from {sender_account.user.full_name}: {description}",
                    ip_address=ip_address
                )
                db.session.add(recipient_txn)
                
                # Notification to recipient
                db.session.add(Notification(
                    user_id=internal_recipient.user_id,
                    title="Funds Received",
                    message=f"Received ₹{amount:,.2f} from {sender_account.user.full_name} via {mode}. Ref: {recipient_txn_ref}.",
                    category='transaction'
                ))

            # Notification to sender
            db.session.add(Notification(
                user_id=sender_account.user_id,
                title="Transfer Successful",
                message=f"Transferred ₹{amount:,.2f} to {recipient_name} via {mode}. Ref: {txn_ref}. Fee: ₹{fee:,.2f}.",
                category='transaction'
            ))

            audit = AuditLog(
                user_id=sender_account.user_id,
                username=sender_account.user.username,
                role='customer',
                action='TRANSFER',
                ip_address=ip_address,
                status='SUCCESS',
                details=f"{mode} transfer ₹{amount} to {recipient_account_no}. Ref: {txn_ref}"
            )
            db.session.add(audit)
            db.session.flush()

            # Execute real-time fraud detection engine
            FraudService.evaluate_transaction(sender_txn, sender_account)

            db.session.commit()
            return True, "Fund transfer completed successfully.", sender_txn
        except Exception as e:
            db.session.rollback()
            return False, f"Transfer transaction failed: {str(e)}", None
