"""Shared read helpers for the console (analyst/compliance/admin) list & detail APIs.

Pure functions and SQL expression builders only — the ingestion path and rule
engine never import this.
"""
from datetime import datetime, timezone

from sqlalchemy import func, literal_column

# Ngày nghiệp vụ tính theo giờ Việt Nam (như tổng tiền mặt theo ngày trong context builder).
BUSINESS_TIMEZONE = 'Asia/Ho_Chi_Minh'


def business_day(column):
    """Ngày theo giờ Việt Nam của một cột timestamptz (biểu đồ theo ngày khớp ngày làm việc)."""
    return func.date(func.timezone(literal_column(f"'{BUSINESS_TIMEZONE}'"), column))


WINDOWS_HOURS = {"24h": 24, "7d": 24 * 7, "30d": 24 * 30, "90d": 24 * 90, "all": None}

# Triage / investigation SLA targets in hours, mirrored by the frontend SlaIndicator.
ALERT_SLA_HOURS = 24
CASE_SLA_HOURS = 72
APPROVAL_SLA_HOURS = 48


def since_for_window(window: str | None):
    hours = WINDOWS_HOURS.get(window or "all")
    if not hours:
        return None
    from datetime import timedelta
    return datetime.now(timezone.utc) - timedelta(hours=hours)


def sla_hours_remaining(created_at: datetime, target_hours: int) -> float | None:
    if created_at is None:
        return None
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    elapsed = (datetime.now(timezone.utc) - created_at).total_seconds() / 3600
    return round(target_hours - elapsed, 1)


def corridor(src_country: str | None, dst_country: str | None) -> str | None:
    if src_country and dst_country:
        return f"{src_country} → {dst_country}"
    if src_country:
        return f"{src_country} → ?"
    if dst_country:
        return f"? → {dst_country}"
    return None
