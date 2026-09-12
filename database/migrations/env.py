import sys
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine

# The ORM models and settings live in the API package (apps/api/app).
API_DIR = Path(__file__).resolve().parents[2] / 'apps' / 'api'
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.config import settings  # noqa: E402
from app.db.session import Base  # noqa: E402
from app.db import models  # noqa: E402,F401  (registers ORM tables on Base.metadata)


def run():
    if context.is_offline_mode():
        context.configure(url=settings.database_url, target_metadata=Base.metadata, literal_binds=True)
        with context.begin_transaction():
            context.run_migrations()
    else:
        engine = create_engine(settings.database_url)
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()


run()
