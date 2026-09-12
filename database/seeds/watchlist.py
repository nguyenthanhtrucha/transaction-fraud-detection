"""Reference watchlist entries with a public, citable source.

FATF "High-Risk Jurisdictions subject to a Call for Action" (black list):
Democratic People's Republic of Korea, Iran, Myanmar — statement of 13/02/2026,
unchanged at the 19/06/2026 plenary. The FATF grey list is not seeded as a
watchlist: Viet Nam itself is on it (June 2026), so it carries no signal for
domestic customers.
"""
from datetime import datetime, timezone

from sqlalchemy import select

from app.db.models import Watchlist

FATF_STATEMENT = datetime(2026, 2, 13, tzinfo=timezone.utc)
FATF_CALL_FOR_ACTION = {
    'KP': 'Triều Tiên',
    'IR': 'Iran',
    'MM': 'Myanmar',
}


def seed_reference_watchlist(db) -> int:
    added = 0
    for code, name in FATF_CALL_FOR_ACTION.items():
        exists = db.scalar(select(Watchlist.watchlist_id).where(
            Watchlist.entity_type == 'COUNTRY', Watchlist.entity_value == code, Watchlist.is_active.is_(True)))
        if exists:
            continue
        db.add(Watchlist(
            entity_type='COUNTRY', entity_value=code, source='FATF',
            reason=(f'{name} thuộc danh sách FATF "High-Risk Jurisdictions subject to a Call for Action" '
                    '(công bố 13/02/2026, giữ nguyên tại phiên họp 19/06/2026) — áp dụng biện pháp CDD tăng cường.'),
            effective_from=FATF_STATEMENT,
        ))
        added += 1
    db.flush()
    return added
