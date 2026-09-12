"""Evaluate each rule with its own parameter-specific context and version."""
import logging
from app.rules.base import RuleResult
from app.rules.registry import RULE_CLASS_MAP
logger = logging.getLogger('tmfd.rule_engine')

def evaluate_all_rules(db, context):
    results = []
    for code, cfg in context.rule_snapshots.items():
        if not cfg['is_active'] or code not in RULE_CLASS_MAP:
            continue
        try:
            rule = RULE_CLASS_MAP[code](code=code, weight=cfg['weight'], parameters=cfg['parameters'])
            result = rule.evaluate(context.rule_contexts[code])
            result.rule_version = cfg['version']
            result.matched_signals = {**result.matched_signals, 'parameters': cfg['parameters']}
            if code in {'FRD-02', 'FRD-04'}:
                result.matched_signals['auth_configuration'] = context.rule_snapshots.get('AUTH-SIG-01')
                result.matched_signals['auth_event_ids'] = context.rule_contexts[code].auth_event_ids
        except Exception:
            logger.exception('Rule %s failed for %s', code, context.transaction_id)
            result = RuleResult(rule_code=code, matched=False, rule_version=cfg['version'],
                insufficient_data=True, reason='Rule lỗi khi thực thi - xem log hệ thống')
        results.append(result)
    return results
