"""告警规则模板 V2 (按型号分层 + 克隆/引用 + 系统一对一绑定).

数据模型:
- AlarmRuleTemplate: 模板整体 (code/name/描述/内置/owner_system_id/source_template_id)
- AlarmRuleTemplateItem: 模板明细 (template_id, device_type, product_type_id, alarm_code, level, threshold, notify_roles, enabled)
- systems.alarm_template_id: 系统绑定的模板 id (一对一, 可 NULL)

绑定模式:
- 引用: system.alarm_template_id 指向某公共模板 (owner_system_id=NULL)
- 独占: system.alarm_template_id 指向其克隆出的模板 (owner_system_id=该系统)

不变量:
- owner_system_id 非 NULL 的模板, 只能被 owner 系统绑
- 被任何系统绑定的模板, 不能被删除 (需先解绑)
- is_system=true 的模板不能被删 (但可以被克隆)
"""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt
from sqlalchemy import or_, text

from app.extensions import db
from app.models.alarm import (
    AlarmRuleTemplate, AlarmRuleTemplateItem, AlarmCode,
)
from app.models.org import System
from app.models.device import ProductType
from app.models.driver import DriverVersion, DriverAlarmCode
from app.utils.auth import login_required, role_required

bp = Blueprint('alarm_rule_templates', __name__)

_ALLOWED_LEVELS = ('critical', 'high', 'medium', 'low')
# 2+3 B1 (2026-05-11): 业务类别 4 选 1
# fault=故障, performance=性能, connectivity=连通, environment=环境
_ALLOWED_CATEGORIES = ('fault', 'performance', 'connectivity', 'environment')
# 2+3 B2 (2026-05-11): 触发类型 2 选 1 (event=设备主动喊, parameter=平台监控触发)
_ALLOWED_TRIGGER_TYPES = ('event', 'parameter')


def _current_uid():
    claims = get_jwt() or {}
    sub = claims.get('sub')
    if isinstance(sub, str):
        try: return int(sub)
        except ValueError: return None
    return sub


# G-030 (2026-05-20): G-028 重构后这些 deprecated endpoints 0 前端调用, 已删除:
#   - _validate_device_type / _validate_product_type_for_device helpers
#   - meta/device-types (替代: applicable-product-types)
#   - suggest-codes (替代: codes-for-version)
#   - meta/alarm-codes (替代: codes-for-version + applicable-alarm-codes)
#   - meta/driver-params/<pt> (替代: codes-for-version 返回 param_codes)


# ── 模板 CRUD ──

@bp.route('/api/alarm-rule-templates', methods=['GET'])
@login_required
def list_templates():
    q = AlarmRuleTemplate.query
    # 过滤: kind=public (公共), kind=owned (系统独占), kind=builtin (内置)
    kind = request.args.get('kind')
    if kind == 'public':
        q = q.filter(AlarmRuleTemplate.owner_system_id.is_(None))
    elif kind == 'owned':
        q = q.filter(AlarmRuleTemplate.owner_system_id.isnot(None))
    elif kind == 'builtin':
        q = q.filter_by(is_system=True)
    # owner_system_id 过滤 (看某系统的独占模板)
    if request.args.get('owner_system_id'):
        q = q.filter_by(owner_system_id=int(request.args['owner_system_id']))
    items = q.order_by(AlarmRuleTemplate.is_system.desc(),
                       AlarmRuleTemplate.owner_system_id.asc().nullsfirst(),
                       AlarmRuleTemplate.id.asc()).all()
    return jsonify([t.to_dict() for t in items])


@bp.route('/api/alarm-rule-templates/<int:tid>', methods=['GET'])
@login_required
def get_template(tid):
    t = AlarmRuleTemplate.query.get_or_404(tid)
    return jsonify(t.to_dict(with_items=True))


