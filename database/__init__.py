"""Database component for transaction monitoring and fraud detection.

A top-level component next to apps/api and apps/web. Run modules from the repository root,
e.g. ``python -m database.scripts.reset_demo_db``; run migrations with
``alembic -c database/alembic.ini upgrade head``.
"""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
API_DIR = REPO_ROOT / 'apps' / 'api'

# Seeds, generators and scripts reuse the API's settings, ORM models and domain services.
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))
