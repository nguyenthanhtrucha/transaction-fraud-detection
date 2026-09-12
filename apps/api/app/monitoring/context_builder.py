"""Build parameter-specific contexts using one immutable rule-catalog snapshot."""
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select, tuple_

from app.core import regulatory
from app.db.models import Account, Customer, CustomerDevice, Device, Rule, Transaction, Watchlist
from app.rules.context import AccountWindowStats, BaselineStats, RiskContext
from app.rules.parameters import validate_parameters
from app.monitoring.auth_signals import auth_evidence

VN_TZ = ZoneInfo('Asia/Ho_Chi_Minh')
# Dịch chuyển tiền (không phải thanh toán hàng hoá/dịch vụ): đầu vào của TM-02/03/04.
MOVEMENT_TYPES = frozenset({'TRANSFER', 'CASH_DEPOSIT', 'CASH_WITHDRAWAL'})


def _stats(rows, counterparty):
    return AccountWindowStats(len(rows), sum((r.amount for r in rows), Decimal('0')),
        len({getattr(r, counterparty) for r in rows if getattr(r, counterparty)}))


def _baseline(rows, minimum):
    amounts = [Decimal(str(r.amount)) for r in rows]
    average = sum(amounts, Decimal('0')) / len(amounts) if amounts else Decimal('0')
    variance = sum(((v-average)**2 for v in amounts), Decimal('0')) / len(amounts) if amounts else Decimal('0')
    return BaselineStats(average, variance.sqrt(), len(amounts), minimum)


def _vn_day_start(moment):
    return moment.astimezone(VN_TZ).replace(hour=0, minute=0, second=0, microsecond=0)


def _cash_daily_totals(db, tx, customer, days):
    """Tổng mọi giao dịch tiền mặt của khách hàng theo ngày giờ Việt Nam.

    Khoản 3 Điều 3 Luật PCRT 2022 quy định cộng một hoặc nhiều giao dịch tiền
    mặt trong ngày; không tách riêng chiều nộp và rút. ``days`` tính cả hôm nay
    và giao dịch hiện tại chưa được commit vào lịch sử truy vấn.
    """
    account_ids = select(Account.account_id).where(Account.customer_id == customer.customer_id)
    since = _vn_day_start(tx.occurred_at) - timedelta(days=days - 1)
    rows = db.execute(select(Transaction.occurred_at, Transaction.amount).where(
        or_(Transaction.source_account_id.in_(account_ids),
            Transaction.destination_account_id.in_(account_ids)),
        Transaction.transaction_type.in_(regulatory.CASH_TYPES),
        Transaction.currency == tx.currency,
        Transaction.occurred_at >= since, Transaction.occurred_at < tx.occurred_at,
    )).all()
    totals = {}
    for occurred, amount in rows:
        day = occurred.astimezone(VN_TZ).date()
        totals[day] = totals.get(day, Decimal('0')) + amount
    today = tx.occurred_at.astimezone(VN_TZ).date()
    totals[today] = totals.get(today, Decimal('0')) + tx.amount
    return totals, today


