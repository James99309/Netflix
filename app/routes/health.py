"""Sprint 1: 健康度规则 + 项目健康度 + 历史 API. (2026-05-11 修正版)

修正点:
- 反馈 1: scope_type 新增 'system' 维度, GET 加 scope_type/scope_id 过滤
- 反馈 4: POST/PUT 接 included_device_ids
- 反馈 5: preview 加 scope='device'|'system' 双模式
- 反馈 1 续: DELETE 端点 (保护 default-global)
"""
from __future__ import annotations

from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.device import Device
from app.models.health import HealthRuleSet, HealthScoreHistory
from app.services.health_calculator import (
    compute_device_score, compute_project_score, compute_system_score, grade,
)
from app.utils.auth import login_required, role_required


bp = Blueprint('health', __name__)

ALLOWED_SCOPE_TYPES = ('global', 'system', 'product_type')


# ── 1. 规则 CRUD ──
@bp.route('/api/health-rules', methods=['GET'])
@login_required
def list_rules():
    """列出规则集. 可选过滤: ?scope_type=&scope_id=

    例: GET /api/health-rules?scope_type=system&scope_id=3 → 仅返绑定 system 3 的规则
    """
    q = db.session.query(HealthRuleSet).filter(HealthRuleSet.is_active.is_(True))
    scope_type = (request.args.get('scope_type') or '').strip()
    if scope_type:
        if scope_type not in ALLOWED_SCOPE_TYPES:
            return jsonify({'error': f'scope_type must be one of {ALLOWED_SCOPE_TYPES}'}), 400
        q = q.filter(HealthRuleSet.scope_type == scope_type)
    scope_id = request.args.get('scope_id', type=int)
    if scope_id is not None:
        q = q.filter(HealthRuleSet.scope_id == scope_id)
    rules = q.order_by(HealthRuleSet.scope_type.desc(), HealthRuleSet.id.asc()).all()
    return jsonify({'items': [r.to_dict() for r in rules]})


@bp.route('/api/health-rules', methods=['POST'])
@role_required('admin')
def create_rule():
    """新增规则 (admin). version 默认 1."""
    body = request.get_json(silent=True) or {}
    name = (body.get('name') or '').strip()
    scope_type = (body.get('scope_type') or 'global').strip()
    if not name:
        return jsonify({'error': 'name required'}), 400
    if scope_type not in ALLOWED_SCOPE_TYPES:
        return jsonify({'error': f'scope_type must be one of {ALLOWED_SCOPE_TYPES}'}), 400
    if scope_type in ('system', 'product_type') and not body.get('scope_id'):
        return jsonify({'error': f"scope_id required when scope_type='{scope_type}'"}), 400

    weights = body.get('weights') or {'online': 0.4, 'alarm': 0.3, 'param': 0.2, 'link': 0.1}
    if not isinstance(weights, dict):
        return jsonify({'error': 'weights must be dict'}), 400
    included = body.get('included_device_ids') or []
    if not isinstance(included, list):
        return jsonify({'error': 'included_device_ids must be list'}), 400
    # 2+3 D: 告警代码白名单
    included_codes = body.get('included_alarm_codes') or []
    if not isinstance(included_codes, list):
        return jsonify({'error': 'included_alarm_codes must be list'}), 400

    rule = HealthRuleSet(
        name=name,
        scope_type=scope_type,
        scope_id=body.get('scope_id'),
        weights=weights,
        param_thresholds=body.get('param_thresholds') or {},
        alarm_severity_weights=body.get('alarm_severity_weights') or {},
        included_device_ids=included,
        included_alarm_codes=included_codes,
        is_active=True,
        version=1,
    )
    db.session.add(rule)
    db.session.commit()
    return jsonify(rule.to_dict()), 201


@bp.route('/api/health-rules/<int:rid>', methods=['PUT'])
@role_required('admin')
def update_rule(rid: int):
    """修改规则 (admin). version 自增."""
    rule = db.session.get(HealthRuleSet, rid)
    if rule is None or not rule.is_active:
        return jsonify({'error': 'rule not found'}), 404
    body = request.get_json(silent=True) or {}
    if 'name' in body:
        name = (body.get('name') or '').strip()
        if not name:
            return jsonify({'error': 'name cannot be empty'}), 400
        rule.name = name
    if 'weights' in body:
        if not isinstance(body['weights'], dict):
            return jsonify({'error': 'weights must be dict'}), 400
        rule.weights = body['weights']
    if 'param_thresholds' in body:
        rule.param_thresholds = body['param_thresholds'] or {}
    if 'alarm_severity_weights' in body:
        rule.alarm_severity_weights = body['alarm_severity_weights'] or {}
    if 'included_device_ids' in body:
        if not isinstance(body['included_device_ids'], list):
            return jsonify({'error': 'included_device_ids must be list'}), 400
        rule.included_device_ids = body['included_device_ids']
    if 'included_alarm_codes' in body:
        if not isinstance(body['included_alarm_codes'], list):
            return jsonify({'error': 'included_alarm_codes must be list'}), 400
        rule.included_alarm_codes = body['included_alarm_codes']
    if 'scope_id' in body:
        rule.scope_id = body['scope_id']
    if 'scope_type' in body:
        st = (body.get('scope_type') or '').strip()
        if st not in ALLOWED_SCOPE_TYPES:
            return jsonify({'error': f'scope_type must be one of {ALLOWED_SCOPE_TYPES}'}), 400
        rule.scope_type = st
    rule.version = (rule.version or 1) + 1
    rule.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(rule.to_dict())