@bp.route('/api/alarm-rule-templates', methods=['POST'])
@role_required('admin')
def create_template():
    data = request.get_json() or {}
    code = (data.get('code') or '').strip()
    name = (data.get('name') or '').strip()
    if not code: return jsonify({'error': '模板编号不能为空'}), 400
    if not name: return jsonify({'error': '模板名称不能为空'}), 400
    if AlarmRuleTemplate.query.filter_by(code=code).first():
        return jsonify({'error': '模板编号已存在'}), 409

    t = AlarmRuleTemplate(
        code=code, name=name,
        description=data.get('description', ''),
        is_system=False,
        owner_system_id=data.get('owner_system_id'),
        created_by=_current_uid(),
    )
    db.session.add(t)
    db.session.commit()
    return jsonify(t.to_dict(with_items=True)), 201


@bp.route('/api/alarm-rule-templates/<int:tid>', methods=['PATCH'])
@role_required('admin')
def update_template(tid):
    t = AlarmRuleTemplate.query.get_or_404(tid)
    data = request.get_json() or {}
    if 'code' in data:
        new_code = (data.get('code') or '').strip()
        if not new_code: return jsonify({'error': '模板编号不能为空'}), 400
        if new_code != t.code:
            if AlarmRuleTemplate.query.filter_by(code=new_code).first():
                return jsonify({'error': '模板编号已存在'}), 409
            t.code = new_code
    if 'name' in data:
        if not (data.get('name') or '').strip():
            return jsonify({'error': '模板名称不能为空'}), 400
        t.name = data['name'].strip()
    if 'description' in data:
        t.description = data['description']
    db.session.commit()
    return jsonify(t.to_dict())


@bp.route('/api/alarm-rule-templates/<int:tid>', methods=['DELETE'])
@role_required('admin')
def delete_template(tid):
    t = AlarmRuleTemplate.query.get_or_404(tid)
    if t.is_system:
        return jsonify({'error': '内置模板不可删除'}), 400
    # 检查是否有系统绑了它
    bound = System.query.filter_by(alarm_template_id=tid).filter(System.deleted_at.is_(None)).count()
    if bound:
        return jsonify({'error': f'有 {bound} 个系统正在使用此模板, 请先解绑再删'}), 409
    db.session.delete(t)  # items 随 CASCADE 一起删
    db.session.commit()
    return jsonify({'ok': True})


# ── 克隆 ──

@bp.route('/api/alarm-rule-templates/<int:tid>/clone', methods=['POST'])
@role_required('admin')
def clone_template(tid):
    """克隆模板。
    body: {owner_system_id?: int, name?: str, code?: str, auto_bind?: bool (默认 true 当传 owner_system_id 时)}
    - 若 owner_system_id 给出: 新模板是该系统独占版; 若 auto_bind 为 true (默认), 自动把该系统的 alarm_template_id 设为新模板
    - 若 owner_system_id 未给: 新模板是公共模板 (起名复制+副本)
    """
    src = AlarmRuleTemplate.query.get_or_404(tid)
    data = request.get_json() or {}
    owner_sid = data.get('owner_system_id')
    auto_bind = bool(data.get('auto_bind', owner_sid is not None))

    # 默认名字
    default_name = data.get('name') or (f'{src.name} (系统独占)' if owner_sid else f'{src.name} 副本')
    default_code = data.get('code') or f'{src.code}-clone-{src.id}'
    # 编号已存在则附加后缀
    base_code = default_code
    suffix = 1
    while AlarmRuleTemplate.query.filter_by(code=default_code).first():
        suffix += 1
        default_code = f'{base_code}-{suffix}'

    if owner_sid:
        sys = System.query.filter_by(id=owner_sid).filter(System.deleted_at.is_(None)).first()
        if not sys:
            return jsonify({'error': '系统不存在'}), 404

    new_tpl = AlarmRuleTemplate(
        code=default_code,
        name=default_name,
        description=src.description or '',
        is_system=False,
        owner_system_id=owner_sid,
        source_template_id=src.id,
        created_by=_current_uid(),
    )
    db.session.add(new_tpl)
    db.session.flush()

    # 复制 items
    src_items = AlarmRuleTemplateItem.query.filter_by(template_id=src.id).all()
    for it in src_items:
        db.session.add(AlarmRuleTemplateItem(
            template_id=new_tpl.id,
            device_type=it.device_type,
            product_type_id=it.product_type_id,
            alarm_code=it.alarm_code,
            level=it.level,
            threshold=it.threshold,
            notify_roles=it.notify_roles,
            enabled=it.enabled,
        ))

    if auto_bind and owner_sid:
        sys.alarm_template_id = new_tpl.id

    db.session.commit()
    return jsonify(new_tpl.to_dict(with_items=True)), 201


