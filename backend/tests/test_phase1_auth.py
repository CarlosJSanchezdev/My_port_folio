"""Fase 1 - una sola fuente de verdad para el acceso.

Cubren: niveles 1/2/3, código de verificación de un solo uso con límite real,
rate limit compartido en BD, invalidación de códigos anteriores y gating de
`owner_info`. Escritos antes del cambio (fase roja).
"""
from datetime import datetime, timedelta

import pytest


def request_code(client, email, name='Usuario'):
    return client.post('/api/auth/request-verification', json={
        'email': email,
        'name': name,
    })


def latest_active_code(app, email):
    from app.models.email_verification import EmailVerification

    with app.app_context():
        verification = EmailVerification.query.filter_by(
            email=email, verified=False
        ).order_by(EmailVerification.created_at.desc()).first()
        return verification.verification_code if verification else None


@pytest.fixture
def sent_codes(monkeypatch):
    """Reemplaza el envío real de email y registra los códigos."""
    from app.routes import auth as auth_routes

    calls = []

    def fake_send(email, name, code):
        calls.append({'email': email, 'name': name, 'code': code})
        return True

    monkeypatch.setattr(auth_routes, 'send_verification_email', fake_send)
    return calls


def test_verified_visitor_gets_level_two(client, app, sent_codes):
    assert request_code(client, 'visitor@example.com').status_code == 200
    code = latest_active_code(app, 'visitor@example.com')

    response = client.post('/api/auth/verify-code', json={
        'email': 'visitor@example.com',
        'code': code,
        'name': 'Visitante',
    })

    assert response.status_code == 200
    assert response.get_json()['user']['access_level'] == 2
    status = client.get('/api/auth/status').get_json()
    assert status['authenticated'] is True
    assert status['access_level'] == 2


def test_owner_email_gets_level_three(client, app, sent_codes):
    assert request_code(client, 'admin@example.com').status_code == 200
    code = latest_active_code(app, 'admin@example.com')

    response = client.post('/api/auth/verify-code', json={
        'email': 'admin@example.com',
        'code': code,
        'name': 'Owner',
    })

    assert response.status_code == 200
    assert response.get_json()['user']['access_level'] == 3
    assert client.get('/api/auth/status').get_json()['access_level'] == 3


def test_wrong_code_is_counted_and_locks_the_code(client, app, sent_codes):
    assert request_code(client, 'attempts@example.com').status_code == 200
    code = latest_active_code(app, 'attempts@example.com')

    for _ in range(4):
        response = client.post('/api/auth/verify-code', json={
            'email': 'attempts@example.com',
            'code': 'WRONG1',
        })
        assert response.status_code == 400

    # Quinto fallo: se agota el margen y el código queda inservible.
    response = client.post('/api/auth/verify-code', json={
        'email': 'attempts@example.com',
        'code': 'WRONG2',
    })
    assert response.status_code == 429

    # Incluso el código correcto ya no sirve.
    response = client.post('/api/auth/verify-code', json={
        'email': 'attempts@example.com',
        'code': code,
    })
    assert response.status_code == 400


def test_code_is_single_use(client, app, sent_codes):
    assert request_code(client, 'single@example.com').status_code == 200
    code = latest_active_code(app, 'single@example.com')

    first = client.post('/api/auth/verify-code', json={
        'email': 'single@example.com',
        'code': code,
    })
    assert first.status_code == 200

    second = client.post('/api/auth/verify-code', json={
        'email': 'single@example.com',
        'code': code,
    })
    assert second.status_code == 400


def test_new_code_invalidates_previous_code(client, app, sent_codes):
    assert request_code(client, 'rotate@example.com').status_code == 200
    old_code = latest_active_code(app, 'rotate@example.com')

    assert request_code(client, 'rotate@example.com').status_code == 200
    new_code = latest_active_code(app, 'rotate@example.com')
    assert new_code != old_code

    old_attempt = client.post('/api/auth/verify-code', json={
        'email': 'rotate@example.com',
        'code': old_code,
    })
    assert old_attempt.status_code == 400

    new_attempt = client.post('/api/auth/verify-code', json={
        'email': 'rotate@example.com',
        'code': new_code,
    })
    assert new_attempt.status_code == 200


def test_expired_code_is_rejected(client, app, sent_codes):
    from app.models.email_verification import EmailVerification

    assert request_code(client, 'expired@example.com').status_code == 200
    code = latest_active_code(app, 'expired@example.com')

    with app.app_context():
        verification = EmailVerification.query.filter_by(
            email='expired@example.com', verified=False
        ).first()
        verification.expires_at = datetime.now() - timedelta(minutes=1)
        from app import db
        db.session.commit()

    response = client.post('/api/auth/verify-code', json={
        'email': 'expired@example.com',
        'code': code,
    })
    assert response.status_code == 400


def test_verification_requests_are_rate_limited(client, app, sent_codes):
    for _ in range(5):
        assert request_code(client, 'limit@example.com').status_code == 200

    assert request_code(client, 'limit@example.com').status_code == 429


def test_shared_rate_limiter_blocks_after_limit(app):
    from app.services.rate_limit import check_and_record

    with app.app_context():
        for _ in range(5):
            allowed, retry_after = check_and_record('test-key', 5, 3600)
            assert allowed is True
            assert retry_after == 0

        allowed, retry_after = check_and_record('test-key', 5, 3600)
        assert allowed is False
        assert retry_after > 0


def test_owner_info_filters_by_access_level(client, app):
    from app.models.owner_info import OwnerInfo

    with app.app_context():
        from app import db
        db.session.add_all([
            OwnerInfo(info_key='public_item', info_value='público',
                      info_type='text', required_level=1),
            OwnerInfo(info_key='premium_item', info_value='premium',
                      info_type='phone', required_level=2),
        ])
        db.session.commit()

    anonymous = client.get('/api/auth/owner-info').get_json()
    assert [item['key'] for item in anonymous['data']] == ['public_item']
    assert anonymous['access_level'] == 1

    from app.services.jwt_service import generate_token
    with app.app_context():
        token, _, _ = generate_token(2, 'visitor@example.com', 2)

    verified = client.get(
        '/api/auth/owner-info',
        headers={'Authorization': f'Bearer {token}'},
    ).get_json()
    assert [item['key'] for item in verified['data']] == [
        'public_item', 'premium_item'
    ]
    assert verified['access_level'] == 2


def test_verification_codes_use_six_alphanumeric_chars(client, app, sent_codes):
    import re

    assert request_code(client, 'format@example.com').status_code == 200
    code = latest_active_code(app, 'format@example.com')
    assert re.fullmatch(r'[A-Z0-9]{6}', code)
    assert len(sent_codes) == 1


def test_logout_revokes_the_token(client, app):
    from app.services.jwt_service import generate_token

    with app.app_context():
        token, _, _ = generate_token(99, 'visitor@example.com', 2)

    headers = {'Authorization': f'Bearer {token}'}
    assert client.get('/api/auth/status', headers=headers).get_json()['authenticated'] is True

    response = client.post('/api/auth/logout', headers=headers)
    assert response.status_code == 200
    assert 'auth_token=' in response.headers.get('Set-Cookie', '')

    # El token quedó en la blacklist: ya no autentica.
    status = client.get('/api/auth/status', headers=headers).get_json()
    assert status['authenticated'] is False
