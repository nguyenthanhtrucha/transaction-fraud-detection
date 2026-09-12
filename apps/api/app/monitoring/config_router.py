"""HTTP routes for the scoring configuration (alert threshold, risk-level cut-offs, group weights).

Read: any console role. Write: ADMIN only, optimistic-locked and audited.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.errors import Conflict, Invalid, NotFound
from app.db.models import User
from app.db.session import get_db
from app.identity.permissions import require_roles
from app.monitoring import system_config
from app.monitoring.schemas import ConfigUpdate

router = APIRouter(prefix="/config", tags=["system configuration"])


@router.get("")
def read_config(db: Session = Depends(get_db),
                _user: User = Depends(require_roles("ANALYST", "COMPLIANCE_OFFICER", "ADMIN"))):
    return system_config.get_all(db)


@router.put("/{key}")
def update_config(key: str, payload: ConfigUpdate, db: Session = Depends(get_db),
                  user: User = Depends(require_roles("ADMIN"))):
    if key not in system_config.CONFIG_KEYS:
        raise NotFound("Khóa cấu hình không tồn tại")
    try:
        system_config.set_value(db, key, payload.value, user_id=user.user_id,
                                expected_version=payload.expected_version, reason=payload.reason)
    except system_config.ConfigConflict as exc:
        raise Conflict(str(exc)) from exc
    except ValueError as exc:
        raise Invalid(str(exc)) from exc
    db.commit()
    return system_config.get_all(db)