def build_context(db, tx):
    # SHARE locks keep versions stable until scoring commits; no second version lookup.
    rows = db.scalars(select(Rule).order_by(Rule.rule_code).with_for_update(read=True)).all()
    snapshots = {r.rule_code: {'version': r.version, 'weight': float(r.weight), 'group': r.rule_group,
        'parameters': deepcopy(r.parameters), 'is_active': r.is_active} for r in rows}
    for code, cfg in snapshots.items():
        if cfg['is_active']:
            validate_parameters(code, cfg['parameters'])
    active = {code: cfg['parameters'] for code, cfg in snapshots.items() if cfg['is_active']}

    source = db.get(Account, tx.source_account_id) if tx.source_account_id else None
    destination = db.get(Account, tx.destination_account_id) if tx.destination_account_id else None
    account = source or destination
    account_id = account.account_id if account else None
    customer = db.get(Customer, account.customer_id) if account else None
    destination_customer = db.get(Customer, destination.customer_id) if destination else None
    device = db.get(Device, tx.device_id) if tx.device_id else None
    binding = db.get(CustomerDevice, (customer.customer_id, device.device_id)) if device and customer else None

    hours = [0]
    for p in active.values():
        hours.extend([p.get('W_hours', 0), p.get('W_minutes', 0)/60,
                      p.get('W_baseline_days', 0)*24])
    since = tx.occurred_at - timedelta(hours=max(hours))
    history = db.scalars(select(Transaction).where(
        or_(Transaction.source_account_id == account_id, Transaction.destination_account_id == account_id),
        Transaction.occurred_at >= since, Transaction.occurred_at < tx.occurred_at,
        Transaction.currency == tx.currency,
    ).order_by(Transaction.occurred_at, Transaction.transaction_id)).all() if account_id else []
    outbound = [r for r in history if r.source_account_id == account_id]
    inbound = [r for r in history if r.destination_account_id == account_id]
    prior_ip = 0
    if tx.ip_address and account_id:
        prior_ip = db.scalar(select(func.count()).select_from(Transaction).where(
            or_(Transaction.source_account_id == account_id, Transaction.destination_account_id == account_id),
            Transaction.ip_address == tx.ip_address, Transaction.occurred_at < tx.occurred_at)) or 0

    # Country supplied by the trusted ingestion source; do not infer it from random IPs.
    country = tx.ip_country_code
    # Watchlist stores readable business keys; look up only the entities of this transaction.
    candidates = []
    if destination:
        candidates.append(('ACCOUNT', destination.account_number))
    if destination_customer:
        candidates.append(('CUSTOMER', destination_customer.customer_code))
    if tx.ip_address:
        candidates.append(('IP', str(tx.ip_address)))
    if country:
        candidates.append(('COUNTRY', country))
    if device:
        candidates.append(('DEVICE', device.device_fingerprint))
    listed = set()
    if candidates:
        listed = set(db.execute(select(Watchlist.entity_type, Watchlist.entity_value).where(
            Watchlist.is_active.is_(True), Watchlist.effective_from <= tx.occurred_at,
            or_(Watchlist.expires_at.is_(None), Watchlist.expires_at > tx.occurred_at),
            tuple_(Watchlist.entity_type, Watchlist.entity_value).in_(candidates))).all())

    # Cash totals per Vietnamese calendar day: shared by the LVTR flag and TM-01.
    cash_totals, today = {}, None
    is_cash_vnd = tx.transaction_type in regulatory.CASH_TYPES and tx.currency == 'VND'
    if is_cash_vnd and customer:
        days = int(active['TM-01']['W_days']) if 'TM-01' in active else 1
        cash_totals, today = _cash_daily_totals(db, tx, customer, days)
    flags = []
    if cash_totals and cash_totals[today] >= regulatory.LVTR_CASH_DAILY_VND:
        flags.append(regulatory.FLAG_LVTR_CASH)
    if (tx.transaction_type in regulatory.ELECTRONIC_TRANSFER_TYPES and tx.currency == 'VND'
            and tx.amount >= regulatory.EFT_DOMESTIC_VND):
        flags.append(regulatory.FLAG_EFT_DOMESTIC)

    root = RiskContext(transaction_id=tx.transaction_id, occurred_at=tx.occurred_at,
        amount=tx.amount, transaction_type=tx.transaction_type, channel=tx.channel,
        source_account_id=tx.source_account_id, destination_account_id=tx.destination_account_id,
        customer_id=customer.customer_id if customer else None,
        customer_risk_level=customer.risk_level if customer else 'MEDIUM', device_id=tx.device_id,
        ip_address=str(tx.ip_address) if tx.ip_address else None,
        ip_is_new=bool(tx.ip_address and account_id and not prior_ip), ip_country_code=country,
        is_watchlisted_ip=bool(tx.ip_address and ('IP', str(tx.ip_address)) in listed),
        is_watchlisted_country=bool(country and ('COUNTRY', country) in listed),
        is_watchlisted_device=bool(device and ('DEVICE', device.device_fingerprint) in listed),
        is_watchlisted_destination=bool(
            (destination and ('ACCOUNT', destination.account_number) in listed)
            or (destination_customer and ('CUSTOMER', destination_customer.customer_code) in listed)),
        regulatory_flags=flags, has_sufficient_history=bool(history), rule_snapshots=snapshots)

    for code, p in active.items():
        if code == 'AUTH-SIG-01':
            continue
        ctx = replace(root, rule_contexts={}, rule_snapshots={})
        new_minutes = p.get('N_device_new_minutes')
        if new_minutes is not None:
            # "Mới" = khách hàng này bắt đầu dùng thiết bị trong N phút gần đây.
            elapsed = (tx.occurred_at - binding.first_seen_at).total_seconds() if binding else None
            ctx.device_is_new = elapsed is not None and 0 <= elapsed < new_minutes * 60
        if code == 'TM-01':
            ratio = Decimal(str(p['R_near_ratio']))
            if cash_totals:
                threshold = Decimal(str(p['T_cash_amount']))
                floor = threshold * ratio
                ctx.structuring_kind = 'CASH'
                ctx.cash_day_total = cash_totals[today]
                ctx.near_threshold_cash_days = sum(floor <= total < threshold for total in cash_totals.values())
            elif tx.transaction_type in regulatory.ELECTRONIC_TRANSFER_TYPES and source is not None:
                threshold = Decimal(str(p['T_eft_amount']))
                floor = threshold * ratio
                start = tx.occurred_at - timedelta(hours=p['W_hours'])
                ctx.structuring_kind = 'EFT'
                ctx.near_threshold_eft_count = sum(
                    r.occurred_at >= start and r.transaction_type in regulatory.ELECTRONIC_TRANSFER_TYPES
                    and floor <= r.amount < threshold for r in outbound
                ) + int(floor <= tx.amount < threshold)
        if code in {'TM-02', 'TM-03'}:
            start = tx.occurred_at - timedelta(hours=p['W_hours'])
            ins = [r for r in inbound if r.occurred_at >= start and r.transaction_type in MOVEMENT_TYPES]
            outs = [r for r in outbound if r.occurred_at >= start and r.transaction_type in MOVEMENT_TYPES]
            if ins:
                # Money sent before the first incoming payment is not pass-through.
                outs = [r for r in outs if r.occurred_at >= ins[0].occurred_at]
            ctx.inbound_window = _stats(ins, 'source_account_id')
            ctx.outbound_window = _stats(outs, 'destination_account_id')
        if code in {'TM-05', 'FRD-04'}:
            start = tx.occurred_at - timedelta(days=p['W_baseline_days'])
            ctx.baseline = _baseline([r for r in outbound if r.occurred_at >= start], p['N_min_history'])
        if code == 'TM-07':
            # Chỉ đánh giá tài khoản chủ thể (nguồn; hoặc tài khoản nhận khi nộp tiền mặt), như các rule khác.
            ctx.new_account_activity = _new_account_activity(db, tx, account, p)
        if code == 'FRD-01':
            start = tx.occurred_at - timedelta(minutes=p['W_minutes'])
            count = db.scalar(select(func.count()).select_from(Transaction).where(
                or_(Transaction.source_account_id == account_id, Transaction.destination_account_id == account_id),
                Transaction.occurred_at >= start, Transaction.occurred_at < tx.occurred_at)) or 0
            ctx.velocity_by_account = AccountWindowStats(count=count + 1)
            if tx.device_id:
                count = db.scalar(select(func.count()).select_from(Transaction).where(
                    Transaction.device_id == tx.device_id, Transaction.occurred_at >= start,
                    Transaction.occurred_at < tx.occurred_at)) or 0
                ctx.velocity_by_device = AccountWindowStats(count=count+1)
        if code in {'FRD-02', 'FRD-04'}:
            auth = auth_evidence(db, account_id, tx.occurred_at, snapshots.get('AUTH-SIG-01'), p.get('W_hours'))
            ctx.auth_signal_score, ctx.auth_failed_otp_count = auth['score'], auth['otp_count']
            ctx.auth_signal_triggered, ctx.auth_event_ids = auth['triggered'], auth['event_ids']
            if code == 'FRD-04' and binding:
                age = (tx.occurred_at - binding.first_seen_at).total_seconds()
                ctx.device_is_new = ctx.device_is_new and age <= p['W_hours']*3600
        if code == 'FRD-05' and tx.device_id and customer:
            start = tx.occurred_at - timedelta(days=p['W_days'])
            others = db.scalar(select(func.count(func.distinct(Account.customer_id)))
                .select_from(Transaction).join(Account, Account.account_id == Transaction.source_account_id)
                .where(Transaction.device_id == tx.device_id, Transaction.occurred_at >= start,
                       Transaction.occurred_at < tx.occurred_at,
                       Account.customer_id != customer.customer_id)) or 0
            ctx.device_customer_count = others + 1
        if code == 'TM-04':
            ctx.local_graph_edges, ctx.graph_truncated = _build_local_graph(db, tx, p)
        root.rule_contexts[code] = ctx
    return root


