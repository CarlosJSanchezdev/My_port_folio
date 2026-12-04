"""Rate limiting compartido respaldado por la base de datos.

Una sola decisión: la ventana deslizante se guarda en `rate_limit_hits`, por lo
que dos workers de Gunicorn ven el mismo estado (a diferencia de un dict en
memoria). Es un contador best-effort: no pretende ser atómico bajo concurrencia
extrema; para eso se cambiaría el backend a Redis en el futuro.
"""
from datetime import timedelta

from app import db
from app.clock import utcnow_naive
from app.models.rate_limit import RateLimitHit


def check_and_record(key, limit, window_seconds):
    """Registra un intento si hay cupo. Retorna (allowed, retry_after_seconds)."""
    if limit <= 0:
        return False, window_seconds

    now = utcnow_naive()
    cutoff = now - timedelta(seconds=window_seconds)

    RateLimitHit.query.filter(
        RateLimitHit.key == key,
        RateLimitHit.created_at < cutoff,
    ).delete(synchronize_session=False)

    recent = RateLimitHit.query.filter_by(key=key).order_by(
        RateLimitHit.created_at.asc()
    ).all()

    if len(recent) >= limit:
        db.session.commit()
        oldest = recent[0].created_at
        elapsed = (now - oldest).total_seconds()
        return False, max(1, int(window_seconds - elapsed))

    db.session.add(RateLimitHit(key=key, created_at=now))
    db.session.commit()
    return True, 0
