import re
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, make_response

from app import db
from app.api_utils import error_response, json_body
from app.models.email_verification import EmailVerification
from app.models.owner_info import OwnerInfo
from app.models.revoked_token import RevokedToken
from app.models.user import User
from app.services.email_service import send_verification_email
from app.services.jwt_service import (
    current_payload,
    decode_token,
    extract_token,
    generate_token,
)

bp = Blueprint('auth', __name__)

EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

# Rate limiting simple en memoria (para producción usar Redis) - Fase 1
email_request_cache = {}
RATE_LIMIT_WINDOW = 3600  # 1 hora
MAX_EMAIL_REQUESTS = 5  # 5 solicitudes por hora


def _auth_cookie_settings():
    return {
        'httponly': True,
        'secure': current_app.config['AUTH_COOKIE_SECURE'],
        'samesite': current_app.config['AUTH_COOKIE_SAMESITE'],
    }


def _utcnow_naive():
    """UTC naive para columnas DateTime sin timezone."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _cookie_name():
    return current_app.config['AUTH_COOKIE_NAME']


@bp.route('/request-verification', methods=['POST'])
def request_verification():
    """Solicita código de verificación por email"""
    data = json_body()
    if data is None:
        return error_response("Cuerpo JSON inválido", 400)

    try:
        email = data.get('email')
        name = data.get('name', 'Usuario')

        if not email or not re.match(EMAIL_REGEX, email):
            return error_response("Email inválido", 400)

        # Rate limiting simple
        now = datetime.now(timezone.utc)
        if email in email_request_cache:
            email_request_cache[email] = [
                ts for ts in email_request_cache[email]
                if (now - ts).total_seconds() < RATE_LIMIT_WINDOW
            ]

            if len(email_request_cache[email]) >= MAX_EMAIL_REQUESTS:
                oldest = email_request_cache[email][0]
                retry_after = int(
                    RATE_LIMIT_WINDOW - (now - oldest).total_seconds()
                )
                return error_response(
                    f'Demasiados intentos. Intenta en {retry_after // 60} minutos.',
                    429,
                )
        else:
            email_request_cache[email] = []

        email_request_cache[email].append(now)

        verification = EmailVerification(email=email)
        db.session.add(verification)
        db.session.commit()

        try:
            send_verification_email(email, name, verification.verification_code)
        except Exception:
            current_app.logger.exception("Email send failed for %s", email)
            return error_response(
                'Error al enviar el email. Solicita un nuevo código en unos minutos.',
                500,
            )

        return jsonify({
            'success': True,
            'message': 'Código enviado a tu email',
            'expires_in': 600,
        }), 200

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error in request_verification")
        return error_response(
            'Error al procesar la solicitud. Intenta más tarde.', 500
        )


@bp.route('/verify-code', methods=['POST'])
def verify_code():
    """Verifica el código ingresado"""
    data = json_body()
    if data is None:
        return error_response("Cuerpo JSON inválido", 400)

    try:
        email = data.get('email')
        code = data.get('code')
        name = data.get('name', 'Usuario')

        if not email or not code:
            return error_response("Email y código son requeridos", 400)

        verification = EmailVerification.query.filter_by(
            email=email,
            verification_code=code,
            verified=False,
        ).order_by(EmailVerification.created_at.desc()).first()

        if not verification:
            current_app.logger.warning(
                "Invalid verification code attempt for email: %s", email
            )
            return error_response("Código inválido", 400)

        if verification.is_expired():
            current_app.logger.info("Expired verification code for email: %s", email)
            return error_response("Código expirado. Solicita uno nuevo.", 400)

        verification.attempts += 1

        if verification.attempts > 5:
            db.session.commit()
            current_app.logger.warning(
                "Too many verification attempts for email: %s", email
            )
            return error_response(
                "Demasiados intentos. Solicita un nuevo código.", 429
            )

        verification.verified = True

        try:
            user = User.query.filter_by(email=email).first()
            if not user:
                user = User()
                user.email = email
                user.name = name
                user.access_level = 3  # Nivel 3 = Premium (acceso completo)
                user.last_login = _utcnow_naive()
                db.session.add(user)
                current_app.logger.info("New user created: %s", email)
            else:
                user.last_login = _utcnow_naive()
                if name and not user.name:
                    user.name = name
                current_app.logger.info("User updated: %s", email)

            db.session.commit()

            token, jti, exp = generate_token(
                user.id, user.email, user.access_level
            )

            response = make_response(jsonify({
                'success': True,
                'message': 'Email verificado correctamente',
                'user': user.to_dict(),
            }), 200)

            response.set_cookie(
                _cookie_name(),
                token,
                max_age=current_app.config['AUTH_COOKIE_MAX_AGE'],
                **_auth_cookie_settings(),
            )

            return response

        except Exception:
            db.session.rollback()
            current_app.logger.exception("Database error in verify_code")
            return error_response(
                'Error al procesar la verificación. Intenta de nuevo más tarde.',
                500,
            )

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Unexpected error in verify_code")
        return error_response(
            'Error inesperado. Por favor intenta de nuevo.', 500
        )


@bp.route('/owner-info', methods=['GET'])
def get_owner_info():
    """Retorna información del propietario según nivel de acceso"""
    try:
        payload = current_payload()
        access_level = payload.get('access_level', 1) if payload else 1

        info_items = OwnerInfo.query.filter(
            OwnerInfo.required_level <= access_level
        ).order_by(OwnerInfo.order, OwnerInfo.id).all()

        return jsonify({
            'success': True,
            'access_level': access_level,
            'data': [item.to_dict() for item in info_items],
        }), 200

    except Exception:
        current_app.logger.exception("Error in get_owner_info")
        return error_response("No se pudo obtener la información", 500)


@bp.route('/status', methods=['GET'])
def get_auth_status():
    """Verifica el estado de autenticación actual (solo JWT)."""
    payload = current_payload()
    if not payload:
        return jsonify({
            'authenticated': False,
            'access_level': 1,
        }), 200

    user = db.session.get(User, payload.get('user_id'))
    return jsonify({
        'authenticated': True,
        'access_level': payload.get('access_level', 1),
        'user': user.to_dict() if user else None,
    }), 200


@bp.route('/logout', methods=['POST'])
def logout():
    """Cierra la sesión del usuario: revoca el token y limpia la cookie."""
    token = extract_token()

    if token:
        try:
            payload = decode_token(token)
            if payload and payload.get('jti'):
                exp = datetime.fromtimestamp(
                    payload['exp'], tz=timezone.utc
                ).replace(tzinfo=None)
                RevokedToken.add(payload['jti'], exp)
        except Exception:
            current_app.logger.exception("Error adding token to blacklist")

    response = make_response(jsonify({
        'success': True,
        'message': 'Sesión cerrada correctamente',
    }), 200)
    response.set_cookie(
        _cookie_name(),
        '',
        expires=0,
        max_age=0,
        **_auth_cookie_settings(),
    )
    return response
