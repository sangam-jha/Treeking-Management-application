import os

class Config:
    # Flask application secret keys
    SECRET_KEY = os.environ.get('SECRET_KEY', 'super-secret-key-change-in-production')
    SECURITY_PASSWORD_SALT = os.environ.get('SECURITY_PASSWORD_SALT', 'super-password-salt-change-in-production')

    # SQLAlchemy configuration (SQLite DB created programmatically)
    # NOTE: TMA is SQLite-only per the requirements. Generic platform-injected
    # DATABASE_URL values (e.g. Postgres) are ignored to keep local runs working.
    _env_db_url = os.environ.get('DATABASE_URL', '')
    SQLALCHEMY_DATABASE_URI = _env_db_url if _env_db_url.startswith('sqlite') else 'sqlite:///trekking_management.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Flask-Security-Too configurations
    SECURITY_PASSWORD_HASH = 'bcrypt'
    SECURITY_TOKEN_AUTHENTICATION_HEADER = 'Authentication-Token'
    SECURITY_TOKEN_AUTHENTICATION_KEY = 'auth_token'
    SECURITY_REGISTERABLE = False  # Custom registration handled via API endpoints
    SECURITY_SEND_REGISTER_EMAIL = False
    SECURITY_LOGIN_WITHOUT_CONFIRMATION = True

    # CSRF disabled: pure REST API backend (token auth, no cookie sessions)
    WTF_CSRF_ENABLED = False

    # Redis configuration (caching)
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    CACHE_TTL = 300  # Cache expiry in seconds (5 minutes)

    # Celery configuration (Redis as broker + result backend)
    CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/1')
    CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/2')
    CELERY_TIMEZONE = 'Asia/Kolkata'

    # Flask-Mail configuration (Mock SMTP setup by default, outputs to console or file)
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'localhost')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 8025))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'False').lower() in ('true', '1', 't')
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', None)
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', None)
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@trekapp.com')
