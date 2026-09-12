"""Fraud / AML scenarios, each built to exercise one detection rule, plus hard negatives.

A scenario is written once and replayed in two modes:
* history — steps placed at fixed offsets before an anchor in the past;
* live    — the same steps compressed into ~1-2 minutes of real time and sent
            to the ingestion API (steps marked ``keep`` stay back-dated, e.g.
            cash deposits on previous calendar days for TM-01).

Labels (expected rules) are ground truth for evaluation only; they are never
written into the database — alerts must come from the real rule engine.
"""
import random
from datetime import datetime, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from app.rules.parameters import DEFAULT_PARAMETERS
from database.generators.behavior import TxFactory, round_to
from database.generators.model import AuthSpec, DeviceSpec, Party, ScenarioResult, WatchlistSpec
from database.generators.vn_reference import ascii_fold

VN = ZoneInfo('Asia/Ho_Chi_Minh')
H = timedelta(hours=1)
M = timedelta(minutes=1)
D = timedelta(days=1)


class ScenarioContext:
    """Actor selection + clock. Subclasses implement `pick`, `pick_business`, `new_party`."""

    def __init__(self, rng: random.Random):
        self.rng = rng
        self.factory = TxFactory(rng)
        self.used: set[str] = set()
        self.anchor_at: datetime | None = None
        # Mốc phải giữ nguyên khi phát live (vd. nộp tiền mặt các NGÀY trước cho TM-01).
        self.fixed_moments: set[datetime] = set()

    # -- clock -------------------------------------------------------------
    def at(self, offset: timedelta, keep: bool = False) -> datetime:
        moment = self.anchor_at + offset
        if keep:
            self.fixed_moments.add(moment)
        return moment

    def is_quiet(self, party: Party, start: datetime, end: datetime) -> bool:
        """Tài khoản ngân hàng của `party` không có giao dịch nền trong [start, end].
        Phát live không biết trước giao dịch tương lai nên mặc định True."""
        return True

    # -- actors (overridden) -----------------------------------------------
    def pick(self, personas=None, *, predicate=None) -> Party:
        raise NotImplementedError

    def pick_business(self, persona: str) -> Party:
        raise NotImplementedError

    def new_party(self, persona: str, *, days_old: float, reason: str, watchlisted: bool = False) -> Party:
        """Tài khoản do kẻ gian dùng. `persona='mule_new'` = tài khoản mới mở (≤ 30 ngày);
        `watchlisted=True` = tài khoản đã nằm trong danh sách cảnh báo."""
        raise NotImplementedError

    # -- helpers -------------------------------------------------------------
    def new_device(self, device_type: str = 'MOBILE', moment: datetime | None = None) -> DeviceSpec:
        import hashlib
        os_name = self.rng.choice(['Android 16', 'Android 15', 'iOS 26'] if device_type == 'MOBILE' else ['Windows 11'])
        return DeviceSpec(hashlib.sha256(self.rng.randbytes(32)).hexdigest(), device_type, os_name,
                          moment or self.anchor_at)

    def fresh_vn_ip(self) -> str:
        # RFC 2544 (198.18.0.0/15, dải kiểm thử) — tách khỏi dải IP thường dùng để chắc chắn là "IP mới".
        return f'198.18.{self.rng.randint(0, 255)}.{self.rng.randint(1, 254)}'

    def foreign_ip(self) -> str:
        return f'192.0.2.{self.rng.randint(1, 254)}'   # RFC 5737 TEST-NET-1

    def event_id(self) -> UUID:
        return UUID(int=self.rng.getrandbits(128), version=4)

    def transfer(self, moment, source: Party, target: Party, amount, description, *, channel='MOBILE_BANKING',
                 device=None, ip=None, ip_country=None, label=None, from_wallet=False):
        src = source.wallet.account_number if from_wallet else source.bank.account_number
        return self.factory.make(moment, 'TRANSFER', channel, round_to(amount, 1_000), src, target.bank.account_number,
                                 description, party=source if device is None else None, device=device, ip=ip,
                                 ip_country=ip_country, label=label)


def _name(party: Party) -> str:
    return ascii_fold(party.full_name).upper()