@bp.route('/api/health-rules/<int:rid>/applicable-params', methods=['GET'])
@login_required
def applicable_params(rid: int):
    """反馈 3: 列出该规则可勾选的参量集 (按 ProductType 分组).

    取规则适用范围 (scope=global → 所有绑驱动的 ProductType,
         scope=system → 该系统下设备的 ProductType 去重) 内每个型号的所有 DriverParam.
    """
    rule = db.session.get(HealthRuleSet, rid)
    if rule is None or not rule.is_active:
        return jsonify({'error': 'rule not found'}), 404

    from app.models.device import ProductType
    from app.models.driver import DriverParam

    if rule.scope_type == 'system' and rule.scope_id:
        rows = (
            db.session.query(Device.device_type_id)
            .filter(
                Device.system_id == rule.scope_id,
                Device.deleted_at.is_(None),
                Device.device_type_id.isnot(None),
            )
            .distinct()
            .all()
        )
        type_ids = [r[0] for r in rows]
    else:
        rows = (
            db.session.query(ProductType.id)
            .filter(
                ProductType.deleted_at.is_(None),
                ProductType.driver_version_id.isnot(None),
            )
            .all()
        )
        type_ids = [r[0] for r in rows]

    out = []
    for tid in type_ids:
        pt = db.session.get(ProductType, tid)
        if pt is None or pt.driver_version_id is None:
            continue
        params = (
            db.session.query(DriverParam)
            .filter(DriverParam.driver_version_id == pt.driver_version_id)
            .order_by(DriverParam.param_code)
            .all()
        )
        out.append({
            'product_type_id': pt.id,
            'product_type': pt.product_type,
            'name': pt.name,
            'driver_version_id': pt.driver_version_id,
            'params': [{
                'code': p.param_code,
                'name': p.param_name,
                'unit': p.unit,
                'is_common_metric_default': bool(p.is_common_metric),
                'default_thresholds': p.health_default_thresholds or None,
            } for p in params],
        })
    return jsonify({'product_types': out})


