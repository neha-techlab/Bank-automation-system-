import uuid
from datetime import datetime, timedelta, timezone
from app.models import db, FixedDeposit, BankAccount, Transaction, Notification, AuditLog

class FDService:
    # Tiered interest rate structure
    TENURE_RATES = {
        6: 6.0,    # 6 months: 6.0% p.a.
        12: 7.25,  # 1 year: 7.25% p.a.
        24: 7.50,  # 2 years: 7.50% p.a.
        36: 7.75,  # 3 years: 7.75% p.a.
        60: 8.00   # 5 years: 8.00% p.a.
    }

    @classmethod
    def get_rate(cls, tenure_months):
        for tenure in sorted(cls.TENURE_RATES.keys()):
            if tenure_months <= tenure:
                return cls.TENURE_RATES[tenure]
        return 8.00

    @classmethod
    def calculate_maturity(cls, principal, annual_rate, tenure_months):
        """
        Calculate maturity amount with quarterly compounding.
        Formula: A = P * (1 + r/4)^(4 * t) where t = tenure_months / 12
        """
        t = tenure_months / 12.0
        n = 4.0 # quarterly
        r = (annual_rate / 100.0)
        maturity = principal * ((1.0 + (r / n)) ** (n * t))
        return round(maturity, 2)

    @classmethod
    def open_fd(cls, user, account, deposit_amount, tenure_months, auto_renew=False):
        """Open a new Fixed Deposit by debiting the user's active account."""
        if deposit_amount < 5000:
            return False, "Minimum deposit amount for Fixed Deposit is ₹5,000.", None

        if account.balance < deposit_amount:
            return False, f"Insufficient balance in A/C {account.account_number}. Available: ₹{account.balance:,.2f}.", None

        rate = cls.get_rate(tenure_months)
        maturity_amount = cls.calculate_maturity(deposit_amount, rate, tenure_months)
        
        now = datetime.now(timezone.utc)
        # Approximate days: 30 days per month
        maturity_date = now + timedelta(days=int(tenure_months * 30.4))
        
        fd_number = f"FD-{now.strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"

        try:
            # Debit user's account
            account.balance -= deposit_amount
            
            # Record debit transaction
            txn_ref = Transaction.generate_reference()
            txn = Transaction(
                txn_reference=txn_ref,
                account_id=account.id,
                type='transfer',
                transfer_mode='INTERNAL',
                sender_account_no=account.account_number,
                recipient_account_no=fd_number,
                amount=deposit_amount,
                fee=0.0,
                balance_after=account.balance,
                status='completed',
                description=f"Fixed Deposit Opening {fd_number} for {tenure_months} months @ {rate}%"
            )
            db.session.add(txn)

            fd = FixedDeposit(
                fd_number=fd_number,
                user_id=user.id,
                account_id=account.id,
                deposit_amount=deposit_amount,
                interest_rate=rate,
                tenure_months=tenure_months,
                maturity_amount=maturity_amount,
                start_date=now,
                maturity_date=maturity_date,
                auto_renew=auto_renew,
                status='active'
            )
            db.session.add(fd)

            # Notification
            db.session.add(Notification(
                user_id=user.id,
                title="Fixed Deposit Created",
                message=f"FD {fd_number} of ₹{deposit_amount:,.2f} opened at {rate}% p.a. Maturity value: ₹{maturity_amount:,.2f} on {maturity_date.strftime('%d %b %Y')}.",
                category='fd'
            ))

            db.session.commit()
            return True, "Fixed Deposit opened successfully.", fd
        except Exception as e:
            db.session.rollback()
            return False, f"Failed to open Fixed Deposit: {str(e)}", None

    @classmethod
    def liquidate_fd(cls, fd_id, user):
        """Prematurely liquidate or close Fixed Deposit, applying 1% penalty on interest."""
        fd = FixedDeposit.query.filter_by(id=fd_id, user_id=user.id).first()
        if not fd:
            return False, "Fixed deposit not found.", 0.0
            
        if fd.status != 'active':
            return False, f"Fixed deposit is already {fd.status}.", 0.0

        # Premature penalty: 1% reduction in interest rate
        penalized_rate = max(1.0, fd.interest_rate - 1.0)
        # Calculate actual tenure passed
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        start = fd.start_date.replace(tzinfo=None) if fd.start_date.tzinfo else fd.start_date
        days_passed = max(1, (now - start).days)
        months_passed = max(0.5, days_passed / 30.4)
        
        # Payout
        payout = cls.calculate_maturity(fd.deposit_amount, penalized_rate, months_passed)
        # Ensure payout is not lower than principal
        payout = max(fd.deposit_amount, payout)

        account = BankAccount.query.get(fd.account_id)
        if account:
            account.balance += payout
            txn_ref = Transaction.generate_reference()
            txn = Transaction(
                txn_reference=txn_ref,
                account_id=account.id,
                type='fd_credit',
                transfer_mode='INTERNAL',
                sender_account_no=fd.fd_number,
                recipient_account_no=account.account_number,
                amount=payout,
                fee=0.0,
                balance_after=account.balance,
                status='completed',
                description=f"Fixed Deposit Liquidation Payout for {fd.fd_number}"
            )
            db.session.add(txn)

        fd.status = 'closed_early'
        fd.closed_at = datetime.now(timezone.utc)
        fd.final_payout = payout

        db.session.add(Notification(
            user_id=user.id,
            title="FD Liquidated",
            message=f"FD {fd.fd_number} closed. Payout of ₹{payout:,.2f} credited back to A/C {account.account_number if account else ''}.",
            category='fd'
        ))

        db.session.commit()
        return True, f"Fixed Deposit {fd.fd_number} successfully liquidated. Credited ₹{payout:,.2f}.", payout
