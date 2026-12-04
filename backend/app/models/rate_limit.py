from app import db
from app.clock import utcnow_naive


class RateLimitHit(db.Model):
    """Ventana deslizante compartida entre workers (respaldada por BD).

    Cada fila es un evento permitido. La limpieza se hace por clave en cada
    comprobación para que la tabla no crezca sin control.
    """

    __tablename__ = 'rate_limit_hits'

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(200), nullable=False, index=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=utcnow_naive, index=True
    )
