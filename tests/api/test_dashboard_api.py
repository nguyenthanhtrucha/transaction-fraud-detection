"""Dashboard summary."""
import os
from datetime import date, datetime, timezone

import pytest

pytestmark = pytest.mark.skipif(os.environ.get('TMFD_INTEGRATION') != '1', reason='Dedicated PostgreSQL test DB required')

from sqlalchemy import literal, select

from app.core.read_helpers import business_day


def test_days_are_counted_in_vietnam_time(db):
    # 17:30 UTC on 11/09 is already 00:30 on 12/09 in Hà Nội / TP.HCM.
    late_evening_utc = datetime(2026, 9, 11, 17, 30, tzinfo=timezone.utc)
    assert db.scalar(select(business_day(literal(late_evening_utc)))) == date(2026, 9, 12)


def test_summary_shape_and_window_validation(client, actors):
    headers = actors['COMPLIANCE_OFFICER']['headers']
    body = client.get('/dashboard/summary', params={'days': 30}, headers=headers).json()
    assert body['window_days'] == 30
    assert {'transactions', 'alerts', 'cases', 'reports', 'effectiveness'} <= set(body)
    for series in (body['transactions']['by_day'], body['alerts']['by_day'], body['cases']['by_day']):
        assert all(set(point) == {'date', 'count'} for point in series)
    assert body['cases']['open_count'] == (body['cases']['by_status'].get('OPEN', 0)
                                          + body['cases']['by_status'].get('INVESTIGATING', 0))
    assert client.get('/dashboard/summary', params={'days': 0}, headers=headers).status_code == 422