# G-029 (2026-05-20): 健康度算分白名单 — 按 driver_version 动态联动 driver_alarm_codes
@bp.route('/api/health-rules/<int:rid>/applicable-alarm-codes', methods=['GET'])
@login_required
def applicable_alarm_codes(rid: int):
    """该规则适用的 driver_alarm_codes (按 category 桶分组, 含来源标签).

    Scope:
      - system: 该系统关联网关 active driver_target 的 versions
      - global: 当前项目 (?project_id=N) 内所有 active 网关 versions 并集
      - product_type: scope_id=product_type_id → 其 driver_version_id

    方案 B (2026-05-23): "驱动告警码字典中被定义的内容" = 已映射 standard_code 的驱动码.
    未映射 = 字典里没定义 = 不算告警源, 不展示, 强迫运维去字典页补.

    Category 解析:
      L1: 该 scope 关联 system 的 alarm_template_id → alarm_rule_template_items.category (项目级覆写)
      L2: alarm_codes.category via dac.standard_code (平台标准码字典权威 — 跟 P1 三端口对齐)

    Response: {"groups": {fault:[...], performance:[...], connectivity:[...], environment:[...]}}
    每条: {driver_version_id, version, code, name, standard_code, standard_code_name,
           source: template|standard_code}
    """
    from sqlalchemy import text
    from app.models.driver import DriverTarget, DriverVersion, DriverAlarmCode
    from app.models.org import System
    from app.models.device import ProductType
    from app.models.alarm import AlarmRuleTemplateItem, AlarmCode

    rule = db.session.get(HealthRuleSet, rid)
    if rule is None or not rule.is_active:
        return jsonify({'error': 'rule not found'}), 404

    project_id = request.args.get('project_id', type=int)

    # 1) 解析 active driver_version 集合
    version_ids: set = set()
    template_ids: set = set()

    def _collect_versions_for_systems(sys_ids):
        if not sys_ids:
            return
        rows = db.session.execute(text("""
            SELECT DISTINCT COALESCE(dt.applied_version_id, dt.version_id) AS vid
              FROM service_accounts sa
              JOIN driver_targets dt ON dt.edge_sa_id = sa.id
                                    AND dt.is_active = true
                                    AND dt.deleted_at IS NULL
             WHERE sa.system_id = ANY(:ids)
               AND sa.deleted_at IS NULL
        """).bindparams(ids=list(sys_ids))).fetchall()
        for (vid,) in rows:
            if vid:
                version_ids.add(vid)
        # 顺带收集这些 system 关联的 alarm_template_id (用于 L1 lookup)
        rows2 = db.session.execute(text("""
            SELECT DISTINCT alarm_template_id FROM systems
             WHERE id = ANY(:ids) AND deleted_at IS NULL
               AND alarm_template_id IS NOT NULL
        """).bindparams(ids=list(sys_ids))).fetchall()
        for (tid,) in rows2:
            template_ids.add(tid)

    if rule.scope_type == 'system' and rule.scope_id:
        _collect_versions_for_systems([rule.scope_id])
    elif rule.scope_type == 'global':
        if not project_id:
            return jsonify({
                'groups': {c: [] for c in ('fault', 'performance', 'connectivity', 'environment')},
                'project_id': None, 'version_ids': [], 'reason': 'need ?project_id=',
            })
        sys_rows = db.session.execute(text("""
            SELECT id FROM systems WHERE project_id = :pid AND deleted_at IS NULL
        """).bindparams(pid=project_id)).fetchall()
        _collect_versions_for_systems([r[0] for r in sys_rows])
    elif rule.scope_type == 'product_type' and rule.scope_id:
        pt = db.session.get(ProductType, rule.scope_id)
        if pt and pt.driver_version_id:
            version_ids.add(pt.driver_version_id)

    if not version_ids:
        return jsonify({
            'groups': {c: [] for c in ('fault', 'performance', 'connectivity', 'environment')},
            'project_id': project_id, 'version_ids': [], 'supported_device_types': [],
        })

    # G-029 fix Bug 2 (修正): 不再用 driver_types.slug → 中文 mapping (slug 含 "udp_" 等驱动前缀不匹配),
    # 改用 driver_versions.device_models JSON → product_types.model → product_type 中文反查.
    # 这种方式准: 一份模拟近远端驱动 (slug=udp_simulation_near_num) device_models 同时含
    # 近端机 model (RFS-*) + 远端机 model (RFT-*) → 自动得到 ['近端机', '远端机'] 两个类型.
    model_rows = db.session.execute(text("""
        SELECT dv.device_models
          FROM driver_versions dv
         WHERE dv.id = ANY(:vids) AND dv.deleted_at IS NULL
    """).bindparams(vids=list(version_ids))).fetchall()
    supported_models: set = set()
    for (dm_json,) in model_rows:
        if isinstance(dm_json, list):
            for m in dm_json:
                if m:
                    supported_models.add(m)
    supported_device_type_names: set = set()
    if supported_models:
        type_rows = db.session.execute(text("""
            SELECT DISTINCT product_type
              FROM product_types
             WHERE deleted_at IS NULL
               AND model = ANY(:models)
               AND product_type IS NOT NULL
        """).bindparams(models=list(supported_models))).fetchall()
        for (pt_name,) in type_rows:
            if pt_name:
                supported_device_type_names.add(pt_name)

    # 2) 预查 template items: { (template_id, vid, code): item.category }
    item_cat_by_key: dict = {}
    if template_ids:
        items = AlarmRuleTemplateItem.query.filter(
            AlarmRuleTemplateItem.template_id.in_(list(template_ids)),
            AlarmRuleTemplateItem.driver_version_id.in_(list(version_ids)),
            AlarmRuleTemplateItem.trigger_type == 'event',
        ).all()
        for it in items:
            # 同 (vid, code) 多模板时取第一个 (L1)
            key = (it.driver_version_id, it.alarm_code)
            if key not in item_cat_by_key:
                item_cat_by_key[key] = it.category or 'fault'

    # 3) 拉 driver_alarm_codes + version, 仅取已映射 standard_code 的条目 (方案 B)
    rows = (
        db.session.query(DriverAlarmCode, DriverVersion)
        .join(DriverVersion, DriverVersion.id == DriverAlarmCode.driver_version_id)
        .filter(DriverAlarmCode.driver_version_id.in_(list(version_ids)),
                DriverAlarmCode.standard_code.isnot(None),
                DriverVersion.deleted_at.is_(None))
        .order_by(DriverVersion.id, DriverAlarmCode.code)
        .all()
    )
    # 标准码字典: code → AlarmCode (单一源头, 跟 codes-for-version / _resolve_alarm_metadata / groups 对齐)
    std_map = {ac.code: ac for ac in AlarmCode.query.all()}

    groups = {'fault': [], 'performance': [], 'connectivity': [], 'environment': []}
    for dac, ver in rows:
        std = std_map.get(dac.standard_code)
        if not std:
            continue  # standard_code 指向不存在的 alarm_codes (脏数据), 跳
        key = (dac.driver_version_id, dac.code)
        if key in item_cat_by_key:
            cat = item_cat_by_key[key]
            source = 'template'
        else:
            cat = std.category or 'fault'
            source = 'standard_code'
        if cat not in groups:
            cat = 'fault'
        groups[cat].append({
            'driver_version_id': dac.driver_version_id,
            'version': ver.version,
            'code': dac.code,
            'name': dac.name,
            'standard_code': dac.standard_code,
            'standard_code_name': std.name,
            'source': source,
        })
    return jsonify({
        'groups': groups,
        'project_id': project_id,
        'version_ids': sorted(version_ids),
        'supported_device_types': sorted(supported_device_type_names),
    })