# ---------------------------------------------------------------------------
# Kịch bản — mỗi hàm nhận context đã đặt anchor, trả ScenarioResult
# ---------------------------------------------------------------------------
def s01_cash_structuring(ctx: ScenarioContext) -> ScenarioResult:
    """Khách hàng lao động tự do nộp tiền mặt sát dưới 400 triệu vào nhiều ngày khác nhau
    (không thuộc nhóm thường xuyên nộp tiền mặt, để tổng trong ngày không bị giao dịch khác làm lệch)."""
    trader = ctx.pick(['freelance'])
    res = ScenarioResult('S01-TM01-CASH', 'Nộp tiền mặt sát ngưỡng báo cáo giao dịch giá trị lớn nhiều ngày',
                         {'TM-01'}, subject=trader)
    for days, amount, label in ((4, 372_000_000, None), (2, 388_500_000, None), (0, 395_000_000, 'S01-TM01-CASH')):
        moment = ctx.at(-days * D - ctx.rng.randint(5, 60) * M, keep=True) if days else ctx.at(0 * M)
        res.transactions.append(ctx.factory.make(moment, 'CASH_DEPOSIT', 'COUNTER', amount, None,
                                                 trader.bank.account_number, 'Nop tien mat tai quay', label=label))
    return res


def s02_eft_structuring(ctx: ScenarioContext) -> ScenarioResult:
    """Chia một khoản lớn thành nhiều lệnh chuyển sát dưới 500 triệu (né báo cáo chuyển tiền điện tử)."""
    payer = ctx.pick(['engineer', 'doctor', 'office', 'trader'])
    payee = ctx.pick(['office', 'freelance', 'trader'])
    res = ScenarioResult('S02-TM01-EFT', 'Chia nhỏ lệnh chuyển sát ngưỡng báo cáo chuyển tiền điện tử',
                         {'TM-01'}, subject=payer, outcome='INVESTIGATING')
    for i, (offset, amount) in enumerate(((-150 * M, 480_000_000), (-70 * M, 492_000_000), (0 * M, 475_000_000))):
        res.transactions.append(ctx.transfer(ctx.at(offset), payer, payee, amount,
                                             f'{_name(payer)} chuyen tien dat coc dot {i + 1}',
                                             channel='INTERNET_BANKING',
                                             label='S02-TM01-EFT' if i == 2 else None))
    return res


def s03_pass_through(ctx: ScenarioContext) -> ScenarioResult:
    """Tài khoản trung chuyển nhận tiền lừa đảo rồi chuyển đi gần hết trong 30 phút."""
    victim = ctx.pick(['retiree', 'office', 'teacher'])
    mule = ctx.new_party('mule', days_old=48, reason='Tài khoản nhận tiền của nạn nhân rồi chuyển đi ngay')
    collector = ctx.new_party('mule', days_old=70, reason='Tài khoản nhận cuối trong chuỗi chuyển tiếp')
    res = ScenarioResult('S03-TM02-PASS', 'Nhận tiền rồi chuyển đi gần hết ngay (pass-through)',
                         {'TM-02'}, new_parties=[mule, collector], subject=mule, outcome='IN_REVIEW')
    res.transactions.append(ctx.transfer(ctx.at(-28 * M), victim, mule, 48_500_000,
                                         f'{_name(victim)} chuyen tien nop phat nguoi theo huong dan'))
    res.transactions.append(ctx.transfer(ctx.at(0 * M), mule, collector, 47_200_000, 'chuyen khoan',
                                         label='S03-TM02-PASS'))
    return res


