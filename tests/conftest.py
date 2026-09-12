"""Shared pytest fixtures (import paths come from pytest.ini).

Unit tests use nothing here. Integration and API tests (TMFD_INTEGRATION=1, run by
tests/run_integration.py against the throw-away `tmfd_rule_str_test` database) use the
database fixtures below; imports stay inside the fixtures so a unit run never touches
PostgreSQL.
"""
import pytest


@pytest.fixture(scope='module')
def client():
    from fastapi.testclient import TestClient
    from app.db.session import engine
    from app.main import app
    assert engine.url.database == 'tmfd_rule_str_test'
    return TestClient(app)


@pytest.fixture(scope='module')
def actors():
    from app.db.session import SessionLocal
    from tests.support.factories import make_user
    with SessionLocal() as db:
        return {role: make_user(db, role) for role in ('ANALYST', 'COMPLIANCE_OFFICER', 'ADMIN')}


@pytest.fixture
def db():
    """Session with every rule reset to its default parameters; rolled back afterwards."""
    from app.db.session import SessionLocal
    from app.db.models import Rule
    from app.rules.parameters import DEFAULT_PARAMETERS
    with SessionLocal() as session:
        for code, defaults in DEFAULT_PARAMETERS.items():
            rule = session.get(Rule, code)
            rule.parameters = defaults.copy()
            rule.is_active = True
        session.commit()
        yield session
        session.rollback()


@pytest.fixture
def entities(db):
    from tests.support.factories import make_entities
    return make_entities(db)