@bp.route('/api/health-rules/<int:rid>', methods=['DELETE'])
@role_required('admin')
def delete_rule(rid: int):
    """软删规则. default-global 受保护不让删."""
    rule = db.session.get(HealthRuleSet, rid)
    if rule is None or not rule.is_active:
        return jsonify({'error': 'rule not found'}), 404
    if rule.name == 'default-global':
        return jsonify({'error': 'default-global rule is built-in, cannot delete'}), 403
    rule.is_active = False
    rule.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'deleted': True, 'id': rid})


# ── 2. 预览算分 (反馈 5: 拆系统/设备双模式) ──
@bp.route('/api/health-rules/preview', methods=['POST'])
@login_required
def preview_rule():
    """预览算分. body 任选:
      - scope='device' + device_id  → 单设备分
      - scope='system' + system_id  → 系统聚合 (走 included_device_ids 过滤)
    其余字段 (weights / param_thresholds / alarm_severity_weights / included_device_ids) 任传, 不入库.
    """
    body = request.get_json(silent=True) or {}
    scope = (body.get('scope') or 'device').strip()

    # 构造临时 rule (未入 session)
    draft = HealthRuleSet(
        name='__preview__',
        scope_type='global',
        weights=body.get('weights') or {'online': 0.4, 'alarm': 0.3, 'param': 0.2, 'link': 0.1},
        param_thresholds=body.get('param_thresholds') or {},
        alarm_severity_weights=body.get('alarm_severity_weights') or {},
        included_device_ids=body.get('included_device_ids') or [],
        is_active=True,
        version=0,
    )

    if scope == 'device':
        device_id = body.get('device_id')
        if not device_id:
            return jsonify({'error': "device_id required when scope='device'"}), 400
        device = db.session.get(Device, int(device_id))
        if device is None or device.deleted_at is not None:
            return jsonify({'error': 'device not found'}), 404
        return jsonify(compute_device_score(device, rule_set=draft))

    if scope == 'system':
        system_id = body.get('system_id')
        if not system_id:
            return jsonify({'error': "system_id required when scope='system'"}), 400
        return jsonify(compute_system_score(int(system_id), rule_set=draft))

    return jsonify({'error': "scope must be 'device' or 'system'"}), 400


# ── 3. 项目健康度 ──
@bp.route('/api/overview/health/<int:project_id>', methods=['GET'])
@login_required
def project_health(project_id: int):
    """plan 4.1: 项目健康度. 各系统按 scope_type=system 规则分层查 (反馈 1).
    5.13: ?area_id=X 时返回该区域设备的算术平均健康度 (简化版, 不走系统聚合)."""
    area_id = request.args.get('area_id', type=int)
    if area_id is None:
        return jsonify(compute_project_score(project_id, rule_set=None))

    # 区域级: 拉 area 内所有非跨频设备, 算各自分数, 算术平均
    from app.models.device import Device
    from app.services.health_calculator import compute_device_score, grade as grade_fn
    devices = (db.session.query(Device)
        .filter(Device.project_id == project_id,
                Device.area_id == area_id,
                Device.deleted_at.is_(None),
                Device.is_cross_system.is_(False))
        .all())
    scored = []
    for d in devices:
        ds = compute_device_score(d, rule_set=None)
        s = ds.get('score')
        if s is not None:
            scored.append({'device_id': d.id, 'score': s})
    if not scored:
        return jsonify({
            'project_id': project_id,
            'area_id': area_id,
            'score': None,
            'grade': '—',
            'grade_color': '#9CA3AF',
            'systems': [],
            'device_count': len(devices),
            'scored_count': 0,
            'scope': 'area',
        })
    avg = round(sum(x['score'] for x in scored) / len(scored), 2)
    g_name, g_color = grade_fn(avg)
    return jsonify({
        'project_id': project_id,
        'area_id': area_id,
        'score': avg,
        'grade': g_name,
        'grade_color': g_color,
        'systems': [],  # area 级不按系统聚合
        'device_count': len(devices),
        'scored_count': len(scored),
        'scope': 'area',
    })


