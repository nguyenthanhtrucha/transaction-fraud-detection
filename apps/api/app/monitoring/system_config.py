"""Read/write the system_config store with safe fallbacks and validation.

Fallback order for a key: database row -> DEFAULTS -> settings (threshold only).
Every write bumps `version` and records an audit entry (caller commits).
"""
import logging
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import SystemConfig
from app.audit.service import write_audit

log = logging.getLogger("tmfd.config")

DEFAULTS: dict = {
    "alert_threshold": 25,
    "risk_levels": {"medium": 25, "high": 50, "critical": 80},
    "group_weights": {"TM": 1.0, "FRD": 0.8, "WL": 1.4},
}

CONFIG_KEYS = tuple(DEFAULTS)


def _row(db: Session, key: str) -> SystemConfig | None:
    try:
        return db.get(SystemConfig, key)
    except Exception:
        db.rollback()
        return None


def get_value(db: Session, key: str):
    if key not in DEFAULTS:
        raise KeyError(key)
    row = _row(db, key)
    if row is not None:
        return row.value
    if key == "alert_threshold":
        return float(settings.default_alert_threshold)
    return DEFAULTS[key]


def get_all(db: Session) -> dict:
    out: dict = {"versions": {}}
    for key in CONFIG_KEYS:
        row = _row(db, key)
        out[key] = row.value if row is not None else get_value(db, key)
        out["versions"][key] = row.version if row is not None else 0
    return out


def get_alert_threshold(db: Session) -> Decimal:
    try:
        return Decimal(str(get_value(db, "alert_threshold")))
    except Exception:
        return Decimal(str(settings.default_alert_threshold))


def scoring_config(db: Session) -> dict:
    """Ranh giới mức rủi ro và hệ số nhóm cho một lần chấm điểm.

    Chạy bên trong transaction của worker (đang giữ khoá giao dịch) nên không
    rollback khi lỗi: lỗi CSDL làm job thất bại và được thử lại. Giá trị hỏng
    trong bảng thì dùng DEFAULTS thay vì chấm sai.
    """
    rows = dict(db.execute(select(SystemConfig.key, SystemConfig.value)
                           .where(SystemConfig.key.in_(("risk_levels", "group_weights")))).all())
    out = {}
    for key in ("risk_levels", "group_weights"):
        value = rows.get(key, DEFAULTS[key])
        try:
            validate(key, value)
        except (ValueError, TypeError, KeyError):
            log.warning("system_config.%s không hợp lệ, dùng giá trị mặc định", key)
            value = DEFAULTS[key]
        out[key] = value
    return out


def validate(key: str, value) -> None:
    if key == "alert_threshold":
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not (1 <= value <= 100):
            raise ValueError("alert_threshold phải là số trong khoảng 1..100")
    elif key == "risk_levels":
        if not isinstance(value, dict) or set(value) != {"medium", "high", "critical"}:
            raise ValueError("risk_levels cần đủ 3 khóa: medium, high, critical")
        m, h, c = value["medium"], value["high"], value["critical"]
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (m, h, c)):
            raise ValueError("Ngưỡng mức rủi ro phải là số")
        if not (0 < m < h < c <= 100):
            raise ValueError("Cần 0 < medium < high < critical <= 100")
    elif key == "group_weights":
        if not isinstance(value, dict) or set(value) != {"TM", "FRD", "WL"}:
            raise ValueError("group_weights cần đủ 3 khóa: TM, FRD, WL")
        for name, v in value.items():
            if not isinstance(v, (int, float)) or isinstance(v, bool) or not (0 <= v <= 5):
                raise ValueError(f"Trọng số {name} phải là số trong khoảng 0..5")
    else:
        raise KeyError(key)


class ConfigConflict(ValueError):
    """expected_version không khớp phiên bản đang lưu (optimistic lock) — HTTP 409."""


def set_value(db: Session, key: str, value, *, user_id, expected_version: int | None, reason: str):
    validate(key, value)
    row = _row(db, key)
    current_version = row.version if row is not None else 0
    if expected_version is not None and expected_version != current_version:
        raise ConfigConflict("Cấu hình đã được thay đổi bởi người khác; tải lại giá trị mới")
    before = {"value": row.value, "version": current_version} if row is not None else {"value": None, "version": 0}
    if row is None:
        row = SystemConfig(key=key, value=value, version=1, updated_by=user_id)
        db.add(row)
    else:
        row.value = value
        row.version = current_version + 1
        row.updated_by = user_id
        from datetime import datetime, timezone
        row.updated_at = datetime.now(timezone.utc)
    write_audit(db, user_id=user_id, action="UPDATE_CONFIG", target_table="system_config",
                target_id=key, target_code=key, before_value=before,
                after_value={"value": value, "version": row.version}, reason=reason)
    return row
