import re

from flask import Blueprint, current_app, jsonify

from app import db
from app.api_utils import error_response, json_body
from app.models.contact import ContactMessage
from app.services.jwt_service import admin_required

bp = Blueprint('contact', __name__)

EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'


@bp.route('/', methods=['POST'])
def create_contact_message():
    data = json_body()
    if data is None:
        return error_response("Cuerpo JSON inválido", 400)

    if not data.get('name') or not data.get('email') or not data.get('message'):
        return error_response("Name, email and message are required", 400)

    if not re.match(EMAIL_REGEX, data['email']):
        return error_response("Invalid email format", 400)

    try:
        message = ContactMessage(
            name=data['name'],
            email=data['email'],
            subject=data.get('subject', ''),
            message=data['message'],
        )

        db.session.add(message)
        db.session.commit()

        return jsonify({
            "success": True,
            "data": message.to_dict(),
            "message": "Message sent successfully",
        }), 201

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error creating contact message")
        return error_response("No se pudo enviar el mensaje", 500)


@bp.route('/', methods=['GET'])
@admin_required
def get_contact_messages():
    try:
        messages = ContactMessage.query.order_by(
            ContactMessage.created_at.desc()
        ).all()
        return jsonify({
            "success": True,
            "data": [message.to_dict() for message in messages],
            "count": len(messages),
        })
    except Exception:
        current_app.logger.exception("Error listing contact messages")
        return error_response("No se pudieron obtener los mensajes", 500)
