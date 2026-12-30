import uuid
from datetime import datetime, timezone
from app.models import db, Loan, BankAccount, Transaction, Notification, AuditLog

class LoanService:
    RATES = {
        'personal': 12.0,   # 12.0% p.a.
        'home': 8.5,        # 8.5% p.a.
        'education': 9.5,   # 9.5% p.a.
        'vehicle': 10.5     # 10.5% p.a.
    }

    @classmethod
    def calculate_emi(cls, principal, annual_rate, tenure_months):
        """
        Calculate Equated Monthly Installment (EMI).
        Formula: E = P * r * (1 + r)^n / ((1 + r)^n - 1)
        where P = principal, r = monthly interest rate, n = tenure in months
        """
        if principal <= 0 or tenure_months <= 0 or annual_rate <= 0:
            return 0.0, 0.0, 0.0

        monthly_rate = (annual_rate / 100.0) / 12.0
        r_term = (1.0 + monthly_rate) ** tenure_months
        emi = principal * monthly_rate * (r_term / (r_term - 1.0))
        total_payable = emi * tenure_months
        total_interest = total_payable - principal
        return round(emi, 2), round(total_payable, 2), round(total_interest, 2)

    @classmethod
    def apply_loan(cls, user, account, loan_type, principal, tenure_months, purpose="Personal needs"):
        """Apply for a loan."""
        if principal < 10000:
            return False, "Minimum loan application amount is ₹10,000.", None
        if tenure_months < 6 or tenure_months > 360:
            return False, "Tenure must be between 6 and 360 months.", None

        rate = cls.RATES.get(loan_type.lower(), 10.0)
        emi, total_payable, total_interest = cls.calculate_emi(principal, rate, tenure_months)
        
        loan_ref = f"LN-{datetime.now().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"
        
        loan = Loan(
            loan_reference=loan_ref,
            user_id=user.id,
            account_id=account.id,
            loan_type=loan_type.lower(),
            principal_amount=principal,
            interest_rate=rate,
            tenure_months=tenure_months,
            monthly_emi=emi,
            total_payable=total_payable,
            total_interest=total_interest,
            purpose=purpose,
            status='pending'
        )
        
        db.session.add(loan)
        
        # Notification
        db.session.add(Notification(
            user_id=user.id,
            title="Loan Application Submitted",
            message=f"Your {loan_type.title()} Loan application for ₹{principal:,.2f} (Ref: {loan_ref}) is under review by Bank Officers.",
            category='loan'
        ))
        
        db.session.commit()
        return True, "Loan application submitted successfully.", loan

    @classmethod
    def review_loan(cls, loan_id, employee_user, action, remarks=""):
        """Bank Employee reviews and approves/rejects a loan."""
        loan = db.session.get(Loan, loan_id)
        if not loan:
            return False, "Loan record not found."
            
        if loan.status not in ['pending', 'under_review']:
            return False, f"Loan is already {loan.status}."

        action = action.lower()
        if action == 'approve':
            loan.status = 'approved'
            loan.approved_at = datetime.now(timezone.utc)
            loan.reviewed_by_id = employee_user.id
            loan.employee_remarks = remarks
            
            # Disburse amount immediately into user's designated account
            account = db.session.get(BankAccount, loan.account_id)
            if account and account.status == 'active':
                account.balance += loan.principal_amount
                txn_ref = Transaction.generate_reference()
                txn = Transaction(
                    txn_reference=txn_ref,
                    account_id=account.id,
                    type='loan_disbursement',
                    transfer_mode='INTERNAL',
                    recipient_account_no=account.account_number,
                    amount=loan.principal_amount,
                    fee=0.0,
                    balance_after=account.balance,
                    status='completed',
                    description=f"Disbursement of {loan.loan_type.title()} Loan {loan.loan_reference}"
                )
                db.session.add(txn)
                loan.status = 'disbursed'
                loan.disbursed_at = datetime.now(timezone.utc)

            db.session.add(Notification(
                user_id=loan.user_id,
                title="Loan Approved & Disbursed!",
                message=f"Congratulations! Your {loan.loan_type.title()} Loan of ₹{loan.principal_amount:,.2f} has been approved and disbursed to A/C {account.account_number if account else ''}.",
                category='loan'
            ))
            
            msg = f"Loan {loan.loan_reference} approved and disbursed."
        elif action == 'reject':
            loan.status = 'rejected'
            loan.reviewed_by_id = employee_user.id
            loan.employee_remarks = remarks
            
            db.session.add(Notification(
                user_id=loan.user_id,
                title="Loan Application Update",
                message=f"Your {loan.loan_type.title()} Loan application {loan.loan_reference} was not approved. Remarks: {remarks or 'Did not meet credit criteria.'}",
                category='loan'
            ))
            msg = f"Loan {loan.loan_reference} rejected."
        else:
            return False, "Invalid review action."

        db.session.commit()
        return True, msg