# G-030 (2026-05-20): G-028 重构后这些 deprecated endpoints 0 前端调用, 已删除:
#   - POST /api/alarm-rule-templates/<tid>/items (替代: bulk-upsert)
#   - PATCH /api/alarm-rule-template-items/<iid> (替代: bulk-upsert)
#   - DELETE /api/alarm-rule-template-items/<iid> (替代: /<tid>/items/<iid> DELETE)
#   - POST /api/alarm-rule-templates/<tid>/items/bulk-from-driver (替代: 自动展开)
#   - PATCH /api/systems/<sid>/alarm-template (替代: /<tid>/bind-systems)
#   - GET /api/systems/<sid>/alarm-template (替代: /<tid>/bound-systems)


# ──────────────────────────────────────────────────────────────────────────
# G-028 (2026-05-19) 重构: 大类 Tab + driver_version 二级 Tab + 自动展开告警码
# ──────────────────────────────────────────────────────────────────────────
# 设计要点 (9 个签字决策):
#   Q1 driver_alarm_codes.category 保留作驱动出厂默认 (admin 不直接编辑)
#   Q2 公共模板保留 (owner_system_id=NULL): 适用范围 = 当前项目内 active 驱动覆盖
#   Q3 跨多 system 时 Tab 取 Union
#   Q4 通知开关取消 (→ 未来通知中心独立模块)
#   Q5 历史告警码单列分组 (driver version 升级后展示)
#   Q6 bound_event_code 按驱动告警码名称模糊匹配推荐
#   Q7 Tab 维度 = device_type 大类 (信道机/近端机/远端机/对讲机/智能座充等)
#   Q8 二级 Tab = driver_version (大类下多版本时)
#   Q9 隐藏无 active driver 的大类 Tab

from app.models.driver import DriverTarget, DriverParam, DriverVersion, Driver, DriverType, DriverAlarmCode  # noqa: E402
from app.models.device import Device  # noqa: E402

# device_type slug → 中文大类名 (跟 alarm_rule_template_items.device_type 老数据一致)
_DEVICE_TYPE_SLUG_TO_CN = {
    'channel_machine':  '信道机',
    'near_end_machine': '近端机',
    'far_end_machine':  '远端机',
    'walkie_talkie':    '对讲机',
    'charging_cabinet': '智能座充',
}


def _device_type_label(slug_or_name):
    """slug/name → 中文标签 (UI 显示用)."""
    if not slug_or_name:
        return '未分类'
    s = str(slug_or_name).strip().lower()
    if s in _DEVICE_TYPE_SLUG_TO_CN:
        return _DEVICE_TYPE_SLUG_TO_CN[s]
    return slug_or_name  # 已是中文 / 未识别 slug 原样返


def _resolve_template_scope_project_ids(tpl, query_project_id):
    """获取该 template 适用项目 id 集合.

    - 关联 system: 取所有绑定该 tpl 的 system 的 project_id
    - 无关联 (公共模板): fallback 到 query_project_id (前端从 currentProject 带)
    - 都没有 → 空集合
    """
    sys_rows = System.query.filter(
        System.alarm_template_id == tpl.id,
        System.deleted_at.is_(None),
    ).all()
    if sys_rows:
        return list({s.project_id for s in sys_rows if s.project_id})
    if query_project_id:
        return [int(query_project_id)]
    return []


