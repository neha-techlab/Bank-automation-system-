import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Base Configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'cloud-bank-super-secret-key-2026-secure-enterprise')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'cloud-bank-jwt-token-key-2026-super-secure-32bytes')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=1)
    
    # Database configuration - defaults to SQLite, seamlessly switches to Postgres/MySQL via DATABASE_URL
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f"sqlite:///{os.path.join(BASE_DIR, 'cloud_bank.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Storage configuration
    CLOUD_PROVIDER = os.environ.get('CLOUD_PROVIDER', 'local')  # 'local', 'aws', 'azure', 'gcp'
    STORAGE_DIR = os.path.join(BASE_DIR, 'uploads')
    AWS_S3_BUCKET = os.environ.get('AWS_S3_BUCKET', 'cloud-bank-storage')
    AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID', '')
    AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY', '')
    AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
    AZURE_STORAGE_CONNECTION_STRING = os.environ.get('AZURE_STORAGE_CONNECTION_STRING', '')
    AZURE_CONTAINER_NAME = os.environ.get('AZURE_CONTAINER_NAME', 'bank-documents')
    GCP_STORAGE_BUCKET = os.environ.get('GCP_STORAGE_BUCKET', 'bank-cloud-storage')
    
    # Backups directory
    BACKUP_DIR = os.path.join(BASE_DIR, 'backups')
    
    # Security parameters
    MAX_LOGIN_ATTEMPTS = 5
    LOCKOUT_MINUTES = 15
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Bank Defaults
    DEFAULT_BRANCH_CODE = "BR-001"
    BANK_NAME = "Apex Cloud Bank"
    BANK_IFSC_PREFIX = "APEX00"

class DevelopmentConfig(Config):
    DEBUG = True

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False

class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True

config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