# ── 4. 历史 ──
@bp.route('/api/health/history', methods=['GET'])
@login_required
def health_history():
    scope_type = (request.args.get('scope_type') or '').strip()
    scope_id = request.args.get('scope_id', type=int)
    if scope_type not in ('device', 'system', 'project') or not scope_id:
        return jsonify({'error': 'scope_type (device|system|project) + scope_id required'}), 400
    to_str = request.args.get('to')
    from_str = request.args.get('from')
    try:
        to_ts = datetime.fromisoformat(to_str.replace('Z', '+00:00')) if to_str else datetime.utcnow()
        from_ts = (
            datetime.fromisoformat(from_str.replace('Z', '+00:00')) if from_str
            else to_ts - timedelta(days=7)
        )
    except ValueError:
        return jsonify({'error': 'invalid datetime format (use ISO 8601)'}), 400

    if to_ts.tzinfo is not None:
        to_ts = to_ts.replace(tzinfo=None)
    if from_ts.tzinfo is not None:
        from_ts = from_ts.replace(tzinfo=None)

    rows = (
        db.session.query(HealthScoreHistory)
        .filter(
            HealthScoreHistory.scope_type == scope_type,
            HealthScoreHistory.scope_id == scope_id,
            HealthScoreHistory.ts >= from_ts,
            HealthScoreHistory.ts <= to_ts,
        )
        .order_by(HealthScoreHistory.ts.asc())
        .all()
    )
    return jsonify({
        'scope_type': scope_type,
        'scope_id': scope_id,
        'from': from_ts.isoformat(),
        'to': to_ts.isoformat(),
        'items': [r.to_dict() for r in rows],
    })

# Sprint 3 T1 (2026-05-11): 总览大屏 - 项目区域列表
@bp.route('/api/overview/areas/<int:project_id>', methods=['GET'])
@login_required
def overview_areas(project_id):
    """返回项目下所有区域 + 健康度 + 告警严重度 (大屏地图模式用).

    字段: id, name, center_lng/lat, boundary_polygon, alarm_severity, health_score
    alarm_severity: 该区域下设备活跃告警的最高严重度 (critical/high/medium/low/normal)
    health_score: 暂返 null (后续接 area-level 健康度)
    """
    from app.models.area import Area
    from app.models.device import Device
    from app.models.alarm import Alarm, AlarmCode
    SEVERITY_ORDER = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1, 'normal': 0}
    SEVERITY_ALIAS = {'major': 'high', 'minor': 'medium', 'warning': 'low'}

    areas = (Area.query
             .filter(Area.project_id == project_id, Area.deleted_at.is_(None))
             .order_by(Area.sort_order, Area.id)
             .all())
    if not areas:
        return jsonify([])

    # 该项目活跃告警 + AlarmCode level 一次性预查
    code_level = {c.code: (c.level or 'medium').lower() for c in AlarmCode.query.all()}
    active_alarms = (
        db.session.query(Alarm, Device.area_id)
        .join(Device, Device.id == Alarm.device_id)
        .filter(
            Device.deleted_at.is_(None),
            Alarm.status.in_(('triggered', 'acknowledged', 'processing')),
        ).all()
    )
    sev_by_area = {}
    for alarm, area_id in active_alarms:
        if area_id is None:
            continue
        lvl = code_level.get(alarm.alarm_type, 'medium')
        lvl = SEVERITY_ALIAS.get(lvl, lvl)
        cur = sev_by_area.get(area_id, 'normal')
        if SEVERITY_ORDER.get(lvl, 0) > SEVERITY_ORDER.get(cur, 0):
            sev_by_area[area_id] = lvl

    result = []
    for a in areas:
        result.append({
            'id': a.id,
            'name': a.name,
            'center_lng': a.center_lng,
            'center_lat': a.center_lat,
            'boundary_polygon': a.boundary_polygon,
            'alarm_severity': sev_by_area.get(a.id, 'normal'),
            'health_score': None,
        })
    return jsonify(result)


