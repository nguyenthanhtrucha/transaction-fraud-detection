"""Baseline schema for transaction monitoring and fraud detection.

UUIDv7 keys, database-generated business codes, per-transaction rule matches,
immutable rule versions and the required reference data (provinces, rule
catalogue, scoring configuration). The DDL lives next to this file in
0001_baseline.sql and is frozen once released: change the schema with a new
revision, never by editing this baseline.
"""
from pathlib import Path

from alembic import op

revision = '0001_baseline'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    sql = Path(__file__).with_suffix('.sql').read_text(encoding='utf-8')
    # Raw DBAPI cursor: no bind-parameter parsing, so '%' in RAISE messages and
    # ':00' in timestamp literals are sent to PostgreSQL untouched.
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(sql)


def downgrade():
    raise RuntimeError('Baseline downgrade would delete all data; restore a backup instead')
