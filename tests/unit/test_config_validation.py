"""system_config validation (alert threshold, risk-level cut-offs, group weights)."""
import pytest

from app.monitoring.system_config import DEFAULTS, validate


def test_defaults_are_valid():
    for key, value in DEFAULTS.items():
        validate(key, value)


@pytest.mark.parametrize('key, value', [
    ('alert_threshold', 0),
    ('alert_threshold', 101),
    ('alert_threshold', True),
    ('alert_threshold', '25'),
    ('risk_levels', {'medium': 50, 'high': 25, 'critical': 80}),
    ('risk_levels', {'medium': 25, 'high': 50}),
    ('risk_levels', {'medium': 25, 'high': 50, 'critical': 101}),
    ('risk_levels', {'medium': 25, 'high': 50, 'critical': 'high'}),
    ('group_weights', {'TM': 1, 'FRD': 1}),
    ('group_weights', {'TM': -1, 'FRD': 1, 'WL': 1}),
    ('group_weights', {'TM': 6, 'FRD': 1, 'WL': 1}),
    ('group_weights', {'TM': True, 'FRD': 1, 'WL': 1}),
])
def test_invalid_values_are_rejected(key, value):
    with pytest.raises(ValueError):
        validate(key, value)


def test_unknown_key_is_rejected():
    with pytest.raises(KeyError):
        validate('queue_stream', 'tmfd')
