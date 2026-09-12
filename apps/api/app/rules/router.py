"""HTTP routes for the rule catalogue: read for every console role, changes for ADMIN."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.models import User
from app.db.session import get_db
from app.identity.permissions import require_roles
from app.rules import service
from app.rules.parameters import DEFAULT_PARAMETERS
from app.rules.schemas import RuleUpdate

router = APIRouter(prefix='/rules', tags=['rule configuration'])
CONSOLE_ROLES = ('ANALYST', 'COMPLIANCE_OFFICER', 'ADMIN')


@router.get('')
def list_rules(db: Session = Depends(get_db), user=Depends(require_roles(*CONSOLE_ROLES))):
    return service.list_rules(db)


@router.get('/parameter-defaults')
def parameter_defaults(user=Depends(require_roles('ADMIN'))):
    return DEFAULT_PARAMETERS


@router.get('/{rule_code}/versions')
def rule_versions(rule_code: str, db: Session = Depends(get_db), user=Depends(require_roles(*CONSOLE_ROLES))):
    return service.rule_versions(db, rule_code)


@router.put('/{rule_code}')
def update_rule(rule_code: str, payload: RuleUpdate, db: Session = Depends(get_db),
                user: User = Depends(require_roles('ADMIN'))):
    return service.update_rule(db, rule_code, payload, user)
