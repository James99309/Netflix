"""2+3 重构 C (2026-05-11): 健康度算分按业务类别桶重构.

设计:
- 维度从 4 个 (online/alarm/param/link) 改成 5 个 (online + 4 业务类别桶)
- online 仍是乘性折扣门槛 (离线 → total=0)
- 4 类桶: fault / performance / connectivity / environment
  各桶分数 = max(0, 1 - DECAY × Σ严重度权重(桶内活跃告警))
- 参数告警跟事件告警同源 (都从 alarms 表读, 按 category 落桶)
- 算项目分前调 B3 服务函数, 闭环参数告警 (mock telemetry → alarms 表)

接口 (兼容):
- compute_device_score(device, rule_set=None) → {score, breakdown(5 维), top_issues}
- compute_system_score(system_id, rule_set=None) → 不变
- compute_project_score(project_id, rule_set=None) → 不变 (头加 B3 触发)
- grade(score) → 不变

向后兼容:
- breakdown 输出新 5 个 key (online + 4 类), HealthRules 前端 D 切片同步改
- rule.weights 旧 key (alarm/param/link) 算法忽略, D 切片清理 UI
- _alarm_score / _param_score / _link_score 删除
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional, Tuple

from app import db
from app.models.device import Device, ProductType
from app.models.alarm import Alarm, AlarmCode
from app.models.health import HealthRuleSet

logger = logging.getLogger(__name__)


# ── 默认值 ──
# online 是基础门槛 (乘性, 不在加权和里); 4 类权重和应 = 1
_DEFAULT_WEIGHTS = {
    'online': 0,  # 乘性折扣, 不计入加权
    'fault': 0.40,
    'performance': 0.25,
    'connectivity': 0.20,
    'environment': 0.15,
}

# 严重度权重 (兼容多种 level 写法: critical/high/medium/low + 旧 major/minor/warning)
_DEFAULT_SEVERITY = {
    'critical': 1.0,
    'high': 0.7, 'major': 0.7,
    'medium': 0.4, 'minor': 0.4,
    'low': 0.2, 'warning': 0.2,
}

CATEGORIES = ('fault', 'performance', 'connectivity', 'environment')
CAT_DECAY = 0.15  # 类别桶分扣分 step (1 条 critical 扣 15 分 = 0.15)

# 远端/近端/信道 加权 (plan 5.2, 系统级聚合用)
_PRODUCT_WEIGHT = {
    '远端机': 0.5, '远端': 0.5, 'remote': 0.5,
    '近端机': 0.3, '近端': 0.3, 'near': 0.3,
    '信道机': 0.2, '信道': 0.2, 'channel': 0.2,
}

_GRADE_TABLE = [
    (90, '优秀', '#22C55E'),
    (75, '良好', '#06B6D4'),
    (60, '关注', '#EAB308'),
    (0,  '异常', '#EF4444'),
]


def grade(score: float) -> Tuple[str, str]:
    for threshold, name, color in _GRADE_TABLE:
        if score >= threshold:
            return (name, color)
    return ('异常', '#EF4444')


def _get_rule_set(rule_set: Optional[HealthRuleSet]) -> Tuple[dict, dict, list, list]:
    """从 rule_set 解出 weights / severity_weights / included_device_ids / included_alarm_codes.

    weights 合并默认: 用户 rule 里没填的 key 用 _DEFAULT_WEIGHTS 兜底.

    G-029 (2026-05-20): 返回值增加 included_alarm_codes (元素格式 "v{driver_version_id}:{code}").
    空数组 = 不过滤 (默认全部告警都算).
    """
    if rule_set is None:
        return (dict(_DEFAULT_WEIGHTS), dict(_DEFAULT_SEVERITY), [], [])
    weights = dict(_DEFAULT_WEIGHTS)
    if rule_set.weights:
        for k, v in rule_set.weights.items():
            weights[k] = v
    severity = dict(_DEFAULT_SEVERITY)
    if rule_set.alarm_severity_weights:
        severity.update(rule_set.alarm_severity_weights)
    return (
        weights, severity,
        rule_set.included_device_ids or [],
        rule_set.included_alarm_codes or [],
    )


def _resolve_rule_for_device(device: Device) -> Optional[HealthRuleSet]:
    """规则分层覆盖: system > product_type > global."""
    if device.system_id:
        r = (
            db.session.query(HealthRuleSet)
            .filter(
                HealthRuleSet.scope_type == 'system',
                HealthRuleSet.scope_id == device.system_id,
                HealthRuleSet.is_active.is_(True),
            )
            .order_by(HealthRuleSet.id.desc())
            .first()
        )
        if r is not None:
            return r
    if device.device_type_id:
        r = (
            db.session.query(HealthRuleSet)
            .filter(
                HealthRuleSet.scope_type == 'product_type',
                HealthRuleSet.scope_id == device.device_type_id,
                HealthRuleSet.is_active.is_(True),
            )
            .order_by(HealthRuleSet.id.desc())
            .first()
        )
        if r is not None:
            return r
    return (
        db.session.query(HealthRuleSet)
        .filter(HealthRuleSet.scope_type == 'global', HealthRuleSet.is_active.is_(True))
        .order_by(HealthRuleSet.id.asc())
        .first()
    )


def _resolve_rule_for_system(system_id: int) -> Optional[HealthRuleSet]:
    r = (
        db.session.query(HealthRuleSet)
        .filter(
            HealthRuleSet.scope_type == 'system',
            HealthRuleSet.scope_id == system_id,
            HealthRuleSet.is_active.is_(True),
        )
        .order_by(HealthRuleSet.id.desc())
        .first()
    )
    if r is not None:
        return r
    return (
        db.session.query(HealthRuleSet)
        .filter(HealthRuleSet.scope_type == 'global', HealthRuleSet.is_active.is_(True))
        .order_by(HealthRuleSet.id.asc())
        .first()
    )


def _online_score(device: Device) -> float:
    return 1.0 if device.is_online else 0.0


def _category_scores(
    device_id: int,
    severity_weights: dict,
    included_codes_set: Optional[set] = None,
) -> Tuple[Dict[str, float], Dict[str, List[dict]]]:
    """计算 4 类业务桶的分数 + 各桶的告警明细.

    每个桶: max(0, 1 - DECAY × Σ severity_weights[level]).
    优先取 alarm.category 落库值, 兜底 code.category (B0/B1 字典里的).

    G-029: included_codes_set 非空时只算白名单内的告警 (key=v{driver_version_id}:{alarm_type}).
    """
    open_alarms = (
        db.session.query(Alarm, AlarmCode)
        .outerjoin(AlarmCode, Alarm.alarm_type == AlarmCode.code)
        .filter(Alarm.device_id == device_id,
                Alarm.status.in_(['triggered', 'acknowledged', 'processing']),
                Alarm.affects_health.is_(True))  # G-031 B.3: 告警降噪 + v0.6 5 态
        .all()
    )

    buckets: Dict[str, List[Tuple[Alarm, Optional[AlarmCode]]]] = {c: [] for c in CATEGORIES}
    for a, code in open_alarms:
        # G-029: 白名单过滤
        if included_codes_set:
            key = f"v{a.driver_version_id or 0}:{a.alarm_type}"
            if key not in included_codes_set:
                continue
        cat = a.category or (code.category if code else None) or 'fault'
        if cat in buckets:
            buckets[cat].append((a, code))
        else:
            buckets['fault'].append((a, code))  # 未知类别归 fault

    scores: Dict[str, float] = {}
    issues: Dict[str, List[dict]] = {}
    for cat in CATEGORIES:
        items = buckets[cat]
        if not items:
            scores[cat] = 1.0
            issues[cat] = []
            continue
        sev_sum = 0.0
        det: List[dict] = []
        for a, code in items:
            level = (code.level if code else None) or 'medium'
            w = severity_weights.get(level, 0.5)
            sev_sum += w
            det.append({
                'alarm_id': a.id,
                'code': a.alarm_type,
                'level': level,
                'weight': w,
            })
        scores[cat] = max(0.0, 1.0 - CAT_DECAY * sev_sum)
        issues[cat] = det
    return scores, issues


def _product_weight(pt: Optional[ProductType]) -> float:
    if pt is None:
        return 0.0
    name = (pt.product_type or '').strip()
    for key, w in _PRODUCT_WEIGHT.items():
        if key in name:
            return w
    return 0.0


def compute_device_score(
    device: Device,
    rule_set: Optional[HealthRuleSet] = None,
) -> Dict:
    """设备分 (新算法, C 切片):

    total = 100 × online × Σ(cat_score × cat_weight / Σ cat_weight)
    → online=0 (offline) 时直接 0
    → online=1 时按 4 类业务桶加权和打分
    """
    if device.is_cross_system:
        return {
            'device_id': device.id,
            'score': None,
            'is_cross_band_combiner': True,
            'breakdown': {},
            'top_issues': [],
            'note': '跨频合路器不参与健康度评分 (决策 13)',
        }

    if rule_set is None:
        rule_set = _resolve_rule_for_device(device)
    weights, severity, _, included_codes = _get_rule_set(rule_set)
    included_codes_set = set(included_codes) if included_codes else None

    online = _online_score(device)
    if online <= 0:
        return {
            'device_id': device.id,
            'score': 0,
            'grade': '异常',
            'grade_color': '#EF4444',
            'is_cross_band_combiner': False,
            'rule_set_id': rule_set.id if rule_set else None,
            'rule_set_scope': rule_set.scope_type if rule_set else None,
            'breakdown': {
                'online': 0,
                'fault': None,
                'performance': None,
                'connectivity': None,
                'environment': None,
            },
            'top_issues': [{'dim': 'online', 'lost_points': 100, 'detail': None}],
        }

    cat_scores, cat_issues = _category_scores(device.id, severity, included_codes_set)

    # 4 类加权和 (允许用户配的权重和不等于 1, 归一化)
    cat_weights = {c: weights.get(c, _DEFAULT_WEIGHTS[c]) for c in CATEGORIES}
    total_w = sum(cat_weights.values()) or 1.0
    weighted = sum(cat_scores[c] * cat_weights[c] for c in CATEGORIES) / total_w
    total = 100.0 * online * weighted

    contribs = []
    for c in CATEGORIES:
        w_norm = cat_weights[c] / total_w
        lost = (1.0 - cat_scores[c]) * w_norm * 100.0
        if lost > 0:
            contribs.append((c, lost, cat_issues[c]))
    contribs.sort(key=lambda x: -x[1])
    top = [{'dim': d, 'lost_points': round(c, 2), 'detail': det} for d, c, det in contribs[:3]]

    g_name, g_color = grade(total)
    return {
        'device_id': device.id,
        'score': round(total, 2),
        'grade': g_name,
        'grade_color': g_color,
        'is_cross_band_combiner': False,
        'rule_set_id': rule_set.id if rule_set else None,
        'rule_set_scope': rule_set.scope_type if rule_set else None,
        'breakdown': {
            'online': round(online * 100, 1),
            'fault': round(cat_scores['fault'] * 100, 1),
            'performance': round(cat_scores['performance'] * 100, 1),
            'connectivity': round(cat_scores['connectivity'] * 100, 1),
            'environment': round(cat_scores['environment'] * 100, 1),
        },
        'top_issues': top,
    }


def compute_system_score(
    system_id: int,
    rule_set: Optional[HealthRuleSet] = None,
) -> Dict:
    """系统分聚合 (远端 0.5 + 近端 0.3 + 信道 0.2 加权)."""
    if rule_set is None:
        rule_set = _resolve_rule_for_system(system_id)
    _, _, included_ids, _ = _get_rule_set(rule_set)
    included_set = set(included_ids) if included_ids else None

    devices: List[Device] = (
        db.session.query(Device)
        .filter(Device.system_id == system_id, Device.deleted_at.is_(None))
        .all()
    )

    weighted_sum = 0.0
    weight_total = 0.0
    skipped_cross_band = 0
    skipped_other = 0
    skipped_excluded = 0
    device_scores: List[dict] = []

    for d in devices:
        if included_set is not None and d.id not in included_set:
            skipped_excluded += 1
            continue
        if d.is_cross_system:
            skipped_cross_band += 1
            continue
        pt = db.session.query(ProductType).get(d.device_type_id) if d.device_type_id else None
        w = _product_weight(pt)
        if w == 0.0:
            skipped_other += 1
            continue
        ds = compute_device_score(d, rule_set)
        if ds.get('score') is None:
            continue
        weighted_sum += ds['score'] * w
        weight_total += w
        device_scores.append({'device_id': d.id, 'weight': w, 'score': ds['score']})

    system_score = round(weighted_sum / weight_total, 2) if weight_total > 0 else None
    g = grade(system_score) if system_score is not None else ('—', '#9CA3AF')
    return {
        'system_id': system_id,
        'score': system_score,
        'grade': g[0],
        'grade_color': g[1],
        'device_count': len(devices),
        'aggregated_count': len(device_scores),
        'skipped_cross_band_combiner': skipped_cross_band,
        'skipped_non_weighted': skipped_other,
        'skipped_excluded_by_rule': skipped_excluded,
        'rule_set_id': rule_set.id if rule_set else None,
        'rule_set_scope': rule_set.scope_type if rule_set else None,
        'devices': device_scores,
    }


def compute_project_score(
    project_id: int,
    rule_set: Optional[HealthRuleSet] = None,
) -> Dict:
    """项目分聚合.

    C 切片闭环: 算分前先触发参数告警 (B3 服务函数).
    mock 阶段 telemetry 实时值 → alarms 表落条目, 算法读 alarms 闭环.
    触发失败不影响算分 (容错).
    """
    # B3 闭环触发参数告警
    try:
        from app.services.parameter_alarm_service import trigger_parameter_alarms_for_project
        trigger_parameter_alarms_for_project(project_id)
    except Exception as e:
        logger.warning('B3 trigger_parameter_alarms failed: %s', e)

    from app.models.org import System
    systems: List[System] = (
        db.session.query(System)
        .filter(
            System.project_id == project_id,
            System.deleted_at.is_(None),  # bugfix: 过滤软删系统
        )
        .all()
    )
    if not systems:
        return {
            'project_id': project_id,
            'score': None,
            'grade': '—',
            'systems': [],
        }

    weighted = 0.0
    w_total = 0.0
    system_briefs: List[dict] = []
    for s in systems:
        sys_score = compute_system_score(s.id, rule_set=None)
        remote_count = (
            db.session.query(Device)
            .join(ProductType, ProductType.id == Device.device_type_id, isouter=True)
            .filter(
                Device.system_id == s.id,
                Device.deleted_at.is_(None),
                Device.is_cross_system.is_(False),
                ProductType.product_type.in_(['远端机', '远端']),
            )
            .count()
        )
        if sys_score.get('score') is None:
            system_briefs.append({**sys_score, 'system_weight': remote_count, 'system_name': s.name})
            continue
        if remote_count == 0:
            system_briefs.append({**sys_score, 'system_weight': 0, 'system_name': s.name})
            continue
        weighted += sys_score['score'] * remote_count
        w_total += remote_count
        system_briefs.append({**sys_score, 'system_weight': remote_count, 'system_name': s.name})

    project_score = round(weighted / w_total, 2) if w_total > 0 else None
    g = grade(project_score) if project_score is not None else ('—', '#9CA3AF')
    return {
        'project_id': project_id,
        'score': project_score,
        'grade': g[0],
        'grade_color': g[1],
        'systems': system_briefs,
    }
