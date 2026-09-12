"""Regression tests for the synthetic data generator (no database needed)."""
import unittest
from collections import defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.core import regulatory
from app.core.ids import FINGERPRINT_RE, is_valid_account_number
from app.rules.registry import RULE_CLASS_MAP
from database.generators.history import build_dataset
from database.generators.vn_reference import MOBILE_PREFIXES, PROVINCE_NAMES

NOW = datetime(2026, 9, 11, 3, 0, tzinfo=timezone.utc)
VN = ZoneInfo('Asia/Ho_Chi_Minh')
CASH = {'CASH_DEPOSIT', 'CASH_WITHDRAWAL'}


class GeneratorRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = build_dataset(seed=7, customers=300, days=30, now=NOW)
        cls.accounts = {a.account_number: (p, a) for p in cls.ds.parties for a in p.accounts()}

    def test_volume_and_transaction_types(self):
        self.assertGreater(len(self.ds.transactions), 5000)
        types = {t.transaction_type for t in self.ds.transactions}
        self.assertEqual(types, {'TRANSFER', 'QR_PAYMENT', 'BILL_PAYMENT', 'CARD_PAYMENT', 'WALLET_TOPUP',
                                 'WALLET_WITHDRAW', 'CASH_DEPOSIT', 'CASH_WITHDRAWAL'})

    def test_business_identifiers_are_valid_and_unique(self):
        numbers = [a.account_number for p in self.ds.parties for a in p.accounts()]
        self.assertEqual(len(numbers), len(set(numbers)))
        for p in self.ds.parties:
            for a in p.accounts():
                self.assertTrue(is_valid_account_number(a.account_number, a.account_type), a.account_number)
            for d in p.devices:
                self.assertRegex(d.fingerprint, FINGERPRINT_RE)
        phones = [p.phone_number for p in self.ds.parties if p.phone_number]
        self.assertEqual(len(phones), len(set(phones)))
        keys = [t.idempotency_key for t in self.ds.transactions]
        self.assertEqual(len(keys), len(set(keys)))

    def test_transactions_respect_the_ingestion_contract(self):
        for t in self.ds.transactions:
            self.assertGreater(t.amount, 0)
            self.assertEqual(t.amount, int(t.amount))
            self.assertLessEqual(t.occurred_at, NOW)
            self.assertGreaterEqual(t.received_at, t.occurred_at)
            if t.transaction_type == 'CASH_DEPOSIT':
                self.assertIsNone(t.source)
                self.assertIn(t.destination, self.accounts)
            elif t.transaction_type == 'CASH_WITHDRAWAL':
                self.assertIsNone(t.destination)
                self.assertIn(t.source, self.accounts)
            else:
                self.assertIn(t.source, self.accounts)
                self.assertIn(t.destination, self.accounts)
                self.assertNotEqual(t.source, t.destination)
            if t.transaction_type in CASH:
                self.assertIn(t.channel, {'ATM', 'COUNTER'})
            self.assertEqual(t.transaction_type == 'CARD_PAYMENT', t.channel in {'POS', 'ECOMMERCE'})
            if t.device is not None:
                self.assertIn(t.channel, {'MOBILE_BANKING', 'INTERNET_BANKING', 'EWALLET_APP'})
            if t.source:
                _party, account = self.accounts[t.source]
                self.assertLessEqual(account.opened_at, t.occurred_at)

    def test_vietnamese_formats(self):
        prefixes = {p for p, _w in MOBILE_PREFIXES}
        for p in self.ds.parties:
            self.assertIn(p.province_code, PROVINCE_NAMES)
            if p.customer_type == 'INDIVIDUAL':
                self.assertEqual(len(p.full_name.split()), 3)
                self.assertIn(p.phone_number[:3], prefixes)
                self.assertEqual(len(p.phone_number), 10)
            if p.email:
                self.assertTrue(p.email.endswith('@example.com'))

    def test_wallet_monthly_limit(self):
        spent = defaultdict(int)
        for t in self.ds.transactions:
            party_account = self.accounts.get(t.source)
            if party_account and party_account[1].account_type == 'EWALLET':
                spent[(t.source, t.occurred_at.astimezone(VN).strftime('%Y-%m'))] += t.amount
        self.assertTrue(all(total <= regulatory.EWALLET_MONTHLY_LIMIT_VND for total in spent.values()))

    def test_every_detection_rule_has_a_scenario(self):
        expected = set().union(*(s.expected_rules for s in self.ds.scenarios))
        self.assertEqual(expected, set(RULE_CLASS_MAP))
        for s in self.ds.scenarios:
            self.assertEqual(sum(1 for t in s.transactions if t.label), 1, s.code)
        self.assertTrue(any(not s.expected_rules for s in self.ds.scenarios), 'cần kịch bản hợp lệ đối chứng')

    def test_same_seed_reproduces_the_dataset(self):
        other = build_dataset(seed=7, customers=300, days=30, now=NOW)
        signature = lambda ds: [(t.idempotency_key, t.occurred_at, t.amount, t.source, t.destination)
                                for t in ds.transactions]
        self.assertEqual(signature(self.ds), signature(other))
        self.assertEqual([p.full_name for p in self.ds.parties], [p.full_name for p in other.parties])


if __name__ == '__main__':
    unittest.main()
