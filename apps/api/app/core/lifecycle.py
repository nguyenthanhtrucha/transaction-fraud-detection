"""Lifecycle rules shared by alerts, cases and transactions.

Every status change goes through `transition`, which rejects a move the business does
not allow before any data is written (HTTP 409 through the domain error handler).
"""
from app.core.errors import Conflict

TRANSITIONS = {
    "alert": {"OPEN": {"IN_REVIEW"}, "IN_REVIEW": {"DISMISSED", "ESCALATED"},
              "ESCALATED": {"CLOSED"}, "DISMISSED": set(), "CLOSED": set()},
    "case": {"OPEN": {"INVESTIGATING"}, "INVESTIGATING": {"PENDING_APPROVAL"},
             "PENDING_APPROVAL": {"CLOSED"}, "CLOSED": set()},
    "transaction": {"PENDING": {"PROCESSING"}, "PROCESSING": {"APPROVED", "FLAGGED"},
                    "APPROVED": set(), "FLAGGED": set()},
}


class InvalidTransition(Conflict):
    pass


def require_transition(entity: str, source: str, target: str) -> None:
    if target not in TRANSITIONS.get(entity, {}).get(source, set()):
        raise InvalidTransition(f"Không thể chuyển {entity}: {source} → {target}")


def transition(entity: str, record, target: str) -> None:
    require_transition(entity, record.status, target)
    record.status = target
