import os
from dotenv import load_dotenv

load_dotenv()

DEFAULT_LOCAL_ORIGINS = (
    'http://localhost:4200',
    'http://127.0.0.1:4200',
)

# Dominios de producción del frontend en Vercel. Se mantienen siempre en la
# allowlist para que un cambio de dominio en Vercel no vuelva a romper CORS.
PRODUCTION_FRONTEND_ORIGINS = (
    'https://carlosjsanchez.vercel.app',
    'https://carlosjsanchezdev.vercel.app',
)


def _bool_env(name, default=False):
    return os.getenv(name, str(default)).lower() == 'true'


def _cors_origins():
    """Orígenes permitidos.

    Combina CORS_ORIGINS, FRONTEND_URL y los dominios de producción conocidos.
    Antes CORS_ORIGINS tenía prioridad exclusiva sobre FRONTEND_URL, lo que
    dejaba fuera al frontend si CORS_ORIGINS conservaba un dominio viejo.
    """
    candidates = list(PRODUCTION_FRONTEND_ORIGINS)

    raw = os.getenv('CORS_ORIGINS')
    if raw:
        candidates += raw.split(',')

    frontend_url = os.getenv('FRONTEND_URL')
    if frontend_url:
        candidates.append(frontend_url)

    if not candidates:
        candidates = list(DEFAULT_LOCAL_ORIGINS)

    return sorted({item.strip().rstrip('/') for item in candidates if item and item.strip()})


class Config:
    """Configuracion de la aplicacion Flask"""

    # Clave secreta para firmar JWT (sin fallback: falla rápido si falta)
    SECRET_KEY = os.getenv('SECRET_KEY')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY') or SECRET_KEY

    # Configuracion de la base de datos
    DATABASE_URL = os.environ.get('DATABASE_URL')

    # Fix for Supabase/Heroku postgres:// vs postgresql://
    if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

    SQLALCHEMY_DATABASE_URI = DATABASE_URL or 'sqlite:///portfolio.db'

    # Desactivar track modifications para el mejor performance
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # SSL configuration for Supabase
    if DATABASE_URL and 'supabase' in DATABASE_URL:
        SQLALCHEMY_ENGINE_OPTIONS = {
            "pool_pre_ping": True,
            "pool_recycle": 300,
        }

    # CORS: solo orígenes explícitos, nunca eco del header Origin
    CORS_ORIGINS = _cors_origins()

    # Emails autorizados a operar endpoints de administración
    ADMIN_EMAILS = os.getenv('ADMIN_EMAILS', 'cjsatlas@hotmail.com')

    # Cookie de autenticación JWT
    AUTH_COOKIE_NAME = os.getenv('AUTH_COOKIE_NAME', 'auth_token')
    AUTH_COOKIE_SECURE = _bool_env('AUTH_COOKIE_SECURE', False)
    AUTH_COOKIE_SAMESITE = os.getenv('AUTH_COOKIE_SAMESITE', 'Lax')
    AUTH_COOKIE_MAX_AGE = int(os.getenv('AUTH_COOKIE_MAX_AGE', 60 * 60 * 24 * 30))

    # Email configuration (Gmail SMTP) - pendiente de retirar en Fase 3
    MAIL_SERVER = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.getenv('MAIL_PORT', 587))
    MAIL_USE_TLS = os.getenv('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USE_SSL = os.getenv('MAIL_USE_SSL', 'false').lower() == 'true'
    MAIL_USERNAME = os.getenv('MAIL_USERNAME')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER', 'cafefincasanrafael@gmail.com')

    # Timeout configurations for production reliability
    MAIL_TIMEOUT = int(os.getenv('MAIL_TIMEOUT', 10))
    MAIL_ASCII_ATTACHMENTS = True

    # Logging configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_MAX_BYTES = int(os.getenv('LOG_MAX_BYTES', 10485760))
    LOG_BACKUP_COUNT = int(os.getenv('LOG_BACKUP_COUNT', 10))

    # ==== CONFIGURACIÓN BREVO (Email) - pendiente de retirar en Fase 3 ====
    BREVO_API_KEY = os.getenv('BREVO_API_KEY')
    BREVO_SENDER_EMAIL = os.getenv('BREVO_SENDER_EMAIL', 'tu-email@gmail.com')
    BREVO_SENDER_NAME = os.getenv('BREVO_SENDER_NAME', 'Carlos Sánchez Portfolio')
