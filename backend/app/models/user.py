from app import db
from app.clock import utcnow_naive

# Niveles de acceso:
#   1 = público
#   2 = email verificado (información premium y CV)
#   3 = propietario/administrador (escrituras y bandeja de contacto)
ACCESS_LEVEL_PUBLIC = 1
ACCESS_LEVEL_VERIFIED = 2
ACCESS_LEVEL_OWNER = 3
VALID_ACCESS_LEVELS = (
    ACCESS_LEVEL_PUBLIC,
    ACCESS_LEVEL_VERIFIED,
    ACCESS_LEVEL_OWNER,
)


class User(db.Model):
    """Modelo para usuarios verificados y propietario"""

    __tablename__ = 'users'
    __table_args__ = (
        db.CheckConstraint(
            'access_level IN (1, 2, 3)',
            name='ck_users_access_level',
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100))

    # LinkedIn data (optional - legacy, sin flujo activo)
    linkedin_id = db.Column(db.String(100), unique=True)
    linkedin_profile_url = db.Column(db.String(200))
    linkedin_picture_url = db.Column(db.String(200))

    access_level = db.Column(db.Integer, default=ACCESS_LEVEL_VERIFIED, nullable=False)

    created_at = db.Column(db.DateTime, default=utcnow_naive)
    last_login = db.Column(db.DateTime, default=utcnow_naive)

    def __repr__(self):
        return f'<User {self.email} - Level {self.access_level}>'

    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'access_level': self.access_level,
            'linkedin_connected': self.linkedin_id is not None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
