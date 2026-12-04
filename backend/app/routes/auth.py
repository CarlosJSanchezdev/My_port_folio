import re
import secrets
from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, make_response, request

from app import db
from app.api_utils import error_response, json_body
from app.clock import utcnow_naive
from app.models.email_verification import EmailVerification
from app.models.owner_info import OwnerInfo
from app.models.revoked_token import RevokedToken
from app.models.user import (
    ACCESS_LEVEL_OWNER,
    ACCESS_LEVEL_VERIFIED,
    User,
)
from app.services.email_service import send_verification_email
from app.services.jwt_service import (
    current_payload,
    decode_token,
    extract_token,
    generate_token,
    is_admin_email,
)
from app.services.rate_limit import check_and_record

bp = Blueprint('auth', __name__)

EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

# Límites de solicitud de códigos (ventana deslizante en BD, compartida entre workers)
VERIFICATION_EMAIL_LIMIT = 5
VERIFICATION_IP_LIMIT = 20
RATE_WINDOW_SECONDS = 3600


def _auth_cookie_settings():
    return {
        'httponly': True,
        'secure': current_app.config['AUTH_COOKIE_SECURE'],
        'samesite': current_app.config['AUTH_COOKIE_SAMESITE'],
    }


def _cookie_name():
    return current_app.config['AUTH_COOKIE_NAME']


def _rate_limit_response(retry_after):
    minutes = max(1, (retry_after + 59) // 60)
    return error_response(
        f'Demasiados intentos. Intenta en {minutes} minutos.', 429
    )


@bp.route('/request-verification', methods=['POST'])
def request_verification():
    """Solicita código de verificación por email"""
    data = json_body()
    if data is None:
        return error_response("Cuerpo JSON inválido", 400)

    try:
        email = (data.get('email') or '').strip().lower()
        name = data.get('name', 'Usuario')

        if not email or not re.match(EMAIL_REGEX, email):
            return error_response("Email inválido", 400)

        allowed, retry_after = check_and_record(
            f'verification:email:{email}',
            VERIFICATION_EMAIL_LIMIT,
            RATE_WINDOW_SECONDS,
        )
        if not allowed:
            current_app.logger.warning("Email rate limit hit for %s", email)
            return _rate_limit_response(retry_after)

        client_ip = request.remote_addr or 'unknown'
        allowed, retry_after = check_and_record(
            f'verification:ip:{client_ip}',
            VERIFICATION_IP_LIMIT,
            RATE_WINDOW_SECONDS,
        )
        if not allowed:
            current_app.logger.warning("IP rate limit hit for %s", client_ip)
            return _rate_limit_response(retry_after)

        # Un único código válido por email: se invalida el anterior y se limpian expirados
        EmailVerification.invalidate_active_for(email)
        EmailVerification.cleanup_expired()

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
            'expires_in': EmailVerification.TTL_MINUTES * 60,
        }), 200

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error in request_verification")
        return error_response(
            'Error al procesar la solicitud. Intenta más tarde.', 500
        )


@bp.route('/verify-code', methods=['POST'])
def verify_code():
    """Verifica el código ingresado con límite real de intentos."""
    data = json_body()
    if data is None:
        return error_response("Cuerpo JSON inválido", 400)

    try:
        email = (data.get('email') or '').strip().lower()
        code = str(data.get('code') or '').strip().upper()
        name = data.get('name', 'Usuario')

        if not email or not code:
            return error_response("Email y código son requeridos", 400)

        verification = EmailVerification.query.filter_by(
            email=email,
            verified=False,
        ).order_by(EmailVerification.created_at.desc()).first()

        if not verification or verification.is_expired():
            current_app.logger.info("No active verification code for %s", email)
            return error_response("Código inválido o expirado", 400)

        # Se cuenta el intento ANTES de comparar: los códigos incorrectos también cuentan.
        verification.attempts = (verification.attempts or 0) + 1

        if not secrets.compare_digest(verification.verification_code, code):
            if verification.attempts >= EmailVerification.MAX_ATTEMPTS:
                verification.expires_at = utcnow_naive()
                db.session.commit()
                current_app.logger.warning(
                    "Too many verification attempts for %s", email
                )
                return error_response(
                    "Demasiados intentos. Solicita un nuevo código.", 429
                )
            db.session.commit()
            current_app.logger.warning(
                "Invalid verification code attempt for email: %s", email
            )
            return error_response("Código inválido", 400)

        verification.verified = True

        access_level = (
            ACCESS_LEVEL_OWNER if is_admin_email(email) else ACCESS_LEVEL_VERIFIED
        )

        try:
            user = User.query.filter_by(email=email).first()
            if not user:
                user = User()
                user.email = email
                user.name = name
                user.access_level = access_level
                user.last_login = utcnow_naive()
                db.session.add(user)
                current_app.logger.info("New user created: %s", email)
            else:
                user.last_login = utcnow_naive()
                user.access_level = access_level
                if name and not user.name:
                    user.name = name
                current_app.logger.info("User updated: %s", email)

            db.session.commit()

            token, _, _ = generate_token(user.id, user.email, user.access_level)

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
