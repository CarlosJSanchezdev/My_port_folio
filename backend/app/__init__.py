from collections import defaultdict
from datetime import datetime, timedelta
import logging

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_mail import Mail
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from werkzeug.exceptions import HTTPException

from app.config import Config

# Inicializar extensiones
db = SQLAlchemy()
migrate = Migrate()
mail = Mail()

# Configuración del logger para seguridad
security_logger = logging.getLogger('security')

# Rate limiter en memoria - pendiente de mover a almacenamiento compartido (Fase 1)
email_request_cache = {}  # {email: [timestamp1, timestamp2, ...]}


def _validate_config(app):
    """Fail-fast: sin secretos no se arranca la app."""
    secret = app.config.get('SECRET_KEY')
    jwt_secret = app.config.get('JWT_SECRET_KEY')
    if not secret or not jwt_secret:
        raise RuntimeError(
            'SECRET_KEY y JWT_SECRET_KEY son obligatorios. '
            'Configúralos en el entorno antes de arrancar la aplicación.'
        )
    weak_defaults = {'dev-secret-key-change-in-production', 'changeme'}
    if not app.config.get('TESTING') and secret in weak_defaults:
        raise RuntimeError('SECRET_KEY no puede ser un valor por defecto inseguro.')


def create_app(config_class=Config):
    """Factory function para crear la aplicación Flask"""

    app = Flask(__name__)
    app.config.from_object(config_class)
    _validate_config(app)

    # Inicializar extensiones con la app
    db.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)

    # CORS: allowlist explícita. No se responde con eco del Origin recibido.
    CORS(app, resources={
        r"/api/*": {
            "origins": app.config.get('CORS_ORIGINS', []),
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "Accept"],
            "supports_credentials": True,
        }
    })

    # Headers de seguridad globales
    @app.after_request
    def security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        return response

    # Rate limiting básico - pendiente de mover a almacenamiento compartido (Fase 1)
    request_log = defaultdict(list)

    @app.before_request
    def rate_limiting():
        if request.path.startswith('/api/'):
            client_ip = request.remote_addr
            now = datetime.now()

            request_log[client_ip] = [
                req_time for req_time in request_log[client_ip]
                if now - req_time < timedelta(minutes=5)
            ]

            if len(request_log[client_ip]) >= 100:
                security_logger.warning("Rate limit exceeded for %s", client_ip)
                return jsonify({
                    "error": "Too Many Requests",
                    "message": "Rate limit exceeded. Try again later."
                }), 429
            request_log[client_ip].append(now)

    # Middleware de seguridad: solo log informativo
    @app.before_request
    def security_checks():
        security_logger.info(
            "Request: %s %s - From: %s",
            request.method, request.path, request.remote_addr,
        )

    # Rutas principales
    @app.route('/')
    def home():
        return jsonify({
            "message": "¡Backend del Portfolio funcionando correctamente!",
            "status": "success",
            "endpoints": {
                "projects": "/api/projects",
                "blog": "/api/blog",
                "contact": "/api/contact",
            },
        })

    @app.route('/health')
    def health_check():
        return jsonify({
            "status": "healthy",
            "service": "portfolio-backend",
            "timestamp": datetime.now().isoformat(),
        })

    @app.route('/favicon.ico')
    def favicon():
        return '', 204

    @app.route('/robots.txt')
    def robots_txt():
        return """User-agent: *
Disallow: /api/
Disallow: /admin/
Allow: /$
""", 200, {'Content-Type': 'text/plain'}

    register_blueprints(app)

    @app.errorhandler(404)
    def not_found_error(error):
        return jsonify({
            "success": False,
            "error": "Endpoint no encontrado",
            "status": 404,
        }), 404

    @app.errorhandler(Exception)
    def internal_error(error):
        if isinstance(error, HTTPException):
            return error
        app.logger.exception("Error no controlado: %s", error)
        return jsonify({
            "success": False,
            "error": "Ocurrió un error inesperado. Intenta de nuevo más tarde.",
            "status": 500,
        }), 500

    # Crear tablas en la BD - pendiente de retirar en Fase 2 (migraciones)
    with app.app_context():
        db.create_all()

    return app


def register_blueprints(app):
    """Registrar todos los blueprints"""
    from app.routes.auth import bp as auth_bp
    from app.routes.blog import bp as blog_bp
    from app.routes.contact import bp as contact_bp
    from app.routes.projects import bp as projects_bp
    from app.routes.protected import bp as protected_bp

    app.register_blueprint(projects_bp, url_prefix='/api/projects')
    app.register_blueprint(blog_bp, url_prefix='/api/blog')
    app.register_blueprint(contact_bp, url_prefix='/api/contact')
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(protected_bp, url_prefix='/api/protected')
