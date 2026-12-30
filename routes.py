import io
import csv
from datetime import datetime, timedelta, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, send_file, jsonify, current_app
from app.models import (
    db, User, CustomerProfile, EmployeeProfile, BankAccount, Transaction,
    Loan, FixedDeposit, Branch, FraudAlert, AuditLog
)
from app.services import FraudService, BackupService, ReportService
from app.utils import login_required, role_required, two_factor_required

admin_bp = Blueprint('admin', __name__)

@admin_bp.before_request
@login_required
@two_factor_required
def enforce_admin():
    pass

@admin_bp.route('/dashboard')
@role_required('admin')
def dashboard():
    total_customers = User.query.filter_by(role='customer').count()
    total_employees = User.query.filter_by(role='employee').count()
    total_accounts = BankAccount.query.count()
    total_deposits = db.session.query(db.func.sum(BankAccount.balance)).scalar() or 0.0
    total_loans = db.session.query(db.func.sum(Loan.principal_amount)).filter_by(status='approved').scalar() or 0.0
    total_fds = db.session.query(db.func.sum(FixedDeposit.deposit_amount)).filter_by(status='active').scalar() or 0.0
    
    open_fraud_alerts = FraudAlert.query.filter_by(status='open').count()
    recent_alerts = FraudAlert.query.order_by(FraudAlert.created_at.desc()).limit(5).all()
    recent_audits = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(6).all()
    
    # Mode breakdown for chart
    modes = ['INTERNAL', 'NEFT', 'RTGS', 'IMPS', 'UPI', 'CASH']
    mode_counts = {m: Transaction.query.filter_by(transfer_mode=m).count() for m in modes}

    return render_template(
        'admin/dashboard.html',
        total_customers=total_customers,
        total_employees=total_employees,
        total_accounts=total_accounts,
        total_deposits=total_deposits,
        total_loans=total_loans,
        total_fds=total_fds,
        open_fraud_alerts=open_fraud_alerts,
        recent_alerts=recent_alerts,
        recent_audits=recent_audits,
        mode_counts=mode_counts
    )


@admin_bp.route('/users')
@role_required('admin')
def users_manage():
    role_filter = request.args.get('role', 'all')
    search = request.args.get('search', '').strip()
    
    query = User.query
    if role_filter != 'all':
        query = query.filter_by(role=role_filter)
    if search:
        query = query.filter(User.username.ilike(f"%{search}%") | User.full_name.ilike(f"%{search}%") | User.email.ilike(f"%{search}%"))

    users = query.order_by(User.created_at.desc()).all()
    branches = Branch.query.filter_by(is_active=True).all()
    return render_template('admin/users_manage.html', users=users, branches=branches, role_filter=role_filter, search=search)


@admin_bp.route('/users/create-employee', methods=['POST'])
@role_required('admin')
def create_employee():
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()
    full_name = request.form.get('full_name', '').strip()
    phone = request.form.get('phone', '').strip()
    password = request.form.get('password', 'Employee@123')
    branch_id = request.form.get('branch_id')
    department = request.form.get('department', 'Operations')
    designation = request.form.get('designation', 'Banking Officer')
    code = f"EMP-{datetime.now().strftime('%H%M%S')}"

    if User.query.filter((User.username == username) | (User.email == email)).first():
        flash("Username or Email already exists.", "danger")
        return redirect(url_for('admin.users_manage'))

    user = User(
        username=username,
        email=email,
        full_name=full_name,
        phone=phone,
        role='employee',
        is_active=True,
        is_verified=True
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    emp_prof = EmployeeProfile(
        user_id=user.id,
        employee_code=code,
        department=department,
        designation=designation,
        branch_id=branch_id
    )
    db.session.add(emp_prof)
    db.session.commit()
    flash(f"Bank Employee {full_name} ({code}) added to staff directory.", "success")
    return redirect(url_for('admin.users_manage'))


@admin_bp.route('/users/<int:user_id>/toggle-status', methods=['POST'])
@role_required('admin')
def toggle_user_status(user_id):
    user = User.query.get(user_id)
    if user and user.role != 'admin':
        user.is_active = not user.is_active
        # Reset lockout if unlocking
        if user.is_active:
            user.failed_logins = 0
            user.locked_until = None
        db.session.commit()
        status_str = "activated" if user.is_active else "deactivated"
        flash(f"User {user.username} has been {status_str}.", "info")
    return redirect(url_for('admin.users_manage'))


@admin_bp.route('/branches', methods=['GET', 'POST'])
@role_required('admin')
def branches():
    if request.method == 'POST':
        branch_code = request.form.get('branch_code', '').strip().upper()
        branch_name = request.form.get('branch_name', '').strip()
        ifsc_code = request.form.get('ifsc_code', '').strip().upper()
        city = request.form.get('city', '').strip()
        state = request.form.get('state', '').strip()
        address = request.form.get('address', '').strip()
        phone = request.form.get('phone', '').strip()

        if Branch.query.filter((Branch.branch_code == branch_code) | (Branch.ifsc_code == ifsc_code)).first():
            flash("Branch code or IFSC code is already assigned.", "warning")
            return redirect(url_for('admin.branches'))

        new_branch = Branch(
            branch_code=branch_code,
            branch_name=branch_name,
            ifsc_code=ifsc_code,
            city=city,
            state=state,
            address=address,
            phone=phone
        )
        db.session.add(new_branch)
        db.session.commit()
        flash(f"Branch {branch_name} ({ifsc_code}) successfully established.", "success")
        return redirect(url_for('admin.branches'))

    all_branches = Branch.query.all()
    return render_template('admin/branches.html', branches=all_branches)


@admin_bp.route('/fraud-monitor')
@role_required('admin')
def fraud_monitor():
    status_filter = request.args.get('status', 'all')
    query = FraudAlert.query
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    alerts = query.order_by(FraudAlert.created_at.desc()).all()
    return render_template('admin/fraud_monitor.html', alerts=alerts, status_filter=status_filter)


@admin_bp.route('/fraud-monitor/<int:alert_id>/resolve', methods=['POST'])
@role_required('admin')
def resolve_fraud(alert_id):
    action = request.form.get('action', 'resolved')
    notes = request.form.get('notes', '')
    admin_user = User.query.get(session['user_id'])
    success, msg = FraudService.resolve_alert(alert_id, admin_user, action, notes)
    if success:
        flash(msg, "success")
    else:
        flash(msg, "danger")
    return redirect(url_for('admin.fraud_monitor'))


@admin_bp.route('/analytics')
@role_required('admin')
def analytics():
    # Transaction volume trends (last 7 days)
    today = datetime.now(timezone.utc).date()
    daily_stats = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_start = datetime.combine(day, datetime.min.time())
        day_end = datetime.combine(day, datetime.max.time())
        
        count = Transaction.query.filter(Transaction.created_at >= day_start, Transaction.created_at <= day_end).count()
        total_vol = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.created_at >= day_start, Transaction.created_at <= day_end
        ).scalar() or 0.0

        daily_stats.append({
            'date': day.strftime('%b %d'),
            'count': count,
            'volume': round(total_vol, 2)
        })

    # Account distribution
    savings_count = BankAccount.query.filter_by(account_type='savings').count()
    current_count = BankAccount.query.filter_by(account_type='current').count()

    # Loan status breakdown
    loan_statuses = ['pending', 'approved', 'rejected', 'disbursed']
    loan_stats = {s: Loan.query.filter_by(status=s).count() for s in loan_statuses}

    return render_template(
        'admin/analytics.html',
        daily_stats=daily_stats,
        savings_count=savings_count,
        current_count=current_count,
        loan_stats=loan_stats
    )


