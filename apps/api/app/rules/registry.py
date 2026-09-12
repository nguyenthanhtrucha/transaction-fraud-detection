"""
Registry ánh xạ rule_code -> lớp Python tương ứng. Cấu hình (weight, parameters,
is_active, version) được nạp từ bảng `rules` mỗi lần đánh giá (Context Builder).

Thêm rule mới: viết lớp kế thừa BaseRule ở tm_rules.py/frd_rules.py, thêm một dòng
vào RULE_CLASS_MAP, tham số mặc định vào parameters.py và một migration seed dòng
`rules` + `rule_versions`. KHÔNG sửa rule_engine.py.
"""
from app.rules.base import BaseRule
from app.rules.tm_rules import (
    TM01Structuring, TM02PassThrough, TM03FunnelAccount,
    TM04CircularFlow, TM05DeviationFromBaseline, TM06GeographicRisk, TM07NewAccountHighVolume,
)
from app.rules.frd_rules import (
    FRD01HighVelocity, FRD02NewDevice, FRD03NewIpOrGeo, FRD04AccountTakeover, FRD05SharedDevice,
)

RULE_CLASS_MAP: dict[str, type[BaseRule]] = {
    "TM-01": TM01Structuring,
    "TM-02": TM02PassThrough,
    "TM-03": TM03FunnelAccount,
    "TM-04": TM04CircularFlow,
    "TM-05": TM05DeviationFromBaseline,
    "TM-06": TM06GeographicRisk,
    "TM-07": TM07NewAccountHighVolume,
    "FRD-01": FRD01HighVelocity,
    "FRD-02": FRD02NewDevice,
    "FRD-03": FRD03NewIpOrGeo,
    "FRD-04": FRD04AccountTakeover,
    "FRD-05": FRD05SharedDevice,
    # AUTH-SIG-01 CỐ Ý không có mặt ở đây: nó là tín hiệu do Context Builder
    # tính (context.auth_signal_score), không phải rule độc lập trong registry.
}