@bp.route('/api/alarm-rule-templates/<int:tid>/applicable-product-types', methods=['GET'])
@login_required
def applicable_product_types(tid):
    """G-028 Q7+Q8+Q9: 返回该 template 适用的大类 Tab + 每大类下 active driver_version 列表.

    Response:
      {
        "project_ids": [...],
        "groups": [
          {"device_type_slug": "channel_machine", "device_type_name": "信道机",
           "versions": [{"driver_version_id", "version", "driver_name", "applicable_models": [..]}]},
          ...
        ]
      }
    """
    tpl = AlarmRuleTemplate.query.get_or_404(tid)
    query_pid = request.args.get('project_id', type=int)
    project_ids = _resolve_template_scope_project_ids(tpl, query_pid)
    if not project_ids:
        return jsonify({'project_ids': [], 'groups': []})

    # 该模板适用的 project_ids 内 active 网关 service_account ids
    # systems → project → 该项目下的所有 system → 关联的 edge_sa (gateway)
    sys_edge_pairs = db.session.execute(text("""
        SELECT DISTINCT sa.id
          FROM systems s
          JOIN service_accounts sa ON sa.system_id = s.id
         WHERE s.project_id = ANY(:pids)
           AND s.deleted_at IS NULL
           AND sa.deleted_at IS NULL
    """).bindparams(pids=project_ids)).fetchall()
    edge_sa_ids = [r[0] for r in sys_edge_pairs]
    if not edge_sa_ids:
        return jsonify({'project_ids': project_ids, 'groups': []})

    # active driver_targets (实际部署版本)
    targets = (DriverTarget.query
               .filter(DriverTarget.edge_sa_id.in_(edge_sa_ids),
                       DriverTarget.is_active.is_(True),
                       DriverTarget.deleted_at.is_(None))
               .all())
    if not targets:
        return jsonify({'project_ids': project_ids, 'groups': []})

    # 解析 applied_version_id → driver_versions / driver / driver_type
    version_ids = list({t.applied_version_id or t.version_id for t in targets if (t.applied_version_id or t.version_id)})
    if not version_ids:
        return jsonify({'project_ids': project_ids, 'groups': []})

    versions = (db.session.query(DriverVersion, Driver, DriverType)
                .join(Driver, DriverVersion.driver_id == Driver.id)
                .join(DriverType, Driver.type_id == DriverType.id)
                .filter(DriverVersion.id.in_(version_ids),
                        DriverVersion.deleted_at.is_(None),
                        Driver.deleted_at.is_(None))
                .all())

    # 按 device_type slug 分组
    groups: dict = {}
    for ver, drv, dt in versions:
        slug = (dt.slug or '').lower()
        if slug not in groups:
            groups[slug] = {
                'device_type_slug': slug,
                'device_type_name': _device_type_label(slug) if slug in _DEVICE_TYPE_SLUG_TO_CN else dt.name,
                'versions': [],
            }
        groups[slug]['versions'].append({
            'driver_version_id': ver.id,
            'version': ver.version,
            'driver_id': drv.id,
            'driver_name': drv.name,
            'applicable_models': ver.device_models or [],
            'spring_port': ver.spring_port,
        })

    # 排序: device_type_slug 按预定义顺序 (信道机 > 近端 > 远端 > 对讲 > 智能座充 > 其他)
    _slug_order = ['channel_machine', 'near_end_machine', 'far_end_machine',
                   'walkie_talkie', 'charging_cabinet']
    def _order_key(g):
        s = g['device_type_slug']
        return (_slug_order.index(s) if s in _slug_order else 999, s)

    return jsonify({
        'project_ids': project_ids,
        'groups': sorted(groups.values(), key=_order_key),
    })