@bp.route('/api/overview/area-compare/<int:project_id>', methods=['GET'])
@login_required
def overview_area_compare(project_id):
    """区域横向比较 (项目总览面板 "区域横向比较" 榱状柱图).

    字段: id, name, device_total, device_online, online_rate(%),
          alarm_critical/high/medium/low/total, health_score, personnel_count
    """
    from app.models.area import Area
    from app.models.device import Device
    from app.models.alarm import Alarm, AlarmCode
    from app.models.personnel import Personnel
    SEVERITY_ALIAS = {'major': 'high', 'minor': 'medium', 'warning': 'low'}
    code_level = {c.code: (c.level or 'medium').lower() for c in AlarmCode.query.all()}

    areas = (Area.query
             .filter(Area.project_id == project_id, Area.deleted_at.is_(None))
             .order_by(Area.sort_order, Area.id)
             .all())
    if not areas:
        return jsonify([])

    devs = (Device.query
            .filter(Device.project_id == project_id, Device.deleted_at.is_(None))
            .all())
    dev_by_area = {}
    online_by_area = {}
    dev_id2area = {}
    for d in devs:
        aid = d.area_id
        if not aid:
            continue
        dev_by_area[aid] = dev_by_area.get(aid, 0) + 1
        if d.is_online:
            online_by_area[aid] = online_by_area.get(aid, 0) + 1
        dev_id2area[d.id] = aid

    alarms = (db.session.query(Alarm)
              .join(Device, Device.id == Alarm.device_id)
              .filter(Alarm.status.in_(('triggered', 'acknowledged', 'processing')),
                      Device.project_id == project_id,
                      Device.deleted_at.is_(None))
              .all())
    alarm_by_area = {}
    for a in alarms:
        aid = dev_id2area.get(a.device_id)
        if not aid:
            continue
        lvl = code_level.get(a.alarm_type, 'medium')
        lvl = SEVERITY_ALIAS.get(lvl, lvl)
        bucket = alarm_by_area.setdefault(aid, {'critical': 0, 'high': 0, 'medium': 0, 'low': 0})
        if lvl in bucket:
            bucket[lvl] += 1

    area_ids = {a.id for a in areas}
    persons = Personnel.query.filter(
        Personnel.deleted_at.is_(None),
        Personnel.area_id.in_(area_ids) if area_ids else False,
    ).all()
    pers_by_area = {}
    for p in persons:
        if p.area_id:
            pers_by_area[p.area_id] = pers_by_area.get(p.area_id, 0) + 1

    result = []
    for a in areas:
        total = dev_by_area.get(a.id, 0)
        online = online_by_area.get(a.id, 0)
        rate = round((online / total * 100), 1) if total else 0
        ab = alarm_by_area.get(a.id, {})
        c = ab.get('critical', 0); h = ab.get('high', 0); m = ab.get('medium', 0); l = ab.get('low', 0)
        alarm_total = c + h + m + l
        penalty = c * 15 + h * 8 + m * 3 + l * 1
        health = max(0, min(100, round(rate - penalty, 1)))
        result.append({
            'id': a.id, 'name': a.name,
            'device_total': total, 'device_online': online, 'online_rate': rate,
            'alarm_critical': c, 'alarm_high': h, 'alarm_medium': m, 'alarm_low': l,
            'alarm_total': alarm_total,
            'health_score': health,
            'personnel_count': pers_by_area.get(a.id, 0),
        })
    return jsonify(result)


# Sprint 3 A (2026-05-11): 总览大屏 - TOP N 告警设备 (运维区 TOP10 真实数据源)
@bp.route('/api/overview/top-alarms/<int:project_id>', methods=['GET'])
@login_required
def overview_top_alarms(project_id):
    """返回项目下告警次数最多的设备 TOP N (大屏运维区用).

    Query params:
      - limit: int, 默认 10, 最大 20
      - hours: int, 时间窗口 (小时), 默认 24; 传 0 表示不限时间
    返回: [{ device_id, device_name, count, latest_at }]
    """
    from sqlalchemy import func
    from app.models.alarm import Alarm
    from app.models.device import Device

    try:
        limit = min(max(1, int(request.args.get('limit', 10))), 20)
    except (TypeError, ValueError):
        limit = 10
    try:
        hours = int(request.args.get('hours', 24))
    except (TypeError, ValueError):
        hours = 24
    # 5.13 area_id 过滤 (大屏地图模式选区域时缩小数据范围)
    area_id = request.args.get('area_id', type=int)

    q = (
        db.session.query(
            Alarm.device_id,
            Device.name.label('device_name'),
            func.count(Alarm.id).label('count'),
            func.max(Alarm.created_at).label('latest_at'),
        )
        .join(Device, Device.id == Alarm.device_id)
        .filter(
            Device.deleted_at.is_(None),
            Device.project_id == project_id,
        )
    )
    if area_id is not None:
        q = q.filter(Device.area_id == area_id)
    # S1-2: system_id filter for device-center overview drill-down
    system_id = request.args.get("system_id", type=int)
    if system_id is not None:
        q = q.filter(Device.system_id == system_id)
    if hours > 0:
        from datetime import datetime, timedelta
        from_ts = datetime.utcnow() - timedelta(hours=hours)
        q = q.filter(Alarm.created_at >= from_ts)

    rows = (
        q.group_by(Alarm.device_id, Device.name)
         .order_by(func.count(Alarm.id).desc())
         .limit(limit)
         .all()
    )

    result = [
        {
            'device_id': r.device_id,
            'device_name': r.device_name or f'设备 #{r.device_id}',
            'count': int(r.count or 0),
            'latest_at': r.latest_at.isoformat() if r.latest_at else None,
        }
        for r in rows
    ]
    return jsonify(result)


