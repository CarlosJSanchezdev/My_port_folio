"""Helpers mínimos para respuestas JSON de la API."""
from flask import jsonify, request


def json_body():
    """Devuelve el cuerpo JSON si es un objeto; si no, None (nunca lanza 415/400 crudos)."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def error_response(message, status=400):
    return jsonify({'success': False, 'error': message}), status
