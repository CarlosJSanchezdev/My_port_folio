"""Arranque local del backend.

Carga `backend/.env.local` (ignorado por git) para no mezclar credenciales con
producción. Si no defines DATABASE_URL, usa SQLite en `backend/instance/`.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env.local', override=True)
os.environ.setdefault('DATABASE_URL', 'sqlite:///portfolio_local.db')

from sqlalchemy.engine import make_url  # noqa: E402

from app import create_app  # noqa: E402

app = create_app()


def _database_label(uri):
    """Etiqueta sin credenciales para el mensaje de arranque."""
    url = make_url(uri)
    backend = url.get_backend_name()
    if backend == 'sqlite':
        return f'SQLite ({url.database})'
    host = url.host or '?'
    port = f':{url.port}' if url.port else ''
    return f'{backend} ({host}{port}/{url.database or ""})'


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5001))
    host = os.getenv('HOST', '127.0.0.1')
    debug = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'
    database_uri = app.config['SQLALCHEMY_DATABASE_URI']

    print("\n🚀 Backend corriendo en modo LOCAL")
    print(f"📍 URL: http://{host}:{port}")
    print(f"💾 Base de datos: {_database_label(database_uri)}")
    if make_url(database_uri).get_backend_name() != 'sqlite':
        print("⚠️  DATABASE_URL apunta a una BD remota: los seeds pueden modificarla.")
    print()

    app.run(host=host, port=port, debug=debug)