def s04_funnel(ctx: ScenarioContext) -> ScenarioResult:
    """Tài khoản gom tiền "đầu tư" từ nhiều nạn nhân rồi chuyển đi phần lớn."""
    mule = ctx.new_party('mule', days_old=62, reason='Tài khoản gom tiền từ nhiều người gửi')
    exit_account = ctx.new_party('mule', days_old=90, reason='Tài khoản nhận tiền tẩu tán')
    res = ScenarioResult('S04-TM03-FUNNEL', 'Gom tiền từ nhiều nguồn rồi chuyển đi (funnel account)',
                         {'TM-03'}, new_parties=[mule, exit_account], subject=mule, outcome='CONFIRMED_FRAUD')
    total = 0
    notes = ['chuyen tien dat coc mua hang', 'nop tien dau tu theo huong dan', 'chuyen tien nhan qua',
             'dong phi kich hoat tai khoan dau tu', 'nap tien lam nhiem vu', 'chuyen tien dau tu san',
             'dat coc don hang']
    for i in range(7):
        victim = ctx.pick(['office', 'teacher', 'retiree', 'factory', 'freelance'])
        amount = round_to(ctx.rng.uniform(6_000_000, 18_000_000), 500_000)
        total += amount
        res.transactions.append(ctx.transfer(ctx.at(-(18 - i * 2.4) * H), victim, mule, amount,
                                             f'{_name(victim)} {notes[i]}'))
    res.transactions.append(ctx.transfer(ctx.at(0 * M), mule, exit_account, total * 0.88, 'chuyen tien',
                                         label='S04-TM03-FUNNEL'))
    return res


def s05_circular(ctx: ScenarioContext) -> ScenarioResult:
    """Ba doanh nghiệp chuyển tiền vòng tròn khép kín trong một ngày (tạo doanh thu giả / làm rối nguồn tiền)."""
    a, b, c = ctx.pick_business('employer'), ctx.pick_business('employer'), ctx.pick_business('employer')
    res = ScenarioResult('S05-TM04-CIRCULAR', 'Chu trình chuyển tiền khép kín giữa ba doanh nghiệp',
                         {'TM-04'}, subject=c, outcome='CONFIRMED_AML')
    contract = f'{ctx.rng.randint(10, 99)}/2026/HDMB'
    steps = ((a, b, 250_000_000, -20 * H), (b, c, 246_000_000, -9 * H), (c, a, 242_000_000, 0 * H))
    for i, (src, dst, amount, offset) in enumerate(steps):
        res.transactions.append(ctx.transfer(ctx.at(offset), src, dst, amount,
                                             f'Thanh toan hop dong mua ban so {contract}',
                                             channel='INTERNET_BANKING',
                                             label='S05-TM04-CIRCULAR' if i == 2 else None))
    return res


def s06_deviation(ctx: ScenarioContext) -> ScenarioResult:
    """Người cao tuổi bị giả danh cơ quan chức năng: chuyển khoản rất lớn so với thói quen, thiết bị và IP mới."""
    victim = ctx.pick(['retiree'], predicate=lambda p: getattr(p, 'outbound_count', 99) >= 12)
    scammer = ctx.new_party('mule', days_old=35, reason='Tài khoản nhận tiền giả danh cơ quan điều tra')
    device = ctx.new_device('MOBILE', ctx.at(-3 * M))
    res = ScenarioResult('S06-TM05-DEVIATION', 'Giao dịch lệch mạnh so với lịch sử kèm thiết bị/IP mới',
                         {'TM-05'}, new_parties=[scammer], subject=victim)
    res.transactions.append(ctx.transfer(ctx.at(0 * M), victim, scammer, 180_000_000,
                                         f'{_name(victim)} chuyen tien theo yeu cau co quan dieu tra',
                                         device=device, ip=ctx.fresh_vn_ip(), label='S06-TM05-DEVIATION'))
    return res


def s07_watchlisted_destination(ctx: ScenarioContext) -> ScenarioResult:
    """Chuyển tiền tới tài khoản nằm trong danh sách cảnh báo lừa đảo của cơ quan công an."""
    victim = ctx.pick(['office', 'teacher', 'factory'])
    scammer = ctx.new_party('mule', days_old=120, reason='Tài khoản trong danh sách cảnh báo', watchlisted=True)
    res = ScenarioResult('S07-TM06-WATCHLIST', 'Chuyển tiền tới tài khoản trong danh sách cảnh báo',
                         {'TM-06'}, new_parties=[scammer], subject=victim)
    res.watchlist.append(WatchlistSpec(
        'ACCOUNT', scammer.bank.account_number, 'LAW_ENFORCEMENT',
        'Tài khoản nhận tiền trong vụ lừa đảo mua bán hàng online theo thông báo của cơ quan công an',
        ctx.at(-10 * D, keep=True)))
    res.transactions.append(ctx.transfer(ctx.at(0 * M), victim, scammer, 25_000_000,
                                         f'{_name(victim)} chuyen tien coc mua hang online',
                                         device=victim.mobile(), ip=ctx.fresh_vn_ip(), label='S07-TM06-WATCHLIST'))
    return res


