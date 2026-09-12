"""Rule configuration: every change is a new immutable version with a reason (audited).

Alerts and rule matches reference (rule_code, version), so changing a rule never
rewrites the evidence of past evaluations.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.audit.service import write_audit
from app.core.errors import Conflict, Invalid, NotFound
from app.db.models import Rule, RuleVersion, User
from app.rules.parameters import validate_parameters
from app.rules.schemas import RuleUpdate


def serialize(row: Rule) -> dict:
    return {'rule_code': row.rule_code, 'rule_name': row.rule_name, 'rule_group': row.rule_group,
            'description': row.description, 'weight': float(row.weight), 'parameters': row.parameters,
            'is_active': row.is_active, 'is_standalone_alert': row.is_standalone_alert,
            'version': row.version, 'updated_at': row.updated_at.isoformat() if row.updated_at else None}


def list_rules(db: Session) -> list[dict]:
    return [serialize(r) for r in db.query(Rule).order_by(Rule.rule_code)]


def rule_versions(db: Session, rule_code: str) -> list[dict]:
    rows = (db.query(RuleVersion, User.username).outerjoin(User, RuleVersion.changed_by == User.user_id)
            .filter(RuleVersion.rule_code == rule_code).order_by(RuleVersion.version.desc()).all())
    if not rows:
        raise NotFound('Không tìm thấy rule')
    return [{'version': v.version, 'weight': float(v.weight), 'parameters': v.parameters,
             'is_active': v.is_active, 'change_reason': v.change_reason,
             'source_reference': v.source_reference, 'changed_by_username': username,
             'effective_from': v.effective_from} for v, username in rows]


def update_rule(db: Session, rule_code: str, payload: RuleUpdate, user: User) -> dict:
    row = db.get(Rule, rule_code, with_for_update=True)
    if not row:
        raise NotFound('Không tìm thấy rule')
    if row.version != payload.expected_version:
        raise Conflict('Rule đã được sửa bởi người khác; tải lại phiên bản mới')
    try:
        parameters = validate_parameters(rule_code, payload.parameters)
    except ValueError as exc:
        raise Invalid(str(exc)) from exc
    if rule_code == 'AUTH-SIG-01' and payload.weight != 0:
        raise Invalid('AUTH-SIG-01 không có trọng số cảnh báo độc lập')
    before = serialize(row)
    now = datetime.now(timezone.utc)
    row.parameters, row.weight, row.is_active = parameters, payload.weight, payload.is_active
    row.version += 1
    row.updated_by = user.user_id
    row.updated_at = now
    # Mỗi phiên bản là một bản ghi bất biến; cảnh báo tham chiếu đúng (rule_code, version).
    db.add(RuleVersion(rule_code=rule_code, version=row.version, weight=payload.weight, parameters=parameters,
                       is_active=payload.is_active, change_reason=payload.reason,
                       source_reference=payload.source_reference, changed_by=user.user_id, effective_from=now))
    write_audit(db, user_id=user.user_id, action='UPDATE_RULE', target_table='rules',
                target_id=rule_code, target_code=rule_code, before_value=before, after_value=serialize(row),
                reason=payload.reason)
    db.commit()
    return serialize(row)
