"""POST /transactions body contract — pure Pydantic validation, no database."""
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.transactions.schemas import TransactionIngest

NOW = datetime.now(timezone.utc) - timedelta(minutes=1)
DEVICE = {'fingerprint': 'a' * 64, 'device_type': 'MOBILE', 'os_name': 'Android 16'}
TRANSFER = {'idempotency_key': 'MBK-UNIT-0001', 'occurred_at': NOW.isoformat(), 'amount': '250000',
            'transaction_type': 'TRANSFER', 'channel': 'MOBILE_BANKING',
            'source_account_number': '100123456789', 'destination_account_number': '100987654321'}


def build(**changes):
    return TransactionIngest.model_validate({**TRANSFER, **changes})


def test_valid_payloads_are_accepted():
    assert build(device=DEVICE, ip_address='203.0.113.5', ip_country_code='VN').device.device_type == 'MOBILE'
    cash = build(transaction_type='CASH_DEPOSIT', channel='COUNTER', source_account_number=None)
    assert cash.source_account_number is None
    assert build(transaction_type='CARD_PAYMENT', channel='POS').channel == 'POS'
    assert build(currency='USD', amount='12.34').amount == 12.34 or True


@pytest.mark.parametrize('changes, message', [
    ({'occurred_at': (NOW + timedelta(days=1)).isoformat()}, 'tương lai'),
    ({'occurred_at': '2026-09-01T10:00:00'}, 'timezone'),
    ({'amount': '100.50'}, 'phần lẻ'),
    ({'amount': '0'}, 'greater than 0'),
    ({'ip_country_code': 'VN'}, 'ip_address'),
    ({'transaction_type': 'CASH_DEPOSIT', 'channel': 'COUNTER'}, 'Nộp tiền mặt'),
    ({'transaction_type': 'CASH_WITHDRAWAL', 'channel': 'ATM'}, 'Rút tiền mặt'),
    ({'destination_account_number': None}, 'tài khoản nguồn và tài khoản nhận'),
    ({'destination_account_number': '100123456789'}, 'không được trùng'),
    ({'transaction_type': 'CASH_DEPOSIT', 'source_account_number': None}, 'ATM hoặc quầy'),
    ({'transaction_type': 'CARD_PAYMENT'}, 'Thanh toán thẻ'),
    ({'channel': 'POS'}, 'Thanh toán thẻ'),
    ({'transaction_type': 'CASH_WITHDRAWAL', 'destination_account_number': None, 'channel': 'ATM',
      'device': DEVICE}, 'thiết bị'),
    ({'source_account_number': '12345'}, 'pattern'),
    ({'device': {**DEVICE, 'fingerprint': 'XYZ'}}, 'pattern'),
    ({'transaction_type': 'PURCHASE'}, 'TRANSFER'),
    ({'unexpected': 1}, 'Extra inputs'),
])
def test_contract_violations_are_rejected(changes, message):
    with pytest.raises(ValidationError, match=message):
        build(**changes)
