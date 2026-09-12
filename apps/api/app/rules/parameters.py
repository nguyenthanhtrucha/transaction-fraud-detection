"""Seed defaults; database snapshots must explicitly contain all parameters.

Only TM-01's T_cash_amount / T_eft_amount mirror legal reporting levels
(app.core.regulatory); every other value is a hệ thống giám sát giao dịch và phát hiện gian lận detection setting.
"""
import math
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core import regulatory

DEFAULT_PARAMETERS = {
    'TM-01': {'T_cash_amount': int(regulatory.LVTR_CASH_DAILY_VND),
              'T_eft_amount': int(regulatory.EFT_DOMESTIC_VND),
              'R_near_ratio': .9, 'W_days': 7, 'N_days': 3, 'W_hours': 24, 'N_count': 3},
    'TM-02': {'W_hours': 6, 'R_ratio': .90, 'R_max_ratio': 1.5, 'T_min_amount': 20000000},
    'TM-03': {'W_hours': 48, 'N_senders': 5, 'R_ratio': .80, 'R_max_ratio': 1.5, 'T_min_amount': 20000000},
    'TM-04': {'W_hours': 72, 'N_max_depth': 4, 'N_max_edges': 500, 'R_value_ratio': .7, 'T_min_amount': 20000000},
    'TM-05': {'B_std_dev': 3.0, 'K_min_signals': 2, 'W_baseline_days': 30,
              'N_min_history': 10, 'N_device_new_minutes': 60,
              'unusual_hours': [0, 1, 2, 3, 4, 5], 'timezone': 'Asia/Ho_Chi_Minh'},
    'TM-06': {'K_min_signals': 1, 'N_device_new_minutes': 60},
    'TM-07': {'N_account_age_days': 30, 'W_hours': 72, 'N_count': 10, 'T_volume_amount': 100000000},
    'FRD-01': {'W_minutes': 10, 'N_count': 6},
    'FRD-02': {'K_min_signals': 2, 'N_device_new_minutes': 60},
    'FRD-03': {'K_min_signals': 1, 'N_device_new_minutes': 60},
    'FRD-04': {'W_hours': 2, 'K_min_signals': 3, 'W_baseline_days': 30,
               'N_min_history': 10, 'N_device_new_minutes': 60, 'R_amount_multiplier': 3},
    'FRD-05': {'W_days': 30, 'N_customers': 2},
    'AUTH-SIG-01': {'W_hours': 2, 'N_otp_failures': 2, 'N_untrusted_logins': 1,
                    'S_otp': .5, 'S_untrusted': .5, 'S_threshold': .5},
}

RATIO_KEYS = {'R_ratio', 'R_near_ratio', 'R_value_ratio'}


def validate_parameters(code, parameters):
    expected = DEFAULT_PARAMETERS.get(code)
    if expected is None or not isinstance(parameters, dict):
        raise ValueError('Rule hoặc cấu hình không hợp lệ')
    if set(parameters) != set(expected):
        raise ValueError(f'Tham số thiếu: {sorted(set(expected)-set(parameters))}; '
                         f'không hỗ trợ: {sorted(set(parameters)-set(expected))}')
    for key, value in parameters.items():
        if key == 'timezone':
            try:
                ZoneInfo(value)
            except (ZoneInfoNotFoundError, TypeError, ValueError):
                raise ValueError('timezone phải là múi giờ IANA hợp lệ') from None
        elif key == 'unusual_hours':
            if not isinstance(value, list) or any(type(h) is not int or not 0 <= h <= 23 for h in value) or len(set(value)) != len(value):
                raise ValueError('unusual_hours phải là danh sách giờ 0..23 không trùng')
        else:
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError(f'{key} phải là số hữu hạn')
            if key.startswith(('N_', 'K_')) and type(value) is not int:
                raise ValueError(f'{key} phải là số nguyên')
            if key.startswith('S_') or key in RATIO_KEYS:
                if not 0 < value <= 1:
                    raise ValueError(f'{key} phải trong (0,1]')
            elif value <= 0:
                raise ValueError(f'{key} phải lớn hơn 0')
            if key == 'N_max_depth' and value > 12:
                raise ValueError('N_max_depth tối đa 12')
            if key == 'N_max_edges' and value > 10000:
                raise ValueError('N_max_edges tối đa 10000')
            if key.startswith('W_') and value > 10000:
                raise ValueError('Cửa sổ vượt giới hạn vận hành')
    maximum = {'TM-05': 3, 'TM-06': 2, 'FRD-02': 2, 'FRD-03': 3, 'FRD-04': 4}.get(code)
    if maximum and parameters['K_min_signals'] > maximum:
        raise ValueError(f'{code} chỉ có {maximum} tín hiệu độc lập')
    if 'R_max_ratio' in parameters and parameters['R_max_ratio'] < parameters['R_ratio']:
        raise ValueError('R_max_ratio phải lớn hơn hoặc bằng R_ratio')
    if code == 'TM-01' and parameters['N_days'] > parameters['W_days']:
        raise ValueError('N_days không được lớn hơn W_days')
    if code == 'FRD-05' and parameters['N_customers'] < 2:
        raise ValueError('N_customers tối thiểu 2 (một thiết bị dùng cho nhiều hơn một khách hàng)')
    return parameters.copy()
