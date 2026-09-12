"""Authentication evidence uses versioned rule parameters and explicit event time."""
from datetime import timedelta

from sqlalchemy import select

from app.db.models import AuthEvent, Rule
from app.rules.parameters import validate_parameters


def auth_evidence(db, account_id, occurred_at, configuration, window_hours=None):
    if not account_id or not configuration or not configuration['is_active']:
        return {'score': 0.0, 'otp_count': 0, 'triggered': False, 'event_ids': []}
    p = validate_parameters('AUTH-SIG-01', configuration['parameters'])
    hours = min(p['W_hours'], window_hours) if window_hours is not None else p['W_hours']
    rows = db.execute(select(AuthEvent.auth_event_id, AuthEvent.event_type).where(
        AuthEvent.account_id == account_id,
        AuthEvent.occurred_at >= occurred_at - timedelta(hours=hours),
        AuthEvent.occurred_at <= occurred_at,
    ).order_by(AuthEvent.occurred_at)).all()
    failures = sum(event_type == 'OTP_FAILED' for _, event_type in rows)
    untrusted = sum(event_type == 'LOGIN_UNTRUSTED' for _, event_type in rows)
    score = max(p['S_otp'] if failures >= p['N_otp_failures'] else 0,
                p['S_untrusted'] if untrusted >= p['N_untrusted_logins'] else 0)
    return {'score': score, 'otp_count': failures, 'triggered': score >= p['S_threshold'],
            'event_ids': [str(event_id) for event_id, _ in rows]}


def load_auth_signals(db, account_id, occurred_at):
    row = db.get(Rule, 'AUTH-SIG-01')
    config = {'parameters': row.parameters, 'is_active': row.is_active} if row else None
    result = auth_evidence(db, account_id, occurred_at, config)
    return result['score'], result['otp_count']