@bp.route('/api/alarm-rule-templates/<int:tid>/codes-for-version/<int:vid>', methods=['GET'])
@login_required
def codes_for_version(tid, vid):
    """G-028: 返回某 driver_version 的告警码 / 参数列表 + 该模板对此 version 已配的 items.

    Response:
      {
        "driver_version_id": ..., "version": "...", "applicable_models": [..],
        "event_codes":   [{code, name, level_default, category_default, description, item: <or null>}],
        "param_codes":   [{param_code, param_name, val_type, val_scope, unit, data_class}],
        "param_items":   [{id, alarm_code, level, category, threshold, bound_event_code}],
        "orphan_items":  [...]   # Q5: 该 template 配过但当前 version 字典里没的告警码
      }
    """
    tpl = AlarmRuleTemplate.query.get_or_404(tid)
    ver = DriverVersion.query.filter_by(id=vid).filter(DriverVersion.deleted_at.is_(None)).first_or_404()

    # 字典: event 类 (driver_alarm_codes) + 参数类 (driver_params)
    dac_rows = DriverAlarmCode.query.filter_by(driver_version_id=vid).order_by(DriverAlarmCode.code).all()
    dp_rows = DriverParam.query.filter_by(driver_version_id=vid).order_by(DriverParam.param_code).all()
    valid_event_codes = {r.code for r in dac_rows}
    valid_param_codes = {r.param_code for r in dp_rows}

    # 当前模板对该 version 的所有 items
    items = AlarmRuleTemplateItem.query.filter_by(
        template_id=tid, driver_version_id=vid,
    ).all()
    event_item_by_code = {it.alarm_code: it for it in items if (it.trigger_type or 'event') == 'event'}
    param_items_list = [it for it in items if it.trigger_type == 'parameter']

    # 标准化映射 (2026-05-22): 已映射的驱动码, default 取 alarm_codes (平台标准码) 的 level/category,
    # 让 "源头从告警规则归一到平台标准码"; 未映射仍走 driver_alarm_codes 自带值
    from app.models.alarm import AlarmCode
    std_codes_used = {dac.standard_code for dac in dac_rows if dac.standard_code}
    std_codes_map = {}
    if std_codes_used:
        for ac in AlarmCode.query.filter(AlarmCode.code.in_(std_codes_used)).all():
            std_codes_map[ac.code] = ac

    # event_codes
    event_out = []
    for dac in dac_rows:
        it = event_item_by_code.get(dac.code)
        std = std_codes_map.get(dac.standard_code) if dac.standard_code else None
        event_out.append({
            'code': dac.code,
            'name': dac.name,
            'level_default': (std.level if std else None) or dac.level,
            'category_default': (std.category if std else None) or dac.category,
            'standard_code': dac.standard_code,
            'standard_code_name': std.name if std else None,
            'description': dac.description,
            'item': it.to_dict() if it else None,
        })

    # param_codes (用于自定义参数告警下拉)
    param_out = [p.to_dict() for p in dp_rows]

    # 已配的参数告警 items
    param_items_out = [it.to_dict() for it in param_items_list]

    # orphan items: 该模板该 version 配过, 但 code 不在当前字典 (driver 版本迭代后历史残留)
    orphan_event = [it.to_dict() for it in items
                    if (it.trigger_type or 'event') == 'event' and it.alarm_code not in valid_event_codes]
    orphan_param = [it.to_dict() for it in items
                    if it.trigger_type == 'parameter' and it.alarm_code not in valid_param_codes]

    return jsonify({
        'driver_version_id': vid,
        'version': ver.version,
        'applicable_models': ver.device_models or [],
        'event_codes': event_out,
        'param_codes': param_out,
        'param_items': param_items_out,
        'orphan_event_items': orphan_event,
        'orphan_param_items': orphan_param,
    })


def _resolve_device_type_for_version(vid):
    """driver_version_id → device_type 中文标签 (用于回填 item.device_type audit 字段)."""
    row = (db.session.query(DriverType)
           .join(Driver, Driver.type_id == DriverType.id)
           .join(DriverVersion, DriverVersion.driver_id == Driver.id)
           .filter(DriverVersion.id == vid)
           .first())
    if not row:
        return None
    return _device_type_label((row.slug or '').lower())


