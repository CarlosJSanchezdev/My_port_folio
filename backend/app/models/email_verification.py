import secrets
import string
from datetime import timedelta

from app import db
from app.clock import utcnow_naive


class EmailVerification(db.Model):
    """Modelo para gestionar verificaciones de email"""

    __tablename__ = 'email_verifications'

    MAX_ATTEMPTS = 5
    CODE_LENGTH = 6
    TTL_MINUTES = 10

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), nullable=False, index=True)
    verification_code = db.Column(db.String(6), nullable=False)
    verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utcnow_naive)
    expires_at = db.Column(db.DateTime, nullable=False)
    attempts = db.Column(db.Integer, default=0, nullable=False)

    def __init__(self, email):
        self.email = email
        self.verification_code = self.generate_code()
        self.expires_at = utcnow_naive() + timedelta(minutes=self.TTL_MINUTES)

    @staticmethod
    def generate_code():
        """Genera un código de 6 caracteres alfanuméricos criptográficamente seguro."""
        chars = string.ascii_uppercase + string.digits
        return ''.join(secrets.choice(chars) for _ in range(EmailVerification.CODE_LENGTH))

    @classmethod
    def cleanup_expired(cls):
        """Elimina verificaciones expiradas. No hace commit: lo decide el llamador."""
        return cls.query.filter(cls.expires_at < utcnow_naive()).delete(
            synchronize_session=False
        )

    @classmethod
    def invalidate_active_for(cls, email):
        """Expira los códigos activos de un email antes de emitir uno nuevo."""
        return cls.query.filter_by(email=email, verified=False).update(
            {'expires_at': utcnow_naive()},
            synchronize_session=False,
        )

    def is_expired(self):
        return utcnow_naive() > self.expires_at

    def __repr__(self):
        state = "verified" if self.verified else "pending"
        return f'<EmailVerification {self.email} - {state}>'

    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'verified': self.verified,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'attempts': self.attempts,
        }
