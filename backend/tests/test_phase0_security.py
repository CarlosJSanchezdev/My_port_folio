"""Fase 0 - contención de seguridad.

Estos tests describen el comportamiento esperado de la API. Se escribieron
antes del cambio: en la fase roja deben fallar por la razón indicada en cada uno.
"""


PROJECT_PAYLOAD = {'title': 'Proyecto', 'description': 'Descripción'}


def test_projects_writes_require_authentication(client):
    assert client.post('/api/projects/', json=PROJECT_PAYLOAD).status_code == 401
    assert client.put('/api/projects/1', json=PROJECT_PAYLOAD).status_code == 401
    assert client.delete('/api/projects/1').status_code == 401


def test_projects_writes_require_admin(client, verified_headers, admin_headers):
    assert client.post(
        '/api/projects/', json=PROJECT_PAYLOAD, headers=verified_headers
    ).status_code == 403
    assert client.post(
        '/api/projects/', json=PROJECT_PAYLOAD, headers=admin_headers
    ).status_code == 201


def test_blog_post_requires_admin(client, verified_headers, admin_headers):
    payload = {'title': 'Post', 'content': 'Contenido'}
    assert client.post('/api/blog/', json=payload).status_code == 401
    assert client.post(
        '/api/blog/', json=payload, headers=verified_headers
    ).status_code == 403
    assert client.post(
        '/api/blog/', json=payload, headers=admin_headers
    ).status_code == 201


def test_contact_inbox_requires_admin(client, verified_headers, admin_headers):
    assert client.get('/api/contact/').status_code == 401
    assert client.get('/api/contact/', headers=verified_headers).status_code == 403
    assert client.get('/api/contact/', headers=admin_headers).status_code == 200


def test_contact_mark_read_endpoint_is_gone(client, admin_headers):
    # La columna `read` no existe en el modelo; el endpoint roto se retira en
    # lugar de exponer un 500 público.
    assert client.put('/api/contact/1/read', headers=admin_headers).status_code == 404


def test_contact_post_stays_public(client):
    response = client.post('/api/contact/', json={
        'name': 'Visitante',
        'email': 'visitante@example.com',
        'subject': 'Hola',
        'message': 'Mensaje de contacto',
    })
    assert response.status_code == 201


def test_cv_requires_a_valid_verified_token(
    client, verified_headers, level_one_headers, level_two_headers
):
    assert client.get('/api/protected/cv').status_code == 401
    assert client.get(
        '/api/protected/cv', headers=level_one_headers
    ).status_code == 403
    assert client.get(
        '/api/protected/cv', headers=level_two_headers
    ).status_code == 200
    assert client.get('/api/protected/cv', headers=verified_headers).status_code == 200


def test_admin_can_authenticate_with_cookie(client, app, admin_headers):
    token = admin_headers['Authorization'].split(' ', 1)[1]
    client.set_cookie(app.config['AUTH_COOKIE_NAME'], token)
    assert client.get('/api/contact/').status_code == 200


def test_cors_does_not_echo_untrusted_origin(client):
    response = client.options('/api/projects/', headers={
        'Origin': 'https://evil.example',
        'Access-Control-Request-Method': 'GET',
    })
    assert response.headers.get('Access-Control-Allow-Origin') != 'https://evil.example'


def test_cors_allows_configured_origin(client):
    response = client.get('/api/projects/', headers={
        'Origin': 'http://localhost:4200',
    })
    assert response.headers.get('Access-Control-Allow-Origin') == 'http://localhost:4200'


def test_invalid_json_returns_400_without_internal_details(client, admin_headers):
    response = client.post(
        '/api/projects/',
        data='{not json',
        content_type='application/json',
        headers=admin_headers,
    )
    assert response.status_code == 400
    body = response.get_json()
    assert body and body.get('success') is False
    assert 'Traceback' not in response.get_data(as_text=True)


def test_missing_secret_fails_fast():
    import pytest
    from app import create_app

    class NoSecretConfig:
        TESTING = True
        SECRET_KEY = None
        JWT_SECRET_KEY = None
        SQLALCHEMY_DATABASE_URI = 'sqlite://'
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        ADMIN_EMAILS = ''
        CORS_ORIGINS = []
        AUTH_COOKIE_NAME = 'auth_token'
        AUTH_COOKIE_SECURE = False
        AUTH_COOKIE_SAMESITE = 'Lax'
        AUTH_COOKIE_MAX_AGE = 60

    with pytest.raises(RuntimeError):
        create_app(NoSecretConfig)


def test_verification_cookie_uses_configured_flags(client, app, monkeypatch):
    from app.models.email_verification import EmailVerification
    from app.routes import auth as auth_routes

    monkeypatch.setattr(auth_routes, 'send_verification_email', lambda *args, **kwargs: True)

    response = client.post('/api/auth/request-verification', json={
        'email': 'cookie@example.com',
        'name': 'Cookie',
    })
    assert response.status_code == 200

    with app.app_context():
        verification = EmailVerification.query.filter_by(
            email='cookie@example.com'
        ).first()
        code = verification.verification_code

    response = client.post('/api/auth/verify-code', json={
        'email': 'cookie@example.com',
        'code': code,
        'name': 'Cookie',
    })
    assert response.status_code == 200

    set_cookie = response.headers.get('Set-Cookie', '')
    assert 'HttpOnly' in set_cookie
    assert 'SameSite=Lax' in set_cookie
    assert 'Secure' not in set_cookie