@bp.route('/api/alarm-rule-templates/<int:tid>/items/bulk-upsert', methods=['POST'])
@role_required('admin')
def bulk_upsert_items(tid):
    """G-028: 按 driver_version 批量 upsert items (event 行内编辑 + 参数告警保存均走这).

    body: {
      "driver_version_id": int,
      "items": [{alarm_code, trigger_type, category, level, threshold, bound_event_code, notify_roles}]
    }
    服务端按 (template_id, driver_version_id, trigger_type, alarm_code) upsert.
    """
    tpl = AlarmRuleTemplate.query.get_or_404(tid)
    data = request.get_json() or {}
    vid = data.get('driver_version_id')
    items_in = data.get('items') or []
    if not vid:
        return jsonify({'error': '缺少 driver_version_id'}), 400
    if not isinstance(items_in, list):
        return jsonify({'error': 'items 必须为数组'}), 400

    ver = DriverVersion.query.filter_by(id=int(vid)).filter(DriverVersion.deleted_at.is_(None)).first()
    if not ver:
        return jsonify({'error': 'driver_version 不存在'}), 404

    dt_label = _resolve_device_type_for_version(int(vid))

    upserted = 0
    errors = []
    for raw in items_in:
        code = (raw.get('alarm_code') or '').strip()
        tt = (raw.get('trigger_type') or 'event').lower()
        if not code:
            errors.append({'item': raw, 'reason': 'alarm_code 为空'})
            continue
        if tt not in _ALLOWED_TRIGGER_TYPES:
            errors.append({'item': raw, 'reason': f'trigger_type 必须是 {_ALLOWED_TRIGGER_TYPES}'})
            continue
        level = (raw.get('level') or 'medium').lower()
        if level not in _ALLOWED_LEVELS:
            errors.append({'item': raw, 'reason': f'level 必须是 {_ALLOWED_LEVELS}'})
            continue
        category = (raw.get('category') or 'fault').lower()
        if category not in _ALLOWED_CATEGORIES:
            errors.append({'item': raw, 'reason': f'category 必须是 {_ALLOWED_CATEGORIES}'})
            continue

        existing = AlarmRuleTemplateItem.query.filter_by(
            template_id=tpl.id, driver_version_id=int(vid),
            trigger_type=tt, alarm_code=code,
        ).first()
        if existing:
            existing.level = level
            existing.category = category
            existing.threshold = raw.get('threshold')
            existing.notify_roles = raw.get('notify_roles')
            existing.bound_event_code = (raw.get('bound_event_code') or '').strip() or None
            existing.enabled = bool(raw.get('enabled', existing.enabled))
        else:
            db.session.add(AlarmRuleTemplateItem(
                template_id=tpl.id,
                driver_version_id=int(vid),
                device_type=dt_label,   # audit/legacy 回填
                product_type_id=None,   # 新数据不绑型号 (颗粒度走 driver_version)
                alarm_code=code,
                trigger_type=tt,
                level=level,
                category=category,
                threshold=raw.get('threshold'),
                notify_roles=raw.get('notify_roles'),
                bound_event_code=(raw.get('bound_event_code') or '').strip() or None,
                enabled=bool(raw.get('enabled', True)),
            ))
        upserted += 1

    db.session.commit()
    return jsonify({'upserted': upserted, 'errors': errors})


@bp.route('/api/alarm-rule-templates/<int:tid>/items/<int:iid>', methods=['DELETE'])
@role_required('admin')
def delete_item_by_id(tid, iid):
    """G-028: 按 id 删 item (重构后 UI 用这个)."""
    it = AlarmRuleTemplateItem.query.filter_by(id=iid, template_id=tid).first_or_404()
    db.session.delete(it)
    db.session.commit()
    return jsonify({'ok': True})


@bp.route('/api/alarm-rule-templates/<int:tid>/bound-systems', methods=['GET'])
@login_required
def get_bound_systems(tid):
    """G-028: 返回当前关联此模板的 system 列表."""
    AlarmRuleTemplate.query.get_or_404(tid)
    rows = System.query.filter(
        System.alarm_template_id == tid,
        System.deleted_at.is_(None),
    ).order_by(System.id).all()
    return jsonify([{
        'id': s.id,
        'name': s.name,
        'code': s.code,
        'project_id': s.project_id,
    } for s in rows])