def s08_new_account_volume(ctx: ScenarioContext) -> ScenarioResult:
    """Tài khoản mới mở 6 ngày nhận dồn dập nhiều khoản rồi chuyển đi (tài khoản thuê/mua bán)."""
    mule = ctx.new_party('mule_new', days_old=6, reason='Tài khoản mới mở nhận nhiều khoản tiền')
    out_account = ctx.new_party('mule', days_old=80, reason='Tài khoản nhận tiền tẩu tán')
    res = ScenarioResult('S08-TM07-NEW-ACCOUNT', 'Tài khoản mới mở có khối lượng giao dịch lớn',
                         {'TM-07'}, new_parties=[mule, out_account], subject=mule, outcome='PENDING_APPROVAL')
    total = 0
    for i in range(13):
        sender = ctx.pick(['office', 'factory', 'freelance', 'teacher', 'driver'])
        amount = round_to(ctx.rng.uniform(8_000_000, 15_000_000), 500_000)
        total += amount
        res.transactions.append(ctx.transfer(ctx.at(-(40 - i * 3) * H), sender, mule, amount,
                                             f'{_name(sender)} chuyen tien mua hang'))
    # 13 lần nhận (≥ 104 triệu) + lệnh chuyển đi đầu tiên: 14 giao dịch trong 72 giờ ở tài khoản 6 ngày tuổi.
    for i in range(2):
        res.transactions.append(ctx.transfer(ctx.at((1 + i) * H), mule, out_account, total * 0.45, 'chuyen tien',
                                             label='S08-TM07-NEW-ACCOUNT' if i == 0 else None))
    return res


def s09_velocity(ctx: ScenarioContext) -> ScenarioResult:
    """Ví điện tử bị lợi dụng: 9 thanh toán liên tiếp trong 6 phút."""
    person = ctx.pick(['student', 'driver', 'office'], predicate=lambda p: p.wallet is not None)
    merchants = [ctx.pick_business('merchant') for _ in range(4)]
    res = ScenarioResult('S09-FRD01-VELOCITY', 'Nhiều giao dịch liên tiếp trong thời gian ngắn',
                         {'FRD-01'}, subject=person)
    device, ip = person.mobile(), person.mobile_ip
    for i in range(9):
        merchant = merchants[i % len(merchants)]
        moment = ctx.at((-6 + i * 0.7) * M)
        res.transactions.append(ctx.factory.make(
            moment, 'QR_PAYMENT', 'EWALLET_APP', round_to(ctx.rng.uniform(1_500_000, 4_500_000), 1_000),
            person.wallet.account_number, merchant.bank.account_number,
            f'TT QR {ascii_fold(merchant.full_name.replace("Hộ kinh doanh ", ""))}',
            device=device, ip=ip, label='S09-FRD01-VELOCITY' if i == 5 else None))
    return res


def s10_new_device_otp(ctx: ScenarioContext) -> ScenarioResult:
    """Thiết bị lạ, IP lạ và OTP nhập sai nhiều lần ngay trước giao dịch."""
    person = ctx.pick(['office', 'teacher', 'doctor'])
    receiver = ctx.new_party('mule', days_old=55, reason='Tài khoản nhận tiền sau khi chiếm quyền')
    res = ScenarioResult('S10-FRD02-NEW-DEVICE', 'Thiết bị mới kèm OTP sai và IP mới',
                         {'FRD-02'}, new_parties=[receiver], subject=person)
    for minutes in (8, 6):
        res.auth_events.append(AuthSpec(ctx.event_id(), person.bank.account_number, ctx.at(-minutes * M), 'OTP_FAILED'))
    device = ctx.new_device('MOBILE', ctx.at(-4 * M))
    res.transactions.append(ctx.transfer(ctx.at(0 * M), person, receiver, 30_000_000, 'chuyen tien',
                                         device=device, ip=ctx.fresh_vn_ip(), label='S10-FRD02-NEW-DEVICE'))
    return res