def _new_account_activity(db, tx, acc, p):
    """Khối lượng giao dịch (hai chiều) trong W_hours của tài khoản chủ thể nếu còn mới mở."""
    age_limit = timedelta(days=p['N_account_age_days'])
    if acc is None or acc.opened_at > tx.occurred_at or tx.occurred_at - acc.opened_at > age_limit:
        return []
    start = tx.occurred_at - timedelta(hours=p['W_hours'])
    count, total = db.execute(select(func.count(), func.coalesce(func.sum(Transaction.amount), 0)).where(
        or_(Transaction.source_account_id == acc.account_id, Transaction.destination_account_id == acc.account_id),
        Transaction.occurred_at >= start, Transaction.occurred_at < tx.occurred_at,
        Transaction.currency == tx.currency)).one()
    return [{'account_id': str(acc.account_id), 'account_number': acc.account_number,
             'age_days': (tx.occurred_at - acc.opened_at).days,
             'count': int(count) + 1, 'total': Decimal(total) + tx.amount}]


def _build_local_graph(db, tx, p):
    # Search historical paths from current destination back to current source.
    frontier = {tx.destination_account_id} if tx.destination_account_id else set()
    visited, edges = set(frontier), []
    since = tx.occurred_at - timedelta(hours=p['W_hours'])
    for _ in range(p['N_max_depth']-1):
        if not frontier:
            break
        remaining = p['N_max_edges']-len(edges)
        rows = db.execute(select(Transaction.source_account_id, Transaction.destination_account_id,
                                 Transaction.amount).where(
            Transaction.source_account_id.in_(frontier), Transaction.destination_account_id.isnot(None),
            Transaction.transaction_type == 'TRANSFER',
            Transaction.occurred_at >= since, Transaction.occurred_at < tx.occurred_at,
            Transaction.currency == tx.currency,
        ).order_by(Transaction.occurred_at.desc(), Transaction.transaction_id).limit(remaining+1)).all()
        truncated = len(rows) > remaining
        next_frontier = set()
        for src, dst, amount in rows[:remaining]:
            edges.append((str(src), str(dst), amount))
            if dst not in visited and dst != tx.source_account_id:
                next_frontier.add(dst)
                visited.add(dst)
        if truncated:
            return edges, True
        frontier = next_frontier
    return edges, False