@admin_bp.route('/audit-logs')
@role_required('admin')
def audit_logs():
    export_csv = request.args.get('export') == 'csv'
    query = AuditLog.query.order_by(AuditLog.timestamp.desc())

    if export_csv:
        logs = query.all()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["ID", "Timestamp", "User ID", "Username", "Role", "Action", "IP Address", "Status", "Details"])
        for l in logs:
            writer.writerow([
                l.id,
                l.timestamp.strftime("%Y-%m-%d %H:%M:%S") if l.timestamp else "",
                l.user_id or "",
                l.username or "",
                l.role or "",
                l.action,
                l.ip_address or "",
                l.status,
                l.details or ""
            ])
        buf.seek(0)
        return send_file(io.BytesIO(buf.getvalue().encode('utf-8')), as_attachment=True, download_name=f"audit_logs_{datetime.now().strftime('%Y%m%d')}.csv", mimetype='text/csv')

    logs = query.limit(150).all()
    return render_template('admin/audit_logs.html', logs=logs)


@admin_bp.route('/backup-restore', methods=['GET', 'POST'])
@role_required('admin')
def backup_restore():
    if request.method == 'POST':
        note = request.form.get('note', 'Admin Manual Backup')
        success, msg, fname = BackupService.create_backup(note=note)
        if success:
            flash(f"Success! {msg}", "success")
        else:
            flash(f"Backup failed: {msg}", "danger")
        return redirect(url_for('admin.backup_restore'))

    backups = BackupService.list_backups()
    return render_template('admin/backup_restore.html', backups=backups)


@admin_bp.route('/backup-restore/download/<filename>')
@role_required('admin')
def download_backup(filename):
    backup_dir = BackupService.get_backup_dir()
    import os
    file_path = os.path.join(backup_dir, filename)
    if os.path.exists(file_path):
        return send_file(file_path, as_attachment=True)
    flash("Backup file not found.", "danger")
    return redirect(url_for('admin.backup_restore'))


@admin_bp.route('/reports')
@role_required('admin')
def reports():
    report_type = request.args.get('type')
    fmt = request.args.get('format', 'csv')

    if report_type:
        buf = io.StringIO()
        writer = csv.writer(buf)
        filename = f"{report_type}_{datetime.now().strftime('%Y%m%d')}.csv"

        if report_type == 'customers':
            customers = User.query.filter_by(role='customer').all()
            writer.writerow(["ID", "Username", "Full Name", "Email", "Phone", "KYC Status", "Created At"])
            for c in customers:
                kyc = c.customer_profile.kyc_status if c.customer_profile else "N/A"
                writer.writerow([c.id, c.username, c.full_name, c.email, c.phone, kyc, c.created_at])
        elif report_type == 'transactions':
            txns = Transaction.query.order_by(Transaction.created_at.desc()).all()
            writer.writerow(["Reference", "Account ID", "Type", "Mode", "Amount", "Fee", "Status", "Date"])
            for t in txns:
                writer.writerow([t.txn_reference, t.account_id, t.type, t.transfer_mode, t.amount, t.fee, t.status, t.created_at])
        elif report_type == 'loans':
            loans = Loan.query.order_by(Loan.applied_at.desc()).all()
            writer.writerow(["Reference", "Applicant", "Type", "Principal", "Interest Rate", "Tenure Months", "Monthly EMI", "Status"])
            for l in loans:
                writer.writerow([l.loan_reference, l.applicant.full_name if l.applicant else "", l.loan_type, l.principal_amount, l.interest_rate, l.tenure_months, l.monthly_emi, l.status])
        
        buf.seek(0)
        return send_file(io.BytesIO(buf.getvalue().encode('utf-8')), as_attachment=True, download_name=filename, mimetype='text/csv')

    return render_template('admin/reports.html')