def s11_foreign_ip(ctx: ScenarioContext) -> ScenarioResult:
    """Truy cập từ IP mới đặt tại quốc gia thuộc danh sách FATF (Myanmar)."""
    person = ctx.pick(['office', 'freelance', 'engineer'])
    receiver = ctx.pick(['office', 'freelance'])
    res = ScenarioResult('S11-FRD03-FOREIGN-IP', 'IP mới tại quốc gia trong danh sách theo dõi',
                         {'FRD-03'}, subject=person)
    res.transactions.append(ctx.transfer(ctx.at(0 * M), person, receiver, 12_000_000, f'{_name(person)} chuyen tien',
                                         device=person.mobile(), ip=ctx.foreign_ip(), ip_country='MM',
                                         label='S11-FRD03-FOREIGN-IP'))
    return res


def s12_account_takeover(ctx: ScenarioContext) -> ScenarioResult:
    """Chiếm đoạt tài khoản: đăng nhập thiết bị lạ, OTP sai, IP mới, số tiền gấp nhiều lần thói quen."""
    person = ctx.pick(['engineer', 'office', 'doctor'], predicate=lambda p: getattr(p, 'outbound_count', 99) >= 12)
    receiver = ctx.new_party('mule', days_old=40, reason='Tài khoản nhận tiền sau khi chiếm quyền')
    res = ScenarioResult('S12-FRD04-ATO', 'Nhiều dấu hiệu chiếm đoạt tài khoản cùng lúc',
                         {'FRD-04'}, new_parties=[receiver], subject=person)
    res.auth_events.append(AuthSpec(ctx.event_id(), person.bank.account_number, ctx.at(-15 * M), 'LOGIN_UNTRUSTED'))
    for minutes in (9, 7):
        res.auth_events.append(AuthSpec(ctx.event_id(), person.bank.account_number, ctx.at(-minutes * M), 'OTP_FAILED'))
    device = ctx.new_device('MOBILE', ctx.at(-6 * M))
    amount = max(95_000_000, person.income * 4)
    res.transactions.append(ctx.transfer(ctx.at(0 * M), person, receiver, amount, 'chuyen tien',
                                         device=device, ip=ctx.fresh_vn_ip(), label='S12-FRD04-ATO'))
    return res


def s13_device_farm(ctx: ScenarioContext) -> ScenarioResult:
    """Một điện thoại điều khiển tài khoản của ba người khác nhau (tài khoản thuê)."""
    mules = [ctx.new_party('mule', days_old=d, reason='Tài khoản do nhóm khác điều khiển') for d in (45, 58, 71)]
    collector = ctx.new_party('mule', days_old=100, reason='Tài khoản tập trung tiền')
    device = ctx.new_device('MOBILE', ctx.at(-27 * H))
    res = ScenarioResult('S13-FRD05-DEVICE-FARM', 'Một thiết bị giao dịch cho nhiều khách hàng',
                         {'FRD-05'}, new_parties=mules + [collector], subject=mules[2])
    for i, (mule, offset) in enumerate(zip(mules, (-26 * H, -3 * H, 0 * H))):
        res.transactions.append(ctx.transfer(ctx.at(offset), mule, collector,
                                             round_to(ctx.rng.uniform(8_000_000, 15_000_000), 100_000),
                                             'chuyen tien', device=device, ip=ctx.fresh_vn_ip(),
                                             label='S13-FRD05-DEVICE-FARM' if i == 2 else None))
    return res


# -- hard negatives: hợp lệ nhưng dễ bị hiểu nhầm là đáng ngờ ------------------
def n01_large_legit(ctx: ScenarioContext) -> ScenarioResult:
    buyer, seller = ctx.pick(['engineer', 'doctor']), ctx.pick(['office', 'teacher'])
    res = ScenarioResult('N01-LARGE-LEGIT', 'Chuyển khoản lớn hợp lệ tại quầy (mua căn hộ)', set(), subject=buyer)
    res.transactions.append(ctx.factory.make(ctx.at(0 * M), 'TRANSFER', 'COUNTER', 850_000_000,
                                             buyer.bank.account_number, seller.bank.account_number,
                                             f'{_name(buyer)} thanh toan dot 2 hop dong mua ban can ho',
                                             label='N01-LARGE-LEGIT'))
    return res


