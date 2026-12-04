"""
Servicio de JWT para autenticación sin sesiones.

Fuente única de verdad: el token JWT firmado. El secreto y la cookie se leen
de la configuración de la app (no de os.getenv al importar), lo que permite
tests con configuración aislada y validación fail-fast en create_app.
"""
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, jsonify, request

ALGORITHM = 'HS256'
TOKEN_EXPIRY_HOURS = 720  # 30 días


def extract_token():
    """Token desde el header Authorization (Bearer) o desde la cookie httpOnly."""
    header = request.headers.get('Authorization', '')
    if header.startswith('Bearer '):
        return header.split(' ', 1)[1].strip()
    cookie_name = current_app.config.get('AUTH_COOKIE_NAME', 'auth_token')
    return request.cookies.get(cookie_name)


def generate_token(user_id: int, email: str, access_level: int) -> tuple:
    """Genera un token JWT para el usuario. Retorna (token, jti, exp)."""
    jti = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    exp = now + timedelta(hours=TOKEN_EXPIRY_HOURS)
    payload = {
        'user_id': user_id,
        'email': email,
        'access_level': access_level,
        'jti': jti,
        'exp': exp,
        'iat': now,
    }
    token = jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm=ALGORITHM)
    return token, jti, exp


def decode_token(token: str) -> dict:
    """Decodifica y valida un token JWT (firma, expiración y blacklist)."""
    try:
        payload = jwt.decode(
            token, current_app.config['JWT_SECRET_KEY'], algorithms=[ALGORITHM]
        )

        from app.models.revoked_token import RevokedToken

        if RevokedToken.is_revoked(payload.get('jti')):
            current_app.logger.warning("Token revocado: %s", payload.get('jti'))
            return None

        return payload
    except jwt.ExpiredSignatureError:
        current_app.logger.warning("Token expirado")
        return None
    except jwt.InvalidTokenError as exc:
        current_app.logger.warning("Token inválido: %s", exc)
        return None


def current_payload() -> dict | None:
    """Payload del token de la request actual, o None si no es válido."""
    token = extract_token()
    if not token:
        return None
    return decode_token(token)


def admin_emails() -> set:
    raw = current_app.config.get('ADMIN_EMAILS') or ''
    if isinstance(raw, str):
        raw = raw.split(',')
    return {email.strip().lower() for email in raw if email and email.strip()}


def is_admin_email(email: str) -> bool:
    return (email or '').strip().lower() in admin_emails()


def _authenticate(require_admin: bool):
    payload = current_payload()
    if payload is None:
        return jsonify({'success': False, 'error': 'Token requerido o inválido'}), 401

    email = (payload.get('email') or '').lower()
    if require_admin and not is_admin_email(email):
        return jsonify({'success': False, 'error': 'No autorizado'}), 403

    g.user_id = payload.get('user_id')
    g.email = email
    g.access_level = payload.get('access_level', 1)
    return None


def token_required(view):
    """Protege una ruta: exige JWT válido (header o cookie)."""

    @wraps(view)
    def decorated(*args, **kwargs):
        failure = _authenticate(require_admin=False)
        if failure:
            return failure
        return view(*args, **kwargs)

    return decorated


def admin_required(view):
    """Protege una ruta de administración: exige JWT válido y email autorizado."""

    @wraps(view)
    def decorated(*args, **kwargs):
        failure = _authenticate(require_admin=True)
        if failure:
            return failure
        return view(*args, **kwargs)

    return decorated
