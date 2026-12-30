import jwt
import random
from datetime import datetime, timedelta, timezone
from flask import current_app
from app.models import db, User, AuditLog

class AuthService:
    @staticmethod
    def generate_jwt_token(user):
        """Generate JWT access token for API authorization."""
        payload = {
            'sub': str(user.id),
            'username': user.username,
            'role': user.role,
            'exp': datetime.now(timezone.utc) + current_app.config.get('JWT_ACCESS_TOKEN_EXPIRES', timedelta(hours=2)),
            'iat': datetime.now(timezone.utc)
        }
        secret = current_app.config.get('JWT_SECRET_KEY', 'cloud-bank-jwt-token-key-2026-super-secure-32bytes')
        return jwt.encode(payload, secret, algorithm='HS256')

    @staticmethod
    def decode_jwt_token(token):
        """Validate and decode JWT token."""
        secret = current_app.config.get('JWT_SECRET_KEY', 'cloud-bank-jwt-token-key-2026-super-secure-32bytes')
        try:
            payload = jwt.decode(token, secret, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    @staticmethod
    def generate_otp(user):
        """Generate 6-digit OTP valid for 5 minutes and store in user model."""
        otp = f"{random.randint(100000, 999999)}"
        user.current_otp = otp
        user.otp_expiry = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=5)
        db.session.commit()
        return otp

    @staticmethod
    def verify_otp(user, entered_otp):
        """Verify the 6-digit OTP."""
        if not user.current_otp or not user.otp_expiry:
            return False, "No active OTP found. Please request a new one."
        
        if datetime.now(timezone.utc).replace(tzinfo=None) > user.otp_expiry:
            return False, "OTP has expired. Please request a fresh OTP."
        
        if user.current_otp.strip() != entered_otp.strip():
            return False, "Invalid OTP code entered."
        
        # Clear OTP upon successful verification
        user.current_otp = None
        user.otp_expiry = None
        db.session.commit()
        return True, "OTP verified successfully."

    @staticmethod
    def record_login_attempt(user, success=True, ip_address=None, user_agent=None):
        """Handle brute-force prevention and audit logging for logins."""
        if not user:
            AuditLog.create(
                user_id=None,
                username='Unknown',
                role='anonymous',
                action='LOGIN_ATTEMPT',
                ip_address=ip_address,
                user_agent=user_agent,
                status='FAILURE',
                details='Login attempt with non-existent username'
            )
            return
        
        if success:
            user.failed_logins = 0
            user.locked_until = None
            db.session.commit()
            
            audit = AuditLog(
                user_id=user.id,
                username=user.username,
                role=user.role,
                action='USER_LOGIN',
                ip_address=ip_address,
                user_agent=user_agent,
                status='SUCCESS',
                details='Successful user authentication'
            )
            db.session.add(audit)
            db.session.commit()
        else:
            user.failed_logins = (user.failed_logins or 0) + 1
            max_attempts = current_app.config.get('MAX_LOGIN_ATTEMPTS', 5)
            lockout_mins = current_app.config.get('LOCKOUT_MINUTES', 15)
            
            details = f"Failed login attempt ({user.failed_logins}/{max_attempts})"
            if user.failed_logins >= max_attempts:
                user.locked_until = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=lockout_mins)
                details += f" - Account locked for {lockout_mins} minutes due to excessive failed attempts."
            
            audit = AuditLog(
                user_id=user.id,
                username=user.username,
                role=user.role,
                action='FAILED_LOGIN',
                ip_address=ip_address,
                user_agent=user_agent,
                status='FAILURE',
                details=details
            )
            db.session.add(audit)
            db.session.commit()