def n02_large_cash(ctx: ScenarioContext) -> ScenarioResult:
    merchant = ctx.pick_business('merchant')
    res = ScenarioResult('N02-LVTR-CASH', 'Nộp tiền mặt doanh thu vượt 400 triệu trong ngày (thuộc diện báo cáo, không đáng ngờ)',
                         set(), subject=merchant)
    res.transactions.append(ctx.factory.make(ctx.at(-6 * H), 'CASH_DEPOSIT', 'COUNTER', 260_000_000, None,
                                             merchant.bank.account_number, 'Nop tien mat doanh thu'))
    res.transactions.append(ctx.factory.make(ctx.at(0 * M), 'CASH_DEPOSIT', 'COUNTER', 215_000_000, None,
                                             merchant.bank.account_number, 'Nop tien mat doanh thu',
                                             label='N02-LVTR-CASH'))
    return res


def _family_device(ctx: ScenarioContext, code: str, outcome: str | None) -> ScenarioResult:
    husband = ctx.pick(['office', 'teacher', 'engineer'])
    wife = ctx.pick(['office', 'teacher', 'doctor'])
    tablet = ctx.new_device('MOBILE', ctx.at(-50 * H))
    biller = ctx.pick_business('biller')
    res = ScenarioResult(code, 'Vợ chồng dùng chung một máy tính bảng', {'FRD-05'}, subject=wife, outcome=outcome)
    # Mỗi người đăng nhập tài khoản của mình trên máy tính bảng, qua mạng nhà quen thuộc.
    res.transactions.append(ctx.factory.make(ctx.at(-48 * H), 'BILL_PAYMENT', 'MOBILE_BANKING',
                                             round_to(ctx.rng.uniform(300_000, 1_200_000), 1_000),
                                             husband.bank.account_number, biller.bank.account_number,
                                             'TT hoa don gia dinh', device=tablet, ip=husband.home_ip, ip_country='VN'))
    res.transactions.append(ctx.factory.make(ctx.at(0 * M), 'BILL_PAYMENT', 'MOBILE_BANKING',
                                             round_to(ctx.rng.uniform(150_000, 600_000), 1_000),
                                             wife.bank.account_number, biller.bank.account_number,
                                             'TT hoa don gia dinh', device=tablet, ip=wife.home_ip, ip_country='VN',
                                             label=code))
    return res


def n03_family_device(ctx: ScenarioContext) -> ScenarioResult:
    """Hai vợ chồng dùng chung máy tính bảng — FRD-05 khớp nhưng là cảnh báo sai."""
    return _family_device(ctx, 'N03-FAMILY-DEVICE', 'DISMISSED')


# -- cảnh báo sai điển hình rải khắp lịch sử (hành vi hợp lệ nhưng khớp rule) --------
def fp_new_phone(ctx: ScenarioContext) -> ScenarioResult:
    """Khách hàng đổi điện thoại, gõ sai OTP vài lần rồi chuyển tiền bình thường."""
    person = ctx.pick(['office', 'teacher', 'factory', 'doctor', 'engineer'])
    receiver = ctx.pick(['office', 'factory', 'teacher', 'retiree'])
    res = ScenarioResult('FP-NEW-PHONE', 'Đổi điện thoại mới, nhập sai OTP rồi chuyển tiền', {'FRD-02'}, subject=person)
    for minutes in (7, 5):
        res.auth_events.append(AuthSpec(ctx.event_id(), person.bank.account_number, ctx.at(-minutes * M), 'OTP_FAILED'))
    device = ctx.new_device('MOBILE', ctx.at(-6 * M))
    res.transactions.append(ctx.transfer(ctx.at(0 * M), person, receiver,
                                         round_to(ctx.rng.uniform(2_000_000, 9_000_000), 100_000),
                                         f'{_name(person)} chuyen tien', device=device, ip=ctx.fresh_vn_ip(),
                                         label='FP-NEW-PHONE'))
    return res


