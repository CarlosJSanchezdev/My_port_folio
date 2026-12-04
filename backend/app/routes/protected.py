import os

from flask import Blueprint, current_app, g, send_from_directory
from werkzeug.exceptions import NotFound

from app.api_utils import error_response
from app.services.jwt_service import token_required

bp = Blueprint('protected', __name__)


@bp.route('/cv', methods=['GET'])
@token_required
def get_cv():
    """Sirve el CV solo a usuarios autenticados con nivel 3."""
    if g.access_level < 2:
        return error_response("Nivel de acceso insuficiente", 403)

    protected_dir = os.path.abspath(
        os.path.join(current_app.root_path, '..', 'protected_assets')
    )

    try:
        return send_from_directory(protected_dir, 'cv_cjs.pdf', as_attachment=True)
    except NotFound:
        return error_response("Archivo no encontrado", 404)
