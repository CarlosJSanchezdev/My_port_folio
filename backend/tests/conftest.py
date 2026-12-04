"""Fixtures compartidas para la suite de tests del backend.

La app de test usa SQLite en memoria y una configuración explícita: nunca toca
la base de datos real ni las credenciales del entorno local.
"""
import os
import sys
from pathlib import Path

import pytest

# TestConfig define sus propios secretos; estos defaults permiten que el código
# histórico (que leía os.getenv al importar) también arranque durante la fase roja.
os.environ.setdefault('SECRET_KEY', 'test-secret')
os.environ.setdefault('JWT_SECRET_KEY', 'test-jwt-secret')

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app import create_app, db  # noqa: E402
from app.services.jwt_service import generate_token  # noqa: E402


class TestConfig:
    TESTING = True
    SECRET_KEY = 'test-secret'
    JWT_SECRET_KEY = 'test-jwt-secret'
    SQLALCHEMY_DATABASE_URI = 'sqlite://'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    ADMIN_EMAILS = 'admin@example.com'
    CORS_ORIGINS = ['http://localhost:4200']
    AUTH_COOKIE_NAME = 'auth_token'
    AUTH_COOKIE_SECURE = False
    AUTH_COOKIE_SAMESITE = 'Lax'
    AUTH_COOKIE_MAX_AGE = 1800


@pytest.fixture(scope='session')
def app():
    application = create_app(TestConfig)
    with application.app_context():
        yield application


@pytest.fixture(autouse=True)
def clean_database(app):
    with app.app_context():
        db.drop_all()
        db.create_all()
    yield


@pytest.fixture
def client(app):
    return app.test_client()


def make_token(app, email='user@example.com', access_level=3, user_id=1):
    with app.app_context():
        token, _, _ = generate_token(user_id, email, access_level)
    return token


@pytest.fixture
def verified_headers(app):
    return {'Authorization': f'Bearer {make_token(app)}'}


@pytest.fixture
def level_one_headers(app):
    return {'Authorization': f'Bearer {make_token(app, access_level=1)}'}


@pytest.fixture
def level_two_headers(app):
    return {'Authorization': f'Bearer {make_token(app, access_level=2)}'}


@pytest.fixture
def admin_headers(app):
    return {'Authorization': f'Bearer {make_token(app, email="admin@example.com")}'}