def fp_bonus_forward(ctx: ScenarioContext) -> ScenarioResult:
    """Nhận tiền thưởng dự án rồi chuyển gần hết cho bố mẹ ngay trong buổi."""
    # Cửa sổ TM-02 chỉ được chứa khoản thưởng và lệnh chuyển tiếp: một khoản tiền vào khác
    # (lương, bạn bè trả tiền...) kéo tỉ lệ chuyển tiếp xuống dưới ngưỡng.
    window = timedelta(hours=DEFAULT_PARAMETERS['TM-02']['W_hours'])
    person = ctx.pick(['office', 'engineer', 'doctor', 'teacher'],
                      predicate=lambda p: p.employer is not None and bool(p.contacts)
                      and ctx.is_quiet(p, ctx.at(-window), ctx.at(1 * M)))
    family = person.contacts[0]
    bonus = round_to(ctx.rng.uniform(25_000_000, 60_000_000), 1_000_000)
    res = ScenarioResult('FP-BONUS-FORWARD', 'Nhận tiền thưởng rồi chuyển gần hết cho người thân', {'TM-02'},
                         subject=person)
    employer = ascii_fold(person.employer.full_name.replace('Công ty ', '')).upper()
    res.transactions.append(ctx.transfer(ctx.at(-95 * M), person.employer, person, bonus,
                                         f'{employer} THUONG HOAN THANH DU AN', channel='INTERNET_BANKING'))
    res.transactions.append(ctx.transfer(ctx.at(0 * M), person, family, bonus * 0.95,
                                         f'{_name(person)} gui bo me sua nha', label='FP-BONUS-FORWARD'))
    return res


def fp_bill_burst(ctx: ScenarioContext) -> ScenarioResult:
    """Cuối tháng thanh toán liền tay nhiều hoá đơn và vài khoản mua sắm."""
    person = ctx.pick(['office', 'teacher', 'engineer', 'doctor'])
    res = ScenarioResult('FP-BILL-BURST', 'Thanh toán nhiều hoá đơn liên tiếp cuối tháng', {'FRD-01'}, subject=person)
    for i in range(6):
        bill = i < 3
        target = ctx.pick_business('biller' if bill else 'merchant')
        res.transactions.append(ctx.factory.make(
            ctx.at((-8 + i * 1.5) * M), 'BILL_PAYMENT' if bill else 'QR_PAYMENT', 'MOBILE_BANKING',
            round_to(ctx.rng.uniform(150_000, 900_000), 1_000), person.bank.account_number,
            target.bank.account_number, 'TT hoa don thang' if bill else f'TT QR {ascii_fold(target.full_name[14:])}',
            device=person.mobile(), ip=person.mobile_ip, ip_country='VN',
            label='FP-BILL-BURST' if i == 5 else None))
    return res


def fp_family_device(ctx: ScenarioContext) -> ScenarioResult:
    return _family_device(ctx, 'FP-FAMILY-DEVICE', None)


BACKGROUND_FALSE_POSITIVES = [fp_new_phone, fp_bonus_forward, fp_bill_burst, fp_family_device]


# (hàm dựng, số ngày trước "hiện tại" của mốc lịch sử, giờ Việt Nam của mốc hoặc None)
SCENARIOS = [
    (s05_circular, 7.0, 10), (s04_funnel, 5.0, 15), (n03_family_device, 4.0, 21),
    (s08_new_account_volume, 3.0, 20), (s02_eft_structuring, 2.2, 14), (s03_pass_through, 1.5, 11),
    (n01_large_legit, 1.0, 10), (n02_large_cash, 0.9, 17), (s11_foreign_ip, 0.8, None),
    (s01_cash_structuring, 0.6, None), (s10_new_device_otp, 0.5, None), (s13_device_farm, 0.4, None),
    (s06_deviation, 0.3, 1), (s07_watchlisted_destination, 0.2, None), (s09_velocity, 0.15, None),
    (s12_account_takeover, 0.1, None),
]
BY_CODE = {fn.__name__: fn for fn, _days, _hour in SCENARIOS}


def history_anchor(now: datetime, days_ago: float, vn_hour: int | None) -> datetime:
    anchor = now - timedelta(days=days_ago)
    if vn_hour is not None:
        local = anchor.astimezone(VN).replace(hour=vn_hour, minute=40, second=12, microsecond=0)
        anchor = local.astimezone(timezone.utc)
        while anchor > now - timedelta(hours=3):
            anchor -= timedelta(days=1)
    return anchor
