"""Sprint 1: 健康度算分引擎 — 设备/系统/项目三级.

算法依据 plan section 5.1-5.4 + 2026-05-11 修正:
- 设备分 (乘性折扣): 100 × [online×w_online + online × (alarm×w_alarm + param×w_param + link×w_link)]
  · offline 时其他维度归零 (用户反馈 6: 维度优先级)
  · 设计目标: offline → total=0; online=1.0 → 正常加权
- 系统分 = (Σ远端机×0.5 + Σ近端机×0.3 + Σ信道机×0.2) / 加权设备数
  · 受 included_device_ids 规则级白名单过滤 (用户反馈 4)
- 项目分 = Σ(系统分 × 系统权重) / Σ系统权重, 权重 = 该系统下挂的远端机数
- 跨频合路器 (is_cross_system=True) 不参与任何级别聚合 (决策 13)

规则集分层覆盖 (用户反馈 1):
- 优先级: scope_type='system'(scope_id=system_id) > 'product_type'(scope_id=product_type_id) > 'global'
- compute_device_score(rule_set=None) → 自动 _resolve_rule_for_device

接口:
- compute_device_score(device, rule_set=None) → {score, breakdown, top_issues}
- compute_system_score(system_id, rule_set=None) → {score, devices, ...}
- compute_project_score(project_id, rule_set=None) → {score, systems, ...}
- _resolve_rule_for_device(device) → HealthRuleSet | None
- grade(score) → ('优秀'|'良好'|'关注'|'异常', color)

Known gap (sprint 1 内不接):
- ProductType 表当前无 driver_version_id, 无法从设备反查 DriverParam → _param_score 暂返 1.0
- 等产品库改造 (建立 ProductType↔DriverVersion 绑定) 后启用真实算法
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


def _get_rule_set(rule_set: Optional[HealthRuleSet]) -> Tuple[dict, dict, dict, list]:
    """从 rule_set 解出 weights / param_thresholds / severity_weights / included_device_ids."""
    if rule_set is None:
        return (_DEFAULT_WEIGHTS, {}, _DEFAULT_SEVERITY, [])
    return (
        rule_set.weights or _DEFAULT_WEIGHTS,
        rule_set.param_thresholds or {},
        rule_set.alarm_severity_weights or _DEFAULT_SEVERITY,
        rule_set.included_device_ids or [],
    )


def _resolve_rule_for_device(device: Device) -> Optional[HealthRuleSet]:
    """规则分层覆盖 (用户反馈 1): system > product_type > global.

    返回第一个匹配的活跃规则; 全无 → None (调用方用默认值).
    """
    # 1. system 规则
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

    # 2. product_type 规则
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

    # 3. global 规则 (default-global 必在)
    return (
        db.session.query(HealthRuleSet)
        .filter(HealthRuleSet.scope_type == 'global', HealthRuleSet.is_active.is_(True))
        .order_by(HealthRuleSet.id.asc())
        .first()
    )


def _resolve_rule_for_system(system_id: int) -> Optional[HealthRuleSet]:
    """系统级规则查找: system > global."""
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


def _alarm_score(device_id: int, severity_weights: dict) -> Tuple[float, List[dict]]:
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
        level = (code.level if code is not None else None) or 'warning'
        w = severity_weights.get(level, 0.0)
        total_weight += w
        briefs.append({'alarm_id': a.id, 'level': level, 'weight': w, 'code': a.alarm_type})
    raw = total_weight / _NMAX
    score = 1.0 - min(1.0, raw)
    return (score, briefs)


def _in_range(val: float, t: dict) -> bool:
    """阈值判定 — green 区算合格.

    单向 (仅 greenMax/yellowMax): val <= greenMax → 合格
    双向 (4 全): greenMin <= val <= greenMax → 合格
    """
    g_min = t.get('greenMin')
    g_max = t.get('greenMax')
    if g_min is not None and g_max is not None:
        return g_min <= val <= g_max
    if g_max is not None:
        return val <= g_max
    if g_min is not None:
        return val >= g_min
    return True  # 阈值不完整, 不判 (避免误扣)


def _param_score(device: Device, rule_param_thresholds: dict) -> Tuple[float, List[dict]]:
    """plan 5.1 + 反馈 3 (2026-05-11): 参数维度算分.

    rule_param_thresholds 支持两种结构:
      新格式 (嵌套, 反馈 3): { "<product_type_id>": { "<code>": {greenMin/Max/yellowMin/Max} } }
        · "出现在字典里" = 参与计算 + 阈值定义 (一举两得)
      旧格式 (flat, 兼容): { "<code>": {greenMin/Max/yellowMin/Max} }
        · 仅覆盖阈值, 参与列表回退驱动 XML is_common_metric=true

    降级链:
      1. 嵌套命中该 type → 用字典 keys 作参与列表 + 嵌套阈值
      2. flat 命中 code → 用 flat 阈值, 参与列表回退驱动默认
      3. 都未配 → 驱动 XML <isCommonMetric> 兜底
    """
    if not device.device_type_id:
        return (1.0, [])
    pt = db.session.query(ProductType).get(device.device_type_id)
    if pt is None or not pt.driver_version_id:
        return (1.0, [])

    from app.models.driver import DriverParam
    pt_id_str = str(pt.id)

    rule_for_type = (rule_param_thresholds or {}).get(pt_id_str)
    is_nested = isinstance(rule_for_type, dict) and bool(rule_for_type)

    if is_nested:
        participating_codes = set(rule_for_type.keys())
    else:
        defaults = (
            db.session.query(DriverParam)
            .filter(
                DriverParam.driver_version_id == pt.driver_version_id,
                DriverParam.is_common_metric.is_(True),
            )
            .all()
        )
        participating_codes = {p.param_code for p in defaults}

    if not participating_codes:
        return (1.0, [])

    all_params = (
        db.session.query(DriverParam)
        .filter(
            DriverParam.driver_version_id == pt.driver_version_id,
            DriverParam.param_code.in_(participating_codes),
        )
        .all()
    )

    store = get_telemetry_store()
    total = 0
    in_range = 0
    issues: List[dict] = []
    for p in all_params:
        latest = store.latest(device.id, p.param_code)
        if latest is None:
            continue
        _, val = latest
        # 阈值优先级: 嵌套 > flat (旧) > 驱动 XML 默认
        thresholds = None
        if is_nested:
            thresholds = rule_for_type.get(p.param_code)
        if not thresholds:
            flat = (rule_param_thresholds or {}).get(p.param_code)
            if isinstance(flat, dict):
                thresholds = flat
        if not thresholds:
            thresholds = p.health_default_thresholds
        if not thresholds:
            continue
        if _in_range(val, thresholds):
            in_range += 1
        else:
            issues.append({
                'param_code': p.param_code,
                'param_name': p.param_name,
                'value': float(val),
                'thresholds': thresholds,
            })
        total += 1
    if total == 0:
        return (1.0, [])
    return (in_range / total, issues)


def _link_score(device: Device) -> float:
    return 1.0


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
    """plan 5.1 设备分 + 用户反馈 6 乘性折扣.

    公式: total = 100 × (online×w_online + online × (alarm×w_alarm + param×w_param + link×w_link))
    → online=0 (offline) 时 total=0
    → online=1 时退化为正常加权 (4 维和正常加)

    rule_set=None → 自动按 device 分层查找规则.
    跨频合路器 (is_cross_system=True) 返特殊 marker.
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
    weights, param_thresholds, severity, _ = _get_rule_set(rule_set)

    online = _online_score(device)
    alarm, alarm_issues = _alarm_score(device.id, severity)
    param, param_issues = _param_score(device, param_thresholds)
    link = _link_score(device)

    w_on = weights.get('online', 0.4)
    w_al = weights.get('alarm', 0.3)
    w_pa = weights.get('param', 0.2)
    w_li = weights.get('link', 0.1)

    # 乘性折扣 — 用户反馈 6
    others_sum = alarm * w_al + param * w_pa + link * w_li
    total = 100 * (online * w_on + online * others_sum)

    contribs = [
        ('online', (1 - online) * w_on * 100, None),
        # 其他维度的扣分要受 online 折扣影响 — 若 online=0, 其他维度"无意义"不扣分
        ('alarm', (1 - alarm) * w_al * 100 * online if online else 0, alarm_issues),
        ('param', (1 - param) * w_pa * 100 * online if online else 0, param_issues),
        ('link', (1 - link) * w_li * 100 * online if online else 0, None),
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
        'rule_set_id': rule_set.id if rule_set else None,
        'rule_set_scope': rule_set.scope_type if rule_set else None,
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
    """plan 5.2 系统分聚合 + 用户反馈 4 included_device_ids 过滤."""
    if rule_set is None:
        rule_set = _resolve_rule_for_system(system_id)
    _, _, _, included_ids = _get_rule_set(rule_set)
    included_set = set(included_ids) if included_ids else None  # None 表示不过滤

    q = (
        db.session.query(Device)
        .filter(Device.system_id == system_id, Device.deleted_at.is_(None))
    )
    devices: List[Device] = q.all()

    weighted_sum = 0.0
    weight_total = 0.0
    skipped_cross_band = 0
    skipped_other = 0
    skipped_excluded = 0
    device_scores: List[dict] = []

    for d in devices:
        # 设备白名单过滤 (用户反馈 4): 规则定义了 included_device_ids 非空时, 仅算列表内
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
    """plan 5.3 项目分聚合. 每个系统用各自分层规则 (rule_set 参数被忽略, 内部自动查)."""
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
        # 用户反馈 1: 每个系统按 system > global 分层查规则, 不强制传 rule_set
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
