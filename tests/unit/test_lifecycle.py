import unittest
from types import SimpleNamespace
from decimal import Decimal
from unittest.mock import Mock
from app.core.lifecycle import transition, InvalidTransition, TRANSITIONS
from app.monitoring.pipeline import evaluate_transaction


class FeedbackRegressionTests(unittest.TestCase):
    def test_lifecycles_exhaustively_reject_skips_and_terminal_updates(self):
        for entity, states in TRANSITIONS.items():
            for source, allowed in states.items():
                for target in states:
                    obj = SimpleNamespace(status=source)
                    with self.subTest(entity=entity, source=source, target=target):
                        if target in allowed:
                            transition(entity, obj, target)
                            self.assertEqual(obj.status, target)
                        else:
                            with self.assertRaises(InvalidTransition):
                                transition(entity, obj, target)
                            self.assertEqual(obj.status, source)

    def test_worker_terminal_delivery_is_noop(self):
        for state in ['APPROVED', 'FLAGGED']:
            db = Mock()
            db.get.return_value = SimpleNamespace(status=state, transaction_id='tx',
                risk_score=Decimal('54'), risk_level='HIGH')
            result = evaluate_transaction(db, 'tx', Decimal('25'))
            self.assertTrue(result['skipped'])
            self.assertFalse(result['alert_created'])
            db.add.assert_not_called()
            db.execute.assert_not_called()
            db.commit.assert_called_once()

    def test_worker_rejects_processing_and_unknown_source(self):
        for state in ['PROCESSING', 'INVALID']:
            db = Mock()
            db.get.return_value = SimpleNamespace(status=state)
            with self.assertRaises(InvalidTransition):
                evaluate_transaction(db, 'tx', Decimal('25'))
            db.flush.assert_not_called()

    def test_threshold_defaults_to_medium_boundary(self):
        from app.core.config import Settings
        defaults = Settings(_env_file=None, database_url='postgresql://unused', jwt_secret_key='x' * 32)
        self.assertEqual(defaults.default_alert_threshold, 25)