@bp.route('/api/alarm-rule-templates/<int:tid>/bind-systems', methods=['POST'])
@role_required('admin')
def bind_systems(tid):
    """G-028: 批量设置该 template 关联的 systems (反向绑定).
    body: {system_ids: [int]}
    - 列表内的 systems 设 alarm_template_id=tid
    - 原本绑此 tid 但不在列表的 systems 解绑 (alarm_template_id=NULL)
    """
    tpl = AlarmRuleTemplate.query.get_or_404(tid)
    data = request.get_json() or {}
    sys_ids = data.get('system_ids') or []
    if not isinstance(sys_ids, list):
        return jsonify({'error': 'system_ids 必须为数组'}), 400
    sys_ids = [int(x) for x in sys_ids if x]

    # 独占模板限制: owner_system_id 非空时, 只能绑 owner_system_id
    if tpl.owner_system_id is not None:
        if any(x != tpl.owner_system_id for x in sys_ids):
            return jsonify({
                'error': f'该模板是系统 #{tpl.owner_system_id} 的独占模板, 不能绑给其它系统',
            }), 409

    # 1) 已绑此 tid 但不在新列表 → 解绑
    if sys_ids:
        db.session.execute(text("""
            UPDATE systems SET alarm_template_id = NULL
             WHERE alarm_template_id = :tid
               AND id <> ALL(:keep)
               AND deleted_at IS NULL
        """).bindparams(tid=tpl.id, keep=sys_ids))
    else:
        db.session.execute(text("""
            UPDATE systems SET alarm_template_id = NULL
             WHERE alarm_template_id = :tid AND deleted_at IS NULL
        """).bindparams(tid=tpl.id))

    # 2) 新列表内的 systems 设为绑定此 tid
    if sys_ids:
        db.session.execute(text("""
            UPDATE systems SET alarm_template_id = :tid
             WHERE id = ANY(:ids) AND deleted_at IS NULL
        """).bindparams(tid=tpl.id, ids=sys_ids))
    db.session.commit()
    return jsonify({'bound_count': len(sys_ids)})


@bp.route('/api/alarm-rule-templates/<int:tid>/suggest-bound-event', methods=['GET'])
@login_required
def suggest_bound_event(tid):
    """G-028 Q6: 给参数告警推荐 bound_event_code (按驱动告警码名称 token 模糊匹配).

    Query:
      driver_version_id: 该参数告警所在版本
      param_code: 当前参数 code (e.g. MNB_YDXXZBB)
    """
    AlarmRuleTemplate.query.get_or_404(tid)
    vid = request.args.get('driver_version_id', type=int)
    param_code = (request.args.get('param_code') or '').strip()
    if not vid or not param_code:
        return jsonify({'suggestions': []})

    # 取该参数 name (e.g. "远端机功放驻波比")
    dp = DriverParam.query.filter_by(driver_version_id=vid, param_code=param_code).first()
    if not dp:
        return jsonify({'suggestions': []})
    param_name = dp.param_name or ''

    # 取同 version 所有 event 类 driver_alarm_codes
    dacs = DriverAlarmCode.query.filter_by(driver_version_id=vid).all()
    if not dacs:
        return jsonify({'suggestions': []})

    # Token 提取: 去掉常见后缀 "告警 / 上限 / 下限 / 异常 / 超限", 取连续 2+ 字 token
    import re
    def tokens(name):
        n = name or ''
        # 去常见无关后缀
        n = re.sub(r'[告警异常超限上下]+', '', n)
        return [t for t in re.split(r'[\s/\\\-_,，、:：;()（）]+', n) if len(t) >= 2]

    p_tokens = set(tokens(param_name))
    suggestions = []
    for dac in dacs:
        d_tokens = set(tokens(dac.name))
        overlap = p_tokens & d_tokens
        if overlap:
            suggestions.append({
                'code': dac.code,
                'name': dac.name,
                'matched_tokens': sorted(overlap),
                'score': len(overlap),
            })
    suggestions.sort(key=lambda x: -x['score'])
    return jsonify({'suggestions': suggestions[:8]})
