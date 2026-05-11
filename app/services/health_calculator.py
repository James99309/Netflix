"""Sprint 1: 健康度算分引擎 — 设备/系统/项目三级.

算法依据 plan section 5.1-5.4:
- 设备分 = 100 × (在线 0.4 + 告警 0.3 + 参数 0.2 + 链路 0.1)
- 系统分 = (Σ远端机×0.5 + Σ近端机×0.3 + Σ信道机×0.2) / 加权设备数
- 项目分 = Σ(系统分 × 系统权重) / Σ系统权重, 权重 = 远端机数
- 跨频合路器 (is_cross_system=True) 不参与任何级别聚合 (决策 13)

接口:
- compute_device_score(device, rule_set) → {score, breakdown, top_issues}
- compute_system_score(system_id, rule_set) → {score, devices, ...}
- compute_project_score(project_id, rule_set) → {score, systems, ...}
- grade(score) → ('优秀'|'良好'|'关注'|'异常', color)

Known gap (sprint 1 内不接):
- ProductType 表当前无 driver_version_id, 无法从设备反查 DriverParam 表 → _param_score 暂返 1.0
- 等产品库改造 (建立 ProductType↔DriverVersion 绑定) 后, _param_score 启用真实算法
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional, Tuple

from app import db
from app.models.device import Device, ProductType
from app.models.alarm import Alarm, AlarmCode
from app.models.health import HealthRuleSet
from app.services.telemetry_store import get_telemetry_store  # 后期 _param_score 真实算法用

logger = logging.getLogger(__name__)


# ── 默认值 (rule_set 缺失时兜底) ──
_DEFAULT_WEIGHTS = {'online': 0.4, 'alarm': 0.3, 'param': 0.2, 'link': 0.1}
_DEFAULT_SEVERITY = {'critical': 1.0, 'major': 0.6, 'minor': 0.3, 'warning': 0.1}
_NMAX = 3.0  # plan 5.1: 告警分归一化基

# 远端/近端/信道 加权 (plan 5.2)
_PRODUCT_WEIGHT = {
    '远端机': 0.5, '远端': 0.5, 'remote': 0.5,
    '近端机': 0.3, '近端': 0.3, 'near': 0.3,
    '信道机': 0.2, '信道': 0.2, 'channel': 0.2,
}

# 评级 (plan 5.4)
_GRADE_TABLE = [
    (90, '优秀', '#22C55E'),
    (75, '良好', '#06B6D4'),
    (60, '关注', '#EAB308'),
    (0,  '异常', '#EF4444'),
]


def grade(score: float) -> Tuple[str, str]:
    """分数 → (评级名, 颜色). plan 5.4."""
    for threshold, name, color in _GRADE_TABLE:
        if score >= threshold:
            return (name, color)
    return ('异常', '#EF4444')


def _get_rule_set(rule_set: Optional[HealthRuleSet]) -> Tuple[dict, dict, dict]:
    """从 rule_set 解出 weights / param_thresholds / severity_weights, 缺则用 default."""
    if rule_set is None:
        return (_DEFAULT_WEIGHTS, {}, _DEFAULT_SEVERITY)
    return (
        rule_set.weights or _DEFAULT_WEIGHTS,
        rule_set.param_thresholds or {},
        rule_set.alarm_severity_weights or _DEFAULT_SEVERITY,
    )


def _online_score(device: Device) -> float:
    """plan 5.1 在线分: effective_status === 'online' ? 1.0 : 0.0.

    一期 effective_status = device.is_online (后期叠加 gateway.is_alive).
    """
    return 1.0 if device.is_online else 0.0


def _alarm_score(device_id: int, severity_weights: dict) -> Tuple[float, List[dict]]:
    """plan 5.1 告警分: 1 - min(1, Σ severity_weight / N_max).

    Returns (score, open_alarms_brief_list).
    """
    open_alarms = (
        db.session.query(Alarm, AlarmCode)
        .outerjoin(AlarmCode, Alarm.alarm_type == AlarmCode.code)
        .filter(Alarm.device_id == device_id, Alarm.status == 'pending')
        .all()
    )
    if not open_alarms:
        return (1.0, [])
    total_weight = 0.0
    briefs: List[dict] = []
    for a, code in open_alarms:
        # AlarmCode.level 可能为 critical/high/medium/low (DB seed) — 用户配规则时用 plan 默认 critical/major/minor/warning
        # weights.get(level, 0) 不在字典则不扣分, 兼容降级
        level = (code.level if code is not None else None) or 'warning'
        w = severity_weights.get(level, 0.0)
        total_weight += w
        briefs.append({'alarm_id': a.id, 'level': level, 'weight': w, 'code': a.alarm_type})
    raw = total_weight / _NMAX
    score = 1.0 - min(1.0, raw)
    return (score, briefs)


def _param_score(device: Device, rule_param_thresholds: dict) -> Tuple[float, List[dict]]:
    """plan 5.1 参数分: 通用参量 (is_common_metric=true) 中阈值内的比例.

    Sprint 1 限制: ProductType 表无 driver_version_id, 无法从设备反查 DriverParam.
    一期返 1.0 (不扣分), 等产品库改造建立 ProductType↔DriverVersion 绑定后启用.
    """
    return (1.0, [])


def _link_score(device: Device) -> float:
    """plan 5.1 链路分: 远端机看上游近端机, 其他 1.0 自洽.

    一期简化: 全 1.0 (后期补远端 → 近端 fanout 反查).
    """
    return 1.0


def _product_weight(pt: Optional[ProductType]) -> float:
    """产品类型加权 (plan 5.2). 跨频合路器 / 其他类型返 0 (跳过)."""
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
    """plan 5.1 设备分.

    跨频合路器返特殊 marker (caller 决定 UI 处理, 不入聚合).
    """
    weights, param_thresholds, severity = _get_rule_set(rule_set)
    if device.is_cross_system:
        return {
            'device_id': device.id,
            'score': None,
            'is_cross_band_combiner': True,
            'breakdown': {},
            'top_issues': [],
            'note': '跨频合路器不参与健康度评分 (决策 13)',
        }

    online = _online_score(device)
    alarm, alarm_issues = _alarm_score(device.id, severity)
    param, param_issues = _param_score(device, param_thresholds)
    link = _link_score(device)

    total = 100 * (
        online * weights.get('online', 0.4)
        + alarm * weights.get('alarm', 0.3)
        + param * weights.get('param', 0.2)
        + link * weights.get('link', 0.1)
    )

    # top issues — 按贡献扣分排序
    contribs = [
        ('online', (1 - online) * weights.get('online', 0.4) * 100, None),
        ('alarm', (1 - alarm) * weights.get('alarm', 0.3) * 100, alarm_issues),
        ('param', (1 - param) * weights.get('param', 0.2) * 100, param_issues),
        ('link', (1 - link) * weights.get('link', 0.1) * 100, None),
    ]
    contribs.sort(key=lambda x: -x[1])
    top = [{'dim': d, 'lost_points': round(c, 2), 'detail': det} for d, c, det in contribs if c > 0][:3]

    g_name, g_color = grade(total)
    return {
        'device_id': device.id,
        'score': round(total, 2),
        'grade': g_name,
        'grade_color': g_color,
        'is_cross_band_combiner': False,
        'breakdown': {
            'online': round(online * 100, 1),
            'alarm': round(alarm * 100, 1),
            'param': round(param * 100, 1),
            'link': round(link * 100, 1),
        },
        'top_issues': top,
    }


def compute_system_score(
    system_id: int,
    rule_set: Optional[HealthRuleSet] = None,
) -> Dict:
    """plan 5.2 系统分聚合."""
    devices: List[Device] = (
        db.session.query(Device)
        .filter(Device.system_id == system_id, Device.deleted_at.is_(None))
        .all()
    )

    weighted_sum = 0.0
    weight_total = 0.0
    skipped_cross_band = 0
    skipped_other = 0
    device_scores: List[dict] = []

    for d in devices:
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
        'devices': device_scores,
    }


def compute_project_score(
    project_id: int,
    rule_set: Optional[HealthRuleSet] = None,
) -> Dict:
    """plan 5.3 项目分聚合. 系统权重 = 该系统下挂的远端机数."""
    from app.models.org import System
    systems: List[System] = (
        db.session.query(System)
        .filter(System.project_id == project_id)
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
        sys_score = compute_system_score(s.id, rule_set)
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
            system_briefs.append({**sys_score, 'system_weight': remote_count})
            continue
        if remote_count == 0:
            system_briefs.append({**sys_score, 'system_weight': 0})
            continue
        weighted += sys_score['score'] * remote_count
        w_total += remote_count
        system_briefs.append({**sys_score, 'system_weight': remote_count})

    project_score = round(weighted / w_total, 2) if w_total > 0 else None
    g = grade(project_score) if project_score is not None else ('—', '#9CA3AF')
    return {
        'project_id': project_id,
        'score': project_score,
        'grade': g[0],
        'grade_color': g[1],
        'systems': system_briefs,
    }
