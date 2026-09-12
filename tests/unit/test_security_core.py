"""Security primitives, role vocabulary and business identifiers."""
import hashlib
from datetime import datetime, timezone

from app.core.config import settings
from app.core.ids import is_valid_account_number, luhn_valid, make_account_number, uuid7
from app.identity.roles import normalize_role, role_key
from app.core.security import (
    create_access_token, create_refresh_token, decode_token, hash_api_key, hash_password,
    session_deadline, verify_api_key, verify_password,
)


def test_password_hashing_round_trip():
    hashed = hash_password('Mật khẩu dài 12+')
    assert hashed != 'Mật khẩu dài 12+'
    assert verify_password('Mật khẩu dài 12+', hashed)
    assert not verify_password('sai mật khẩu', hashed)


def test_access_and_refresh_tokens_are_typed():
    access = decode_token(create_access_token('user-1', 'ANALYST'))
    assert (access['sub'], access['role'], access['type']) == ('user-1', 'ANALYST', 'access')
    # Login one hour ago (relative to now: a fixed date would expire and make the test rot).
    auth_time = datetime.fromtimestamp(int(datetime.now(timezone.utc).timestamp()) - 3600, timezone.utc)
    token, jti = create_refresh_token('user-1', auth_time=auth_time)
    refresh = decode_token(token)
    assert refresh['type'] == 'refresh' and refresh['jti'] == jti
    # Rotation keeps the login time, so the absolute session limit never moves.
    assert refresh['auth_time'] == int(auth_time.timestamp())
    assert refresh['exp'] == int(session_deadline(auth_time).timestamp())
    assert (session_deadline(auth_time) - auth_time).total_seconds() == settings.refresh_token_expire_hours * 3600


def test_tampered_or_foreign_tokens_are_rejected():
    token = create_access_token('user-1', 'ADMIN')
    assert decode_token(token[:-2] + ('AA' if token[-2:] != 'AA' else 'BB')) is None
    assert decode_token('not-a-jwt') is None


def test_ingestion_api_key_is_compared_by_hash():
    stored = hash_api_key('source-key')
    assert stored == hashlib.sha256(b'source-key').hexdigest()
    assert verify_api_key('source-key', stored)
    assert not verify_api_key('other-key', stored)


def test_role_vocabulary():
    assert normalize_role('compliance') == 'COMPLIANCE_OFFICER'
    assert normalize_role('ADMINISTRATOR') == 'ADMIN'
    assert normalize_role(' analyst ') == 'ANALYST'
    assert normalize_role('auditor') is None and normalize_role(None) is None
    assert role_key('ADMIN') == 'admin' and role_key('UNKNOWN') == 'analyst'


def test_account_numbers_and_uuid7():
    number = make_account_number('10', '079', 123456)
    assert len(number) == 12 and luhn_valid(number)
    assert is_valid_account_number(number, 'BANK')
    assert not is_valid_account_number(number[:-1] + str((int(number[-1]) + 1) % 10), 'BANK')
    assert is_valid_account_number('0912345678', 'EWALLET')
    assert not is_valid_account_number('0212345678', 'EWALLET')
    early, late = uuid7(1_700_000_000_000), uuid7(1_700_000_000_001)
    assert early.version == 7 and early < late
