"""Console read helpers: time windows, SLA and business-day grouping."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import column
from sqlalchemy.dialects import postgresql

from app.core.read_helpers import business_day, corridor, since_for_window, sla_hours_remaining


def test_time_windows():
    since = since_for_window('24h')
    assert abs((datetime.now(timezone.utc) - since) - timedelta(hours=24)) < timedelta(seconds=5)
    assert since_for_window('all') is None and since_for_window(None) is None
    assert since_for_window('bogus') is None


def test_sla_hours_remaining():
    created = datetime.now(timezone.utc) - timedelta(hours=10)
    assert 13.8 <= sla_hours_remaining(created, 24) <= 14.0
    assert 13.8 <= sla_hours_remaining(created.replace(tzinfo=None), 24) <= 14.0
    assert sla_hours_remaining(None, 24) is None


def test_corridor_labels():
    assert corridor('VN', 'KP') == 'VN → KP'
    assert corridor('VN', None) == 'VN → ?'
    assert corridor(None, None) is None


def test_business_day_uses_vietnam_time():
    sql = str(business_day(column('occurred_at')).compile(dialect=postgresql.dialect()))
    assert sql == "date(timezone('Asia/Ho_Chi_Minh', occurred_at))"