# 2+3 B3 (2026-05-11): 参数告警触发开发端点 (admin, 手动触发用于测试)
@bp.route('/api/dev/trigger-param-alarms/<int:project_id>', methods=['POST'])
@role_required('admin')
def dev_trigger_param_alarms(project_id):
    from app.services.parameter_alarm_service import (
        trigger_parameter_alarms_for_project,
    )
    result = trigger_parameter_alarms_for_project(project_id)
    return jsonify(result)


# Sprint 3 B (2026-05-12): 总览大屏 - 业务 5 卡聚合
@bp.route('/api/overview/kpi-cards/<int:project_id>', methods=['GET'])
@login_required
def overview_kpi_cards(project_id):
    """5 张业务 KPI 卡聚合数据 (一次拉完, 替代前端 mock).

    返回数组顺序固定: 在岗人员 / 今日巡更 / 今日工单 / 设备利用 / 通话统计

    每卡字段:
      key: 标识 (前端 v-for key)
      label: 显示名
      num: 主数字 (当前/已完成)
      plan: 基数 (计划/总量), null 表示无基数
      ratio: 百分比 (0-100), null 表示无意义
      trend: 7d 数组, oldest first, 用于 sparkline
      unit: 单位后缀, 如 '%' 或 null
    """
    from datetime import datetime, timedelta
    from sqlalchemy import func, cast, Date
    from app.models.personnel import Personnel
    from app.models.patrol import PatrolTask
    from app.models.workorder import WorkOrder
    from app.models.recording import Recording
    from app.models.alarm import Alarm
    from app.models.device import Device

    today = datetime.utcnow().date()
    seven_start = today - timedelta(days=6)
    # 5.13 area_id 过滤 (大屏地图模式选区域时缩小数据范围)
    # Personnel/Device 直接 area_id 过滤; PatrolTask/WorkOrder 暂保持项目级 (业务表无 area_id)
    # Recording 通过 device_id → device.area_id 间接过滤
    area_id = request.args.get('area_id', type=int)
    area_device_ids = None
    if area_id is not None:
        area_device_ids = [d.id for d in Device.query
                           .filter(Device.project_id == project_id,
                                   Device.area_id == area_id,
                                   Device.deleted_at.is_(None)).all()]

    def _trend(rows_by_date):
        out = []
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            out.append(int(rows_by_date.get(d, 0)))
        return out

    # ─── 1. 在岗人员 ───
    p_q_base = Personnel.query.filter(
        Personnel.project_id == project_id,
        Personnel.deleted_at.is_(None),
        Personnel.status == 'active',
    )
    if area_id is not None:
        p_q_base = p_q_base.filter(Personnel.area_id == area_id)
    p_total = p_q_base.count()
    p_online = p_q_base.filter(Personnel.is_online.is_(True)).count()
    p_trend_q = (db.session.query(
            cast(Personnel.last_active_at, Date).label('d'),
            func.count(Personnel.id).label('c'))
        .filter(Personnel.project_id == project_id,
                Personnel.deleted_at.is_(None),
                Personnel.last_active_at >= seven_start))
    if area_id is not None:
        p_trend_q = p_trend_q.filter(Personnel.area_id == area_id)
    p_trend_rows = p_trend_q.group_by('d').all()
    p_trend_map = {r.d: r.c for r in p_trend_rows}

    # ─── 2. 今日巡更 ───
    pt_total_today = (PatrolTask.query
        .filter(PatrolTask.project_id == project_id,
                PatrolTask.task_date == today)
        .count())
    pt_done_today = (PatrolTask.query
        .filter(PatrolTask.project_id == project_id,
                PatrolTask.task_date == today,
                PatrolTask.status == 'completed')
        .count())
    pt_trend_rows = (db.session.query(
            PatrolTask.task_date.label('d'),
            func.count(PatrolTask.id).label('c'))
        .filter(PatrolTask.project_id == project_id,
                PatrolTask.status == 'completed',
                PatrolTask.task_date >= seven_start,
                PatrolTask.task_date <= today)
        .group_by(PatrolTask.task_date).all())
    pt_trend_map = {r.d: r.c for r in pt_trend_rows}

    # ─── 3. 今日工单 ───
    wo_today_q = (WorkOrder.query
        .filter(WorkOrder.project_id == project_id,
                WorkOrder.deleted_at.is_(None),
                cast(WorkOrder.created_at, Date) == today))
    wo_total_today = wo_today_q.count()
    wo_done_today = wo_today_q.filter(WorkOrder.status == 4).count()
    wo_trend_rows = (db.session.query(
            cast(WorkOrder.created_at, Date).label('d'),
            func.count(WorkOrder.id).label('c'))
        .filter(WorkOrder.project_id == project_id,
                WorkOrder.deleted_at.is_(None),
                cast(WorkOrder.created_at, Date) >= seven_start)
        .group_by('d').all())
    wo_trend_map = {r.d: r.c for r in wo_trend_rows}

    # ─── 4. 设备利用 (健康度 % = 健康设备 / 总设备 × 100) ───
    dev_q_base = Device.query.filter(
        Device.project_id == project_id,
        Device.deleted_at.is_(None),
    )
    if area_id is not None:
        dev_q_base = dev_q_base.filter(Device.area_id == area_id)
    dev_total = dev_q_base.count()
    dev_with_alarm_q = (db.session.query(Alarm.device_id)
        .join(Device, Device.id == Alarm.device_id)
        .filter(Device.project_id == project_id,
                Device.deleted_at.is_(None),
                Alarm.status.in_(('triggered', 'acknowledged', 'processing'))))
    if area_id is not None:
        dev_with_alarm_q = dev_with_alarm_q.filter(Device.area_id == area_id)
    dev_with_alarm_ids = set(r[0] for r in dev_with_alarm_q.distinct().all())
    dev_healthy_q = dev_q_base.filter(Device.status == 'online')
    if dev_with_alarm_ids:
        dev_healthy_q = dev_healthy_q.filter(~Device.id.in_(dev_with_alarm_ids))
    dev_healthy = dev_healthy_q.count()
    util_ratio = round(dev_healthy / dev_total * 100) if dev_total > 0 else 0

    # ─── 5. 通话统计 (今日录音条数) ───
    rec_q_today = Recording.query.filter(
        Recording.project_id == project_id,
        cast(Recording.start_time, Date) == today,
    )
    if area_device_ids is not None:
        rec_q_today = rec_q_today.filter(Recording.device_id.in_(area_device_ids)) if area_device_ids else rec_q_today.filter(db.false())
    rec_today = rec_q_today.count()
    rec_trend_q = (db.session.query(
            cast(Recording.start_time, Date).label('d'),
            func.count(Recording.id).label('c'))
        .filter(Recording.project_id == project_id,
                Recording.start_time >= seven_start))
    if area_device_ids is not None:
        rec_trend_q = rec_trend_q.filter(Recording.device_id.in_(area_device_ids)) if area_device_ids else rec_trend_q.filter(db.false())
    rec_trend_rows = rec_trend_q.group_by('d').all()
    rec_trend_map = {r.d: r.c for r in rec_trend_rows}

    def _ratio(a, b):
        return round(a / b * 100) if b and b > 0 else 0

    return jsonify([
        {
            'key': 'personnel',
            'label': '在岗人员',
            'num': p_online,
            'plan': p_total,
            'ratio': _ratio(p_online, p_total),
            'trend': _trend(p_trend_map),
            'unit': None,
        },
        {
            'key': 'patrol',
            'label': '今日巡更',
            'num': pt_done_today,
            'plan': pt_total_today,
            'ratio': _ratio(pt_done_today, pt_total_today),
            'trend': _trend(pt_trend_map),
            'unit': None,
        },
        {
            'key': 'workorder',
            'label': '今日工单',
            'num': wo_done_today,
            'plan': wo_total_today,
            'ratio': _ratio(wo_done_today, wo_total_today),
            'trend': _trend(wo_trend_map),
            'unit': None,
        },
        {
            'key': 'device_util',
            'label': '设备利用',
            'num': util_ratio,
            'plan': 100,
            'ratio': util_ratio,
            'trend': [util_ratio] * 7,
            'unit': '%',
        },
        {
            'key': 'call',
            'label': '通话统计',
            'num': rec_today,
            'plan': None,
            'ratio': None,
            'trend': _trend(rec_trend_map),
            'unit': None,
        },
    ])
