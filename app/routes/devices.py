import json
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import verify_jwt_in_request, get_jwt
from app.extensions import db
from app.models import Device, ProductType, DeviceBinding, DeviceParamValue, Driver, DriverVersion, DriverParam, DriverAlarmCode, CachedRejectedAttempt, DriverTarget, ServiceAccount
from app.utils.auth import login_required, role_required
from app.utils.comm_log_hook import log_edge_inbound
from app.utils.data_scope import apply_project_scope
from sqlalchemy import and_, or_

bp = Blueprint('devices', __name__)

# Sprint H.5: 设备类型枚举 (前后端共识)
# H.7+: type 枚举校验取消 — 前端必选已约束来源, 产品库扩展不再受死名单限制
def _validate_device_type(t):
    return None


# Phase 6 / H.7: indoor_pos 写入校验
# scale 标定仅影响地图显示, 不阻止坐标保存 (用户可先填坐标, 楼层标定后生效)
def _validate_indoor_floor(floor_id, indoor):
    if not indoor:
        return None
    if not floor_id:
        return ('indoor_pos requires floor_id', 400)
    from app.models.area import Floor
    floor = Floor.query.filter_by(id=floor_id).filter(Floor.deleted_at.is_(None)).first()
    if not floor:
        return (f'Floor {floor_id} not found', 404)
    return None


# Sprint A.4: capability-driven 字段动态校验
# 根据 product_type.capabilities 推导设备字段必填/拒绝规则
def _validate_device_by_capabilities(data, current_device=None):
    from app.models.device import ProductType
    """根据 product_type.capabilities 校验设备字段.
    返回 (error_msg, status_code) 或 None.

    规则:
      has 'mobile_position'  -> indoor_pos_x/y 必须空 (移动设备走轨迹)
      has 'fixed_position' + floor_id -> indoor_pos_x/y 必须有
      has 'ble_locator'      -> major + minor 必填
      has 'driver_managed' (新建路径) -> device_code 必传 (转正流程已下发)
    """
    pt_id = data.get('product_type_id') if data else None
    if not pt_id and current_device:
        pt_id = current_device.device_type_id
    if not pt_id:
        return None  # 没产品型号信息, 跳过校验 (兼容老数据)

    pt = ProductType.query.filter_by(id=pt_id).filter(
        ProductType.deleted_at.is_(None)).first()
    if not pt:
        return None  # 产品型号不存在, 上层会另行处理
    caps = pt.capabilities or []

    # 取当前/新值 (兼容 PUT 部分字段更新)
    def _get(key, fallback_attr=None):
        if data and key in data:
            return data[key]
        if current_device and fallback_attr:
            return getattr(current_device, fallback_attr, None)
        return None

    indoor = _get('indoorPos')
    indoor_x = indoor[0] if indoor and isinstance(indoor, list) else (
        _get(None, 'indoor_pos_x') if current_device else None)
    indoor_y = indoor[1] if indoor and isinstance(indoor, list) else (
        _get(None, 'indoor_pos_y') if current_device else None)
    floor_id = _get('floor_id', 'floor_id')
    major = _get('major', 'major')
    minor = _get('minor', 'minor')

    # 规则 1: mobile_position -> indoor_pos 必须空
    if 'mobile_position' in caps:
        if indoor_x is not None or indoor_y is not None:
            return (f'设备能力为移动定位 (mobile_position), 不能填写室内固定位置 indoor_pos. '
                    f'对讲机等设备的位置由蓝牙 SDK 实时计算', 400)

    # 规则 2 (移除): fixed_position 设备允许 floor_id 单独存在 (待标定状态),
    # indoor_pos 由楼层标定页后续拖拽设置 — 与前端 DeviceDrawer 渐进流程对齐.
    # 正向约束 (indoor_pos 必填 floor_id) 由 _validate_indoor_floor 已做.

    # 规则 3: ble_locator -> major + minor 必填
    if 'ble_locator' in caps:
        if major is None or minor is None:
            return (f'设备能力为蓝牙定位信标 (ble_locator), 必须填写 major + minor', 400)
        # major/minor 范围检查
        try:
            if not (0 <= int(major) <= 65535) or not (0 <= int(minor) <= 65535):
                return ('major / minor 必须为 [0, 65535] 整数', 400)
        except (TypeError, ValueError):
            return ('major / minor 必须为整数', 400)

    return None


# ── Devices ──────────────────────────────────────────────────────────

@bp.route('/api/devices', methods=['GET'])
def list_devices():
    # Optional JWT: edge_gateway tokens get auto-scoped to their project_id
    # and receive soft-deleted rows when ?since= is used (so they can prune).
    verify_jwt_in_request(optional=True)
    claims = get_jwt() or {}
    is_edge = claims.get('role') == 'edge_gateway' and claims.get('type') == 'service_account'

    since = request.args.get('since')  # ISO-8601; edges use this for incremental sync

    q = Device.query
    if since and is_edge:
        # Edge incremental pull: include soft-deleted rows so edge can mirror deletes.
        try:
            since_dt = datetime.fromisoformat(since)
        except ValueError:
            return jsonify({'error': 'invalid since timestamp'}), 400
        q = q.filter(or_(Device.updated_at > since_dt, Device.deleted_at > since_dt))
    else:
        q = q.filter(Device.deleted_at.is_(None))

    if is_edge:
        # Ignore client-supplied project_id — edge sees only its own project.
        if claims.get('project_id') is None:
            return jsonify({'error': 'edge service account missing project_id'}), 403
        q = q.filter(Device.project_id == claims['project_id'])

        # G-017 Q1: 按该网关装的驱动版本 device_models (产品型号声明) 过滤
        # device_models 是 admin 上传驱动时填的, 跟 ProductType.name/.model 字面匹配
        # 比 driver_types.slug 中英文不一致那条路靠谱
        try:
            sa_id = int(claims.get('sub'))
        except (TypeError, ValueError):
            sa_id = None
        if sa_id is None:
            return jsonify({'error': 'edge service account missing sub'}), 403

        edge_models = set()
        active_targets = DriverTarget.query.filter(
            DriverTarget.edge_sa_id == sa_id,
            DriverTarget.is_active.is_(True),
        ).all()
        for t in active_targets:
            ver_id = t.applied_version_id or t.version_id
            if not ver_id:
                continue
            dv = db.session.get(DriverVersion, ver_id)
            if dv and dv.device_models:
                edge_models.update(dv.device_models)

        if not edge_models:
            # 没装任何驱动 = 没设备业务
            return jsonify([])

        matched_pt_ids = [
            row[0] for row in db.session.query(ProductType.id).filter(
                ProductType.deleted_at.is_(None),
                or_(ProductType.name.in_(edge_models),
                    ProductType.model.in_(edge_models)),
            ).all()
        ]
        if not matched_pt_ids:
            return jsonify([])
        # 注: Device 模型字段名是 device_type_id (DB 列名), API 输出别名 product_type_id
        q = q.filter(Device.device_type_id.in_(matched_pt_ids))
    else:
        if request.args.get('project_id'):
            q = q.filter_by(project_id=int(request.args['project_id']))
        q = apply_project_scope(q, Device.project_id)
        # DDP-S2: 非 edge_gateway 路径下沉到 device_facade.list_devices
        # 上面 q.filter(Device.deleted_at IS NULL + project_id) 已做, 但 facade 内部
        # 重做一遍这些过滤更内聚, 不在 route 层兜底.
        from app.services import device_facade
        items = device_facade.list_devices(
            project_id=request.args.get('project_id', type=int),
            view_mode=request.args.get('view_mode', device_facade.VIEW_USER),
            system_id=request.args.get('system_id', type=int),
            gateway_id=request.args.get('gateway_id', type=int),
            area_id=request.args.get('area_id', type=int),
            device_type=request.args.get('type'),
            status=request.args.get('status'),
            source=request.args.get('source'),
            capability=request.args.get('capability'),
        )
        return jsonify(items)

    # ── edge_gateway 分支 (is_edge=True) 用 q 走原有 serialize 路径 ──
    if request.args.get('system_id'):
        q = q.filter_by(system_id=int(request.args['system_id']))
    if request.args.get('gateway_id'):
        q = q.filter_by(gateway_id=int(request.args['gateway_id']))
    if request.args.get('area_id'):
        q = q.filter_by(area_id=int(request.args['area_id']))
    if request.args.get('type'):
        q = q.filter_by(device_type=request.args['type'])
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])
    src = request.args.get('source')
    if src:
        q = q.filter_by(source=src)
    items = [d.to_dict() for d in q.all()]
    cap = request.args.get('capability')
    if cap:
        pt_caps = {pt.id: (pt.capabilities or []) for pt in
                   ProductType.query.filter(ProductType.deleted_at.is_(None)).all()}
        items = [d for d in items
                 if cap in pt_caps.get(d.get('product_type_id'), [])]
    return jsonify(items)


# G-026 #3 refine: 抽屉"设备信息"tab refresh-device 用此单设备接口 (避免重拉整表)
# Shape 跟 GET /api/devices 列表中每条 row 完全一致 (d.to_dict()).
@bp.route('/api/devices/<int:did>', methods=['GET'])
@login_required
def get_device(did):
    # DDP-S2: 下沉到 device_facade.device_detail
    from app.services import device_facade
    detail = device_facade.device_detail(
        did,
        view_mode=request.args.get('view_mode', device_facade.VIEW_USER),
    )
    if detail is None:
        return jsonify({'error': 'device not found'}), 404
    return jsonify(detail)


@bp.route('/api/devices/positionable', methods=['GET'])
def list_positionable_devices():
    """应落图设备 = product_type.positionable=true 的全部设备.

    Query 参数:
      floor_id        指定楼层 (None=全部)
      floor_id=null   filter floor_id IS NULL (未分配楼层)
      project_id      项目过滤
      area_id         区域过滤
      device_type     设备类型 (DeviceTypeDict.code)
      status          calibration_status: untagged|indoor|outdoor|both
      keyword         模糊搜索 name / location_desc
    """
    from app.models.device import ProductType
    from app.utils.data_scope import apply_project_scope

    # JOIN ProductType, 过滤 capabilities 包含 'fixed_position'
    # (产品能力字段已经表达"落图", 不需要再单独勾 positionable)
    q = Device.query.join(
        ProductType, Device.device_type_id == ProductType.id
    ).filter(
        Device.deleted_at.is_(None),
        ProductType.deleted_at.is_(None),
    )
    q = apply_project_scope(q, Device.project_id)

    # floor_id 过滤
    floor_arg = request.args.get('floor_id')
    if floor_arg == 'null':
        q = q.filter(Device.floor_id.is_(None))
    elif floor_arg:
        try:
            q = q.filter(Device.floor_id == int(floor_arg))
        except ValueError:
            pass

    if request.args.get('project_id'):
        q = q.filter(Device.project_id == int(request.args['project_id']))
    if request.args.get('area_id'):
        q = q.filter(Device.area_id == int(request.args['area_id']))
    if request.args.get('device_type'):
        q = q.filter(Device.device_type == request.args['device_type'])
    # Sprint 2.4: location_mode 过滤
    if request.args.get('mode'):
        q = q.filter(Device.location_mode == request.args['mode'])

    # Pre-load ProductType map (避免 d.product_type relationship 缺失)
    pt_ids = list({d.device_type_id for d in q.all() if d.device_type_id})
    pt_map = {pt.id: pt for pt in ProductType.query.filter(
        ProductType.id.in_(pt_ids) if pt_ids else False,
        ProductType.deleted_at.is_(None)
    ).all()} if pt_ids else {}

    # 预加载 Project / Floor / Area name (用于列表展示)
    from app.models import Project, Floor, Area
    project_ids = list({d.project_id for d in q.all() if d.project_id})
    floor_ids = list({d.floor_id for d in q.all() if d.floor_id})
    project_map = {p.id: p.name for p in Project.query.filter(
        Project.id.in_(project_ids) if project_ids else False,
        Project.deleted_at.is_(None)
    ).all()} if project_ids else {}
    floors_obj = {f.id: f for f in Floor.query.filter(
        Floor.id.in_(floor_ids) if floor_ids else False,
        Floor.deleted_at.is_(None)
    ).all()} if floor_ids else {}
    # 通过 floor 反查 area name (因为 device.area_id 可能为空, 楼层归属反推区域)
    area_ids_via_floor = list({f.area_id for f in floors_obj.values() if f.area_id})
    direct_area_ids = list({d.area_id for d in q.all() if d.area_id})
    all_area_ids = list(set(area_ids_via_floor + direct_area_ids))
    area_map = {a.id: a.name for a in Area.query.filter(
        Area.id.in_(all_area_ids) if all_area_ids else False,
        Area.deleted_at.is_(None)
    ).all()} if all_area_ids else {}

    items = []
    for d in q.all():
        pt = pt_map.get(d.device_type_id)
        if not pt:
            continue
        caps = pt.capabilities or []
        if 'fixed_position' not in caps:
            continue

        info = d.to_dict()
        # 派生 calibration_status
        has_indoor = d.floor_id is not None and d.indoor_pos_x is not None and d.indoor_pos_y is not None
        has_outdoor = d.position_lng is not None and d.position_lat is not None
        if has_indoor and has_outdoor:
            cs = 'both'
        elif has_indoor:
            cs = 'indoor'
        elif has_outdoor:
            cs = 'outdoor'
        else:
            cs = 'untagged'
        info['calibration_status'] = cs

        # 派生 device_category: 优先 icon_asset.category.sub_category, 否则用 product_type.device_category
        if pt.icon_asset:
            info['icon_asset'] = pt.icon_asset.to_dict()
            if pt.icon_asset.category:
                info['device_category'] = pt.icon_asset.category.sub_category
            else:
                info['device_category'] = pt.device_category
        else:
            info['icon_asset'] = None
            info['device_category'] = pt.device_category
        info['display_color'] = pt.display_color

        # 列表展示用的 name 字段 (替代 ID)
        info['project_name'] = project_map.get(d.project_id) or ''
        floor_obj = floors_obj.get(d.floor_id)
        info['floor_name'] = floor_obj.name if floor_obj else ''
        # area_name 优先用 device.area_id, 否则通过 floor 反查
        derived_area_id = d.area_id or (floor_obj.area_id if floor_obj else None)
        info['area_name'] = area_map.get(derived_area_id) or '' if derived_area_id else ''
        info['derived_area_id'] = derived_area_id
        items.append(info)

    # 状态后过滤 (calibration_status)
    status = request.args.get('status')
    if status:
        items = [it for it in items if it.get('calibration_status') == status]

    # keyword 模糊搜索
    kw = request.args.get('keyword', '').strip().lower()
    if kw:
        items = [it for it in items if
                 kw in (it.get('name') or '').lower() or
                 kw in (it.get('location_desc') or '').lower()]

    return jsonify({'items': items, 'total': len(items)})


@bp.route('/api/devices/positionable/stats', methods=['GET'])
def positionable_stats():
    """应/已/未/标定率统计 (含按项目下钻)"""
    from app.models.device import ProductType
    from app.utils.data_scope import apply_project_scope

    q = Device.query.join(
        ProductType, Device.device_type_id == ProductType.id
    ).filter(
        Device.deleted_at.is_(None),
        ProductType.deleted_at.is_(None),
    )
    q = apply_project_scope(q, Device.project_id)

    total = 0
    tagged = 0
    indoor_only = 0
    outdoor_only = 0
    both = 0
    by_project = {}

    pt_ids2 = list({d.device_type_id for d in q.all() if d.device_type_id})
    pt_map2 = {pt.id: pt for pt in ProductType.query.filter(
        ProductType.id.in_(pt_ids2) if pt_ids2 else False,
        ProductType.deleted_at.is_(None)
    ).all()} if pt_ids2 else {}

    for d in q.all():
        pt = pt_map2.get(d.device_type_id)
        if not pt or 'fixed_position' not in (pt.capabilities or []):
            continue
        total += 1
        has_indoor = d.floor_id is not None and d.indoor_pos_x is not None and d.indoor_pos_y is not None
        has_outdoor = d.position_lng is not None and d.position_lat is not None
        if has_indoor and has_outdoor:
            both += 1
            tagged += 1
        elif has_indoor:
            indoor_only += 1
            tagged += 1
        elif has_outdoor:
            outdoor_only += 1
            tagged += 1

        # 按项目分组统计
        pid = d.project_id
        if pid:
            if pid not in by_project:
                by_project[pid] = {'project_id': pid, 'total': 0, 'tagged': 0}
            by_project[pid]['total'] += 1
            if has_indoor or has_outdoor:
                by_project[pid]['tagged'] += 1

    untagged = total - tagged
    rate = round(tagged / total, 4) if total > 0 else 0.0

    # 项目名补全
    if by_project:
        from app.models import Project
        proj_ids = list(by_project.keys())
        projects = {p.id: p.name for p in Project.query.filter(
            Project.id.in_(proj_ids)
        ).filter(Project.deleted_at.is_(None)).all()}
        for pid, stat in by_project.items():
            stat['name'] = projects.get(pid, f'项目#{pid}')
            stat['rate'] = round(stat['tagged'] / stat['total'], 4) if stat['total'] > 0 else 0.0

    return jsonify({
        'total': total,
        'tagged': tagged,
        'untagged': untagged,
        'indoor_only': indoor_only,
        'outdoor_only': outdoor_only,
        'both': both,
        'rate': rate,
        'by_project': sorted(by_project.values(), key=lambda x: -x.get('rate', 0)),
    })


from app.models.device_op_log import DeviceOpLog


def _current_user_label():
    try:
        from flask_jwt_extended import get_jwt_identity, get_jwt
        uid = get_jwt_identity()
        claims = get_jwt() or {}
        if claims.get('role') == 'edge_gateway':
            return 'edge_gateway'
        if not uid:
            return 'anonymous'
        # I1-A: 查 User 表拿 realname/account, 不再写 user:{id}
        try:
            from app.models.user import User
            u = User.query.get(int(uid))
            if u:
                return (u.realname or '').strip() or u.account or f'user:{uid}'
        except Exception:
            pass
        return f'user:{uid}'
    except Exception:
        return 'system'


def _log_op(project_id, device, action, result, detail=None, operator=None):
    try:
        log = DeviceOpLog(
            project_id=project_id,
            device_id=device.id if device else None,
            device_alias=(device.name if device else None),
            device_ip=(device.device_ip if device else None),
            action=action,
            result=result,
            detail=detail,
            operator=operator or _current_user_label(),
        )
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()


LEGACY_DEVICE_FIELDS = (
    'parent_id', 'sn', 'device_code', 'device_ip', 'device_port',
    'device_channel_id', 'address', 'location_index', 'location_image',
    'is_online', 'active_time', 'remark', 'tag', 'sort_order',
    'project_id', 'system_id', 'zone_id', 'alarm_type_config',
    'cabinet_no', 'cabinet_sub_no', 'cradle_charger_type',
    # Sprint B.2: BLE 信标 + 对讲机 MAC
    'major', 'minor', 'tx_power', 'mac_address', 'ble_uuid',
    # 对讲机 Radio ID + 信道机 Repeater ID
    'talkie_id', 'repeater_id',
    # Sprint 0: gateway_id + cross-system fields (overview module)
    'gateway_id', 'is_cross_system', 'cross_system_ids',
)


@bp.route('/api/devices', methods=['POST'])
@role_required('admin', 'service', 'edge_gateway')
def create_device():
    data = request.get_json() or {}
    for req in ('name', 'type'):
        if not data.get(req):
            return jsonify({'error': f'{req} required'}), 400
    # Q2 hotfix: product_type_id 必填 (后端兜底, 防前端绕过)
    if not data.get('product_type_id'):
        return jsonify({'error': 'product_type_id required', 'message': '请选择产品型号'}), 400
    # Sprint 2.4: 位置归属互斥 — 默认 indoor, indoor 清 GPS / outdoor 清 floor+indoor_pos
    loc_mode = data.get('location_mode') or 'indoor'
    data['location_mode'] = loc_mode
    if loc_mode == 'indoor':
        data['position_lng'] = None
        data['position_lat'] = None
        if 'pos' in data:
            data['pos'] = [None, None]
    elif loc_mode == 'outdoor':
        data['floor_id'] = None
        data['area_id'] = None
        data['indoorPos'] = None
    pos = data.get('pos', [None, None])
    indoor = data.get('indoorPos')
    err = _validate_indoor_floor(data.get('floor_id'), indoor)
    if err:
        return jsonify({'error': err[0]}), err[1]
    # Sprint A.4: capability-driven 字段校验
    err = _validate_device_by_capabilities(data)
    if err:
        return jsonify({'error': err[0]}), err[1]
    # Sprint H.5: 类型枚举校验
    err = _validate_device_type(data.get('type'))
    if err:
        return jsonify({'error': err[0]}), err[1]
    # API key → DB column aliases: the frontend still sends 'icon',
    # 'location_desc', 'product_type_id' but the DB columns are renamed.
    # Sprint C.1: edge_gateway 创建的设备默认归到 edge_pending 队列, 等用户转正
    from flask import g
    default_source = 'manual_managed'
    if getattr(g, 'role', None) == 'edge_gateway':
        default_source = 'edge_pending'
    src = data.get('source') or default_source

    # Sprint H.1: device_code 平台自动生成 (32 位 uuid hex), 作为设备工号
    # 设备硬件不发 device_code, 网关靠 device_ip 命中后回填这个工号
    if not data.get('device_code'):
        import uuid
        data['device_code'] = uuid.uuid4().hex

    # Sprint H.7+: 项目内别名查重 (主动探测) — name 即设备别名
    proj_id_pre = data.get('project_id')
    alias_pre = (data.get('name') or '').strip()
    if proj_id_pre and alias_pre:
        dup_alias = Device.query.filter(
            Device.project_id == proj_id_pre,
            Device.name == alias_pre,
            Device.deleted_at.is_(None),
        ).first()
        if dup_alias:
            return jsonify({
                'error': 'alias_conflict',
                'message': f'该项目下已存在同名设备别名「{alias_pre}」',
                'conflict_device': {'id': dup_alias.id, 'name': dup_alias.name},
            }), 409

    # Sprint H.7: 恢复语义 — 同 (project_id, device_ip) 软删除记录存在时直接恢复
    # 保持 device_id 不变, 告警/录音/绑定等关联数据自然延续, 用户无感知断层
    proj_id = data.get('project_id')
    dev_ip  = (data.get('device_ip') or '').strip() or None
    existing = None
    if proj_id and dev_ip:
        # device_type 必须一致, 防止跨类型误恢复
        existing = Device.query.filter_by(
            project_id=proj_id, device_ip=dev_ip, device_type=data.get('type')
        ).filter(Device.deleted_at.isnot(None)).first()

    if existing:
        existing.deleted_at    = None
        existing.name          = data['name']
        existing.device_type   = data['type']
        existing.status        = data.get('status', 'offline')
        existing.device_image  = data.get('icon', existing.device_image or 'radio')
        existing.location      = data.get('location_desc')
        existing.area_id       = data.get('area_id')
        existing.floor_id      = data.get('floor_id')
        existing.indoor_pos_x  = indoor[0] if indoor else None
        existing.indoor_pos_y  = indoor[1] if indoor else None
        existing.device_type_id = data.get('product_type_id')
        existing.source        = src
        existing.location_mode = data.get('location_mode')
        for key in LEGACY_DEVICE_FIELDS:
            if key in data:
                setattr(existing, key, data[key])
        db.session.commit()
        _log_op(existing.project_id, existing, 'restore', 'success', detail='软删除记录恢复')
        return jsonify(existing.to_dict()), 200

    d = Device(
        name=data['name'],
        device_type=data['type'],
        status=data.get('status', 'offline'),
        device_image=data.get('icon', 'radio'),
        location=data.get('location_desc'),
        position_lng=pos[0], position_lat=pos[1],
        area_id=data.get('area_id'),
        floor_id=data.get('floor_id'),
        indoor_pos_x=indoor[0] if indoor else None,
        indoor_pos_y=indoor[1] if indoor else None,
        device_type_id=data.get('product_type_id'),
        source=src,
        location_mode=data.get('location_mode'),
    )
    for key in LEGACY_DEVICE_FIELDS:
        if key in data:
            setattr(d, key, data[key])
    db.session.add(d)
    try:
        db.session.commit()
    except __import__('sqlalchemy').exc.IntegrityError as e:
        db.session.rollback()
        msg = str(getattr(e, 'orig', e))
        if 'uq_proj_alias' in msg:
            return jsonify({'error': f'该项目下已存在同名设备别名「{data.get("name")}」, 请改用其它别名'}), 409
        if 'uq_proj_ip' in msg or 'device_ip' in msg.lower():
            return jsonify({'error': '该项目下此 IP 已存在, 请改用其它 IP'}), 409
        return jsonify({'error': 'integrity error: ' + msg}), 409
    _log_op(d.project_id, d, 'create', 'success')
    return jsonify(d.to_dict()), 201


@bp.route('/api/devices/<int:did>', methods=['PUT'])
@role_required('admin', 'service', 'edge_gateway')
def update_device(did):
    d = Device.query.filter_by(id=did).filter(Device.deleted_at.is_(None)).first_or_404()
    data = request.get_json()
    if 'name' in data:
        d.name = data['name']
    if 'status' in data:
        d.status = data['status']
    if 'icon' in data:                   # API 'icon' → DB device_image
        d.device_image = data['icon']
    if 'location_desc' in data:          # API 'location_desc' → DB location
        d.location = data['location_desc']
    # Sprint 2.4: location_mode 切换 — 互斥清反向字段
    if 'location_mode' in data:
        new_mode = data['location_mode']
        d.location_mode = new_mode
        if new_mode == 'indoor':
            d.position_lng = None
            d.position_lat = None
        elif new_mode == 'outdoor':
            d.floor_id = None
            d.area_id = None
            d.indoor_pos_x = None
            d.indoor_pos_y = None
    # I2: floor_id 变更时如果没显式传 area_id, 自动从 floor 反推
    if 'floor_id' in data and 'area_id' not in data:
        try:
            from app.models.area import Floor
            fid = data.get('floor_id')
            if fid is None:
                d.area_id = None
            else:
                _f = Floor.query.get(int(fid))
                if _f and _f.area_id:
                    d.area_id = _f.area_id
        except Exception:
            pass
    if 'type' in data:
        err = _validate_device_type(data['type'])
        if err:
            return jsonify({'error': err[0]}), err[1]
        d.device_type = data['type']
    if 'pos' in data:
        d.position_lng, d.position_lat = data['pos']
    if 'area_id' in data:
        d.area_id = data['area_id']
    if 'floor_id' in data:
        d.floor_id = data['floor_id']
    # Sprint A.4: capability-driven 整体校验 (PUT)
    cap_err = _validate_device_by_capabilities(data, current_device=d)
    if cap_err:
        return jsonify({'error': cap_err[0]}), cap_err[1]
    if 'indoorPos' in data:
        err = _validate_indoor_floor(data.get('floor_id', d.floor_id), data['indoorPos'])
        if err:
            return jsonify({'error': err[0]}), err[1]
        ip = data['indoorPos']
        d.indoor_pos_x = ip[0] if ip else None
        d.indoor_pos_y = ip[1] if ip else None
    if 'product_type_id' in data:        # API 'product_type_id' → DB device_type_id
        d.device_type_id = data['product_type_id']
    # 别名 (name) 修改前置探测 — 项目内不能重名
    new_alias = (data.get('name') or '').strip() if 'name' in data else None
    if new_alias and new_alias != d.name:
        dup_a = Device.query.filter(
            Device.project_id == d.project_id,
            Device.name == new_alias,
            Device.deleted_at.is_(None),
            Device.id != did,
        ).first()
        if dup_a:
            return jsonify({
                'error': 'alias_conflict',
                'message': f'该项目下已存在同名设备别名「{new_alias}」',
                'conflict_device': {'id': dup_a.id, 'name': dup_a.name},
            }), 409

    # IP 互换前置探测
    new_ip = (data.get('device_ip') or '').strip() or None
    if new_ip and new_ip != d.device_ip:
        conflict = Device.query.filter(
            Device.project_id == d.project_id,
            Device.device_ip == new_ip,
            Device.deleted_at.is_(None),
            Device.id != did,
        ).first()
        if conflict:
            return jsonify({
                'error': 'ip_conflict',
                'message': f'IP {new_ip} 已被设备「{conflict.name}」使用',
                'conflict_device': {'id': conflict.id, 'name': conflict.name},
            }), 409

    for key in LEGACY_DEVICE_FIELDS:
        if key in data:
            setattr(d, key, data[key])
    try:
        db.session.commit()
    except __import__('sqlalchemy').exc.IntegrityError as e:
        db.session.rollback()
        msg = str(getattr(e, 'orig', e))
        if 'uq_proj_alias' in msg:
            return jsonify({'error': '该项目下已存在同名设备别名'}), 409
        if 'uq_proj_ip' in msg or 'device_ip' in msg.lower():
            return jsonify({'error': '该项目下此 IP 已存在'}), 409
        return jsonify({'error': '操作失败: ' + msg}), 409
    _log_op(d.project_id, d, 'update', 'success')
    return jsonify(d.to_dict())


# === Sprint H.7: IP 原子互换 ===
@bp.route('/api/devices/swap-ips', methods=['POST'])
@role_required('admin', 'service')
def swap_device_ips():
    data = request.get_json() or {}
    id_a = data.get('device_a_id')
    id_b = data.get('device_b_id')
    if not id_a or not id_b or id_a == id_b:
        return jsonify({'error': 'device_a_id 和 device_b_id 必须不同且不为空'}), 400
    dev_a = Device.query.filter_by(id=id_a).filter(Device.deleted_at.is_(None)).first()
    dev_b = Device.query.filter_by(id=id_b).filter(Device.deleted_at.is_(None)).first()
    if not dev_a or not dev_b:
        return jsonify({'error': '设备不存在或已删除'}), 404
    old_a, old_b = dev_a.device_ip, dev_b.device_ip
    dev_a.device_ip = None
    db.session.flush()
    dev_b.device_ip = old_a
    db.session.flush()
    dev_a.device_ip = old_b
    db.session.commit()
    return jsonify({'device_a': dev_a.to_dict(), 'device_b': dev_b.to_dict()})


# === G-017: 陌生设备访问 mirror 表读写 + 按 sa_id 透传边缘 ===
# 改造前 (Sprint H.4): 5 个 proxy 实时 ProxyCall GATEWAY_BASE_URL 单一网关
# 改造后: 读写平台 cached_rejected_attempts mirror 表, 修改类操作"先写本地 + 异步透传边缘"
# 透传时按 mirror 的 edge_sa_id 查 service_account.last_used_ip 拼 URL (多网关支持)
import os as _os
import requests as _requests


# G-024 Fix C + G-026: 平台 → 边缘 → driver 同步配置下发, 含审计日志
@bp.route('/api/devices/<int:did>/params', methods=['PATCH'])
@role_required('admin', 'service')
def patch_device_params(did):
    """同步下发参数到设备 (经边缘网关 driver).

    Body: {"params": [{"paramCode": "V_ZBBGJMX", "paramValue": "25"}, ...]}
    Return: {success, errorMsg, data, results} — results 为每条 paramCode 的 sent 状态.

    G-026: 落 DeviceOpLog action=param_write, detail 含 paramCode/old/new/sent + errorMsg
    """
    d = Device.query.filter_by(id=did).filter(Device.deleted_at.is_(None)).first_or_404()
    if not d.gateway_id:
        return jsonify({'success': False,
                        'errorMsg': 'device not bound to any gateway'}), 400
    body = request.get_json(silent=True) or {}
    params = body.get('params') or []
    if not isinstance(params, list) or not params:
        return jsonify({'success': False,
                        'errorMsg': 'params must be non-empty array'}), 400

    sa = ServiceAccount.query.filter_by(id=d.gateway_id, deleted_at=None).first()
    if not sa or not sa.last_used_ip:
        payload = {'success': False, 'errorMsg': 'gateway offline'}
        _log_param_write(d, params, payload)
        # G-026: 业务错统一 200 + success=false, 让前端走 then 分支, 不依赖 HTTP status
        return jsonify(payload), 200

    edge_port = _os.getenv('EDGE_API_PORT', '5000')
    host = sa.last_used_ip
    if host.startswith('172.') or host == '127.0.0.1':
        host = 'host.docker.internal'
    url = (f'http://{host}:{edge_port}/api/admin/devices/by-code/'
           f'{d.device_code}/write-params')
    try:
        r = _requests.post(url, json={'params': params}, timeout=15)
        try:
            payload = r.json()
        except ValueError:
            payload = {'success': False, 'errorMsg': f'edge bad response: {r.text[:200]}'}
        _log_param_write(d, params, payload)
        return jsonify(payload), 200
    except _requests.RequestException as e:
        payload = {'success': False, 'errorMsg': f'edge unreachable: {e}'}
        _log_param_write(d, params, payload)
        return jsonify(payload), 200


def _log_param_write(device, params, payload):
    """G-026: 落参数下发审计. detail 含每条 paramCode/old_value/new_value/sent + errorMsg."""
    try:
        # 旧值: 查 device_param_value (避免 N+1, 一次性查所有 paramCode)
        old_map = {}
        codes = [str(p.get('paramCode') or '') for p in params if p.get('paramCode')]
        if codes:
            from app.models.device_param_value import DeviceParamValue
            for pv in DeviceParamValue.query.filter_by(device_id=device.id).filter(
                    DeviceParamValue.param_code.in_(codes)).all():
                old_map[pv.param_code] = pv.value
        results_by_code = {}
        for r in (payload.get('results') or []):
            results_by_code[r.get('paramCode')] = r
        # 按 paramCode 落一条 detail JSON
        items = []
        for p in params:
            code = str(p.get('paramCode') or '')
            new_v = p.get('paramValue')
            r = results_by_code.get(code) or {}
            items.append({
                'paramCode': code,
                'old_value': old_map.get(code),
                'new_value': str(new_v) if new_v is not None else None,
                'sent': bool(r.get('sent', payload.get('success', False))),
                'errorMsg': r.get('errorMsg') or (payload.get('errorMsg') if not payload.get('success') else None),
            })
        result_tag = 'success' if payload.get('success') else 'failed'
        detail = json.dumps({'items': items,
                             'overall_error': payload.get('errorMsg')},
                            ensure_ascii=False)
        _log_op(device.project_id, device, 'param_write', result_tag, detail=detail)
    except Exception as e:
        current_app.logger.warning('param_write audit log failed: %s', e)


def _passthrough_to_edge(sa_id: int, method: str, sub_path: str, json_body=None):
    """异步透传给指定网关 (不阻塞前端响应)。失败下次边缘 push 会用真实状态覆盖 mirror。"""
    sa = ServiceAccount.query.filter_by(id=sa_id, deleted_at=None).first()
    if not sa or not sa.last_used_ip:
        current_app.logger.debug('passthrough skipped: sa=%s no last_used_ip', sa_id)
        return
    edge_port = _os.getenv('EDGE_API_PORT', '5000')
    host = sa.last_used_ip
    if host.startswith('172.') or host == '127.0.0.1':
        host = 'host.docker.internal'
    url = f'http://{host}:{edge_port}/api/admin/rejected-attempts{sub_path}'
    try:
        if method == 'PATCH':
            _requests.patch(url, json=json_body, timeout=5)
        elif method == 'POST':
            _requests.post(url, json=json_body, timeout=5)
        elif method == 'DELETE':
            _requests.delete(url, timeout=5)
    except _requests.RequestException as e:
        # 透传失败不阻塞 — 下次边缘 push 会以真实 status 覆盖 mirror
        current_app.logger.debug('passthrough %s failed: %s', url, e)


@bp.route('/api/edge-rejected-attempts', methods=['GET'])
@role_required('admin', 'service')
def list_cached_rejected_attempts():
    """读 mirror 表 — 不再 ProxyCall 边缘。

    Query:
      status: pending(默认) / promoted / blocked / all
      sa_id:  可选 - 按指定网关过滤
      limit:  默认 500, 上限 2000
    """
    q = CachedRejectedAttempt.query
    status = request.args.get('status', 'pending')
    if status and status != 'all':
        q = q.filter_by(status=status)
    if request.args.get('sa_id'):
        try:
            q = q.filter_by(edge_sa_id=int(request.args['sa_id']))
        except ValueError:
            pass
    try:
        limit = max(1, min(int(request.args.get('limit', 500)), 2000))
    except (TypeError, ValueError):
        limit = 500
    rows = q.order_by(CachedRejectedAttempt.last_attempt_at.desc().nullslast()).limit(limit).all()
    return jsonify([r.to_dict() for r in rows])


@bp.route('/api/edge-rejected-attempts/<int:rid>/viewed', methods=['PATCH'])
@role_required('admin', 'service')
def patch_rejected_viewed(rid):
    """写 mirror viewed_at + 异步透传边缘 (按 mirror 的 edge_attempt_id 调边缘)。"""
    cached = CachedRejectedAttempt.query.get_or_404(rid)
    cached.viewed_at = datetime.now(timezone.utc)
    db.session.commit()
    _passthrough_to_edge(cached.edge_sa_id, 'PATCH',
                        f'/{cached.edge_attempt_id}/viewed')
    return jsonify(cached.to_dict())


@bp.route('/api/edge-rejected-attempts/batch-viewed', methods=['POST'])
@role_required('admin', 'service')
def batch_mark_viewed():
    """批量标已读 — body: {ids: [mirror_id, ...]}。
    按 edge_sa_id 分组分别透传边缘。
    """
    from collections import defaultdict
    body = request.get_json(silent=True) or {}
    ids = body.get('ids') or []
    if not isinstance(ids, list):
        return jsonify({'error': 'ids must be list'}), 400

    rows = CachedRejectedAttempt.query.filter(CachedRejectedAttempt.id.in_(ids)).all()
    now = datetime.now(timezone.utc)
    by_sa = defaultdict(list)
    for r in rows:
        r.viewed_at = now
        by_sa[r.edge_sa_id].append(r.edge_attempt_id)
    db.session.commit()
    for sa_id, edge_ids in by_sa.items():
        _passthrough_to_edge(sa_id, 'POST', '/batch-viewed', {'ids': edge_ids})
    return jsonify({'updated': len(rows)})


@bp.route('/api/edge-rejected-attempts/<int:rid>/status', methods=['PATCH'])
@role_required('admin', 'service')
def patch_rejected_attempt_status(rid):
    """写 mirror status + 异步透传边缘。前端转正流程: 先 POST /api/devices, 再 PATCH 这里。"""
    body = request.get_json(silent=True) or {}
    new_status = body.get('status')
    if new_status not in ('pending', 'promoted', 'blocked'):
        return jsonify({'error': 'status must be pending|promoted|blocked'}), 400
    cached = CachedRejectedAttempt.query.get_or_404(rid)
    cached.status = new_status
    db.session.commit()
    _passthrough_to_edge(cached.edge_sa_id, 'PATCH',
                        f'/{cached.edge_attempt_id}/status',
                        {'status': new_status})
    return jsonify(cached.to_dict())


@bp.route('/api/edge-rejected-attempts/<int:rid>', methods=['DELETE'])
@role_required('admin', 'service')
def delete_rejected_attempt(rid):
    """删 mirror 行 + 异步透传边缘 DELETE。
    边缘 RejectedAttempt 也会被边缘端硬删, 下次 push 时该行从 mirror 永久消失。
    """
    cached = CachedRejectedAttempt.query.get_or_404(rid)
    edge_sa_id = cached.edge_sa_id
    edge_attempt_id = cached.edge_attempt_id
    db.session.delete(cached)
    db.session.commit()
    _passthrough_to_edge(edge_sa_id, 'DELETE', f'/{edge_attempt_id}')
    return jsonify({'deleted': True})


# === G-017: 边缘 batch push RejectedAttempt 全量到平台 mirror 表 ===
@bp.route('/api/edge-rejected-attempts/batch', methods=['POST'])
@role_required('edge_gateway')
def batch_ingest_rejected_attempts():
    """边缘每 60s 全量 push 本地 rejected_attempts 状态。
    使用 (edge_sa_id, edge_attempt_id) UNIQUE upsert。
    """
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    from flask_jwt_extended import get_jwt
    claims = get_jwt() or {}
    try:
        edge_sa_id = int(claims.get('sub'))
    except (TypeError, ValueError):
        return jsonify({'error': 'edge sa_id missing'}), 403

    body = request.get_json(silent=True) or {}
    items = body.get('items') or []
    if not isinstance(items, list):
        return jsonify({'error': 'items must be array'}), 400

    now = datetime.now(timezone.utc)
    rows = []
    for item in items:
        if not isinstance(item, dict) or item.get('id') is None:
            continue
        try:
            rows.append({
                'edge_sa_id': edge_sa_id,
                'edge_attempt_id': int(item['id']),
                'ip': (item.get('ip') or '')[:64],
                'device_type': (item.get('device_type') or '')[:64],
                'first_attempt_at': _parse_dt(item.get('first_attempt_at')),
                'last_attempt_at': _parse_dt(item.get('last_attempt_at')),
                'count': int(item.get('count') or 1),
                'status': (item.get('status') or 'pending')[:20],
                'last_payload': item.get('last_payload'),
                'viewed_at': _parse_dt(item.get('viewed_at')),
                'gateway_name': (item.get('gateway_name') or '')[:64] or None,
                'driver_name': (item.get('driver_name') or '')[:64] or None,
                'payload_history': item.get('payload_history'),
                'cached_at': now,
            })
        except (TypeError, ValueError) as e:
            current_app.logger.warning('rej_attempt_ingest row skip: %s', e)
            continue

    if not rows:
        return jsonify({'ingested': 0, 'received': len(items)})

    upd_cols = [
        'ip', 'device_type', 'first_attempt_at', 'last_attempt_at', 'count',
        'status', 'last_payload', 'viewed_at', 'gateway_name', 'driver_name',
        'payload_history', 'cached_at',
    ]
    stmt = pg_insert(CachedRejectedAttempt.__table__).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=['edge_sa_id', 'edge_attempt_id'],
        set_={c: getattr(stmt.excluded, c) for c in upd_cols},
    )
    db.session.execute(stmt)
    db.session.commit()
    return jsonify({'ingested': len(rows), 'received': len(items)})


def _parse_dt(v):
    """ISO 字符串 → datetime; None/坏值 → None。"""
    if not v:
        return None
    try:
        return datetime.fromisoformat(str(v).replace('Z', '+00:00'))
    except (ValueError, TypeError):
        return None


# === Sprint C.1: 待确认设备 confirm + smart-match ===

@bp.route('/api/devices/pending', methods=['GET'])
@role_required('admin', 'service')
def list_pending_devices():
    """列出所有待确认设备 (source=edge_pending)."""
    q = Device.query.filter(Device.deleted_at.is_(None), Device.source == 'edge_pending')
    if request.args.get('project_id'):
        q = q.filter_by(project_id=int(request.args['project_id']))
        q = apply_project_scope(q, Device.project_id)
    return jsonify([d.to_dict() for d in q.order_by(Device.id.desc()).all()])


@bp.route('/api/devices/<int:did>/match-suggestions', methods=['GET'])
@role_required('admin', 'service')
def device_match_suggestions(did):
    """智能匹配: 根据 device_type / device_code 推荐 ProductType[].

    简单启发:
      1. device_type 命中 → ProductType.product_type 同名, 排序前 5
      2. (扩展空间): device_code 前缀映射, MAC OUI 等
    """
    d = Device.query.filter_by(id=did).filter(Device.deleted_at.is_(None)).first()
    if not d:
        return jsonify({'error': 'Device not found'}), 404

    candidates = []
    if d.device_type:
        candidates = ProductType.query.filter(
            ProductType.deleted_at.is_(None),
            ProductType.product_type == d.device_type
        ).order_by(ProductType.id.desc()).limit(5).all()

    return jsonify({
        'device_id': did,
        'device_type': d.device_type,
        'device_code': d.device_code,
        'suggestions': [pt.to_dict() for pt in candidates],
    })


@bp.route('/api/devices/<int:did>/confirm', methods=['POST'])
@role_required('admin', 'service')
def confirm_device(did):
    """转正接口: edge_pending → edge_confirmed.

    必须传 product_type_id (用户在 UI 选定的型号).
    可选: name, location_desc, floor_id, indoorPos, major, minor, tx_power, mac_address.
    转正前会跑 capability-driven 校验.
    """
    d = Device.query.filter_by(id=did).filter(Device.deleted_at.is_(None)).first()
    if not d:
        return jsonify({'error': 'Device not found'}), 404
    if d.source != 'edge_pending':
        return jsonify({'error': f'Device source is {d.source}, only edge_pending can be confirmed'}), 400

    data = request.get_json() or {}
    if not data.get('product_type_id'):
        return jsonify({'error': 'product_type_id required for confirmation'}), 400

    # 临时把 data 注入成 update payload 跑 capability 校验
    cap_err = _validate_device_by_capabilities(data, current_device=d)
    if cap_err:
        return jsonify({'error': cap_err[0]}), cap_err[1]

    # 应用字段
    d.device_type_id = int(data['product_type_id'])
    if 'name' in data and data['name']:
        d.name = data['name']
    if 'location_desc' in data:
        d.location = data['location_desc']
    if 'floor_id' in data:
        d.floor_id = data['floor_id']
    indoor = data.get('indoorPos')
    if indoor and isinstance(indoor, list) and len(indoor) >= 2:
        d.indoor_pos_x, d.indoor_pos_y = indoor[0], indoor[1]
    for k in ('major', 'minor', 'tx_power', 'mac_address'):
        if k in data:
            setattr(d, k, data[k])

    # 状态机切换
    d.source = 'edge_confirmed'
    db.session.commit()
    return jsonify(d.to_dict())


# 旧 talkie_reports 轨迹, 已被 positioning 中台 /trajectory 取代 (LOC-A), 保留备查
@bp.route('/api/devices/<int:did>/talkie-trajectory', methods=['GET'])
@login_required
def device_trajectory(did):
    """历史轨迹 — 从 talkie_reports 拉时间序列点.

    Query:
      from / to: ISO 8601 时间戳 (UTC), 可选
      limit:    最多返回点数 (default 1000, max 5000)
    Returns:
      { device_id, count, points: [{lng, lat, reported_at, battery, ...}] }
    """
    from app.models.talkie_report import TalkieReport
    from datetime import datetime
    d = Device.query.filter_by(id=did).filter(Device.deleted_at.is_(None)).first()
    if not d:
        return jsonify({'error': 'Device not found'}), 404

    q = TalkieReport.query.filter(TalkieReport.lng.isnot(None), TalkieReport.lat.isnot(None))
    # 优先用 device_id, 没数据时回退 device_code (老数据 device_id 可能 NULL)
    by_id = q.filter(TalkieReport.device_id == did)
    if by_id.count() > 0:
        q = by_id
    elif d.device_code:
        q = q.filter(TalkieReport.device_code == d.device_code)
    else:
        q = by_id  # 强制空

    fr = request.args.get('from')
    to = request.args.get('to')
    if fr:
        try:
            q = q.filter(TalkieReport.reported_at >= datetime.fromisoformat(fr.replace('Z', '+00:00')))
        except (ValueError, TypeError):
            pass
    if to:
        try:
            q = q.filter(TalkieReport.reported_at <= datetime.fromisoformat(to.replace('Z', '+00:00')))
        except (ValueError, TypeError):
            pass

    limit = min(request.args.get('limit', 1000, type=int), 5000)
    items = q.order_by(TalkieReport.reported_at.asc().nullslast(),
                       TalkieReport.id.asc()).limit(limit).all()
    return jsonify({
        'device_id': did,
        'device_name': d.name,
        'count': len(items),
        'points': [{
            'lng': t.lng,
            'lat': t.lat,
            'battery': t.battery,
            'reported_at': t.reported_at.isoformat() if t.reported_at else None,
        } for t in items],
    })


@bp.route('/api/devices/<int:did>/reject', methods=['POST'])
@role_required('admin', 'service')
def reject_pending_device(did):
    """拒绝/废弃 待确认设备 (软删除)."""
    d = Device.query.filter_by(id=did).filter(Device.deleted_at.is_(None)).first()
    if not d:
        return jsonify({'error': 'Device not found'}), 404
    if d.source != 'edge_pending':
        return jsonify({'error': f'Only edge_pending can be rejected, got {d.source}'}), 400
    from datetime import datetime
    d.deleted_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'ok': True, 'id': did})


@bp.route('/api/devices/<int:did>', methods=['DELETE'])
@login_required
def delete_device(did):
    d = Device.query.filter_by(id=did).filter(Device.deleted_at.is_(None)).first_or_404()
    d.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    _log_op(d.project_id, d, 'delete', 'success')
    return jsonify({'ok': True})


# Edge gateway heartbeat: update by device_code (cloud-side id unknown to edge).
# Only status fields are writable — no schema-level mutation over this path.
# G-024 S3.3: 加 last_seen_at — 边缘 driver 每次收到设备数据时上行更新 (语义: 最后收到该设备数据的时刻).
# active_time 仍在 ALLOWED 但 handler 内有"仅首次写入"保护 (语义: 当前驱动首次收到该设备数据的时刻).
_BY_CODE_ALLOWED = {'is_online', 'status', 'active_time', 'last_seen_at', 'sn', 'mn'}


@bp.route('/api/devices/by-code/<string:code>', methods=['PATCH'])
@role_required('admin', 'service', 'edge_gateway')
@log_edge_inbound
def patch_device_by_code(code):
    data = request.get_json() or {}
    # 先查全状态行 — 用于区分"已软删" vs "从未存在"
    d_any = Device.query.filter_by(device_code=code).first()
    if d_any and d_any.deleted_at is not None:
        # G-016 Q1: 已软删除返回 410 Gone (而非 404)
        # 边缘可据此立即停止 push,不必等下次 since 同步 (30s 窗口期收敛)
        return jsonify({
            'error': 'device has been deleted',
            'code': code,
            'deleted_at': d_any.deleted_at.isoformat() + 'Z',
        }), 410

    d = d_any  # 此时 d_any 要么是 None,要么是 active

    # G-016: code 找不到时用 body.device_ip 反查并 align device_code
    # (跟 /params 端点对齐, 边缘 uuid 重建时设备 code 漂移可自动恢复)
    if not d:
        fallback_ip = data.get('device_ip')
        if fallback_ip:
            matched = (Device.query
                       .filter_by(device_ip=fallback_ip)
                       .filter(Device.deleted_at.is_(None))
                       .all())
            if len(matched) == 1:
                d = matched[0]
                old_code = d.device_code
                d.device_code = code
                d.updated_at = datetime.now(timezone.utc)
                db.session.flush()
                import logging
                logging.getLogger(__name__).info(
                    'device_code self-heal id=%s ip=%s: %s → %s',
                    d.id, fallback_ip, old_code, code,
                )
            elif len(matched) > 1:
                import logging
                logging.getLogger(__name__).warning(
                    'device_code self-heal ambiguous: ip=%s matched %d devices',
                    fallback_ip, len(matched),
                )

    if not d:
        return jsonify({'error': 'device not found', 'code': code,
                        'fallback_ip': data.get('device_ip')}), 404

    touched = []
    for k, v in data.items():
        if k not in _BY_CODE_ALLOWED:
            continue
        # G-024 S3.3: active_time 语义是 "当前驱动首次收到设备数据时刻", 只在 NULL 时写入,
        # 后续 update 一律忽略. 之前每次 update_drive_status 都覆盖, 导致 active_time
        # 始终是"最后一次心跳时刻", 跟 last_seen_at 语义重叠且常出现 active_time > last_seen_at.
        if k == 'active_time' and d.active_time is not None:
            continue
        setattr(d, k, v)
        touched.append(k)
    if not touched:
        return jsonify({'error': 'no allowed fields provided', 'allowed': sorted(_BY_CODE_ALLOWED)}), 400
    db.session.commit()
    return jsonify(d.to_dict())


# Edge gateway uploads per-device param values (upsert by param_code).
# Expected body:
#   {"params": [{"paramCode": "V_XDDK", "paramName": "...", "value": "25000", "unit": "Hz"}, ...],
#    "device_ip":  "192.168.2.21",     // 可选, 用于 code 自愈
#    "device_type": "channel_machine"  // 可选, 辅助去歧义}
@bp.route('/api/devices/by-code/<string:code>/params', methods=['POST'])
@role_required('admin', 'service', 'edge_gateway')
@log_edge_inbound
def upsert_device_params_by_code(code):
    body = request.get_json(silent=True) or {}
    params = body.get('params') or []
    if not isinstance(params, list):
        return jsonify({'error': 'params must be array'}), 400

    d = Device.query.filter_by(device_code=code).filter(Device.deleted_at.is_(None)).first()

    # Fallback 自愈:code 找不到时,按 device_ip(body 提供) 回查已有设备并更新 device_code。
    # 场景:边缘 device 记录重建/uuid 变化 → 平台 device_code 不再对齐 → 原本 404,现在自动对齐。
    if not d:
        fallback_ip = body.get('device_ip')
        if fallback_ip:
            q = Device.query.filter_by(device_ip=fallback_ip).filter(Device.deleted_at.is_(None))
            matched = q.all()
            if len(matched) == 1:
                d = matched[0]
                old_code = d.device_code
                d.device_code = code
                d.updated_at = datetime.now(timezone.utc)
                db.session.flush()
                import logging
                logging.getLogger(__name__).info(
                    'device_code self-heal id=%s ip=%s: %s → %s',
                    d.id, fallback_ip, old_code, code,
                )
            elif len(matched) > 1:
                # 同 IP 多条,无法自动选 — 保守返回 404 让人介入
                import logging
                logging.getLogger(__name__).warning(
                    'device_code self-heal ambiguous: ip=%s matched %d devices, need manual align',
                    fallback_ip, len(matched),
                )

    if not d:
        return jsonify({'error': 'device not found', 'code': code,
                        'fallback_ip': body.get('device_ip')}), 404

    upserted = 0
    ts_rows = []  # 2026-05-23: 数值型参数同步入 device_telemetry_ts (TimescaleStore 时序数据源)
    now_ts = datetime.utcnow().replace(microsecond=0)
    for item in params:
        if not isinstance(item, dict):
            continue
        code_v = item.get('paramCode') or item.get('param_code')
        if not code_v:
            continue
        pv = DeviceParamValue.query.filter_by(device_id=d.id, param_code=code_v).first()
        if pv is None:
            pv = DeviceParamValue(device_id=d.id, param_code=code_v)
            db.session.add(pv)
        # Non-None update only — skip keys absent to avoid wiping.
        if 'paramName' in item or 'param_name' in item:
            pv.param_name = item.get('paramName') or item.get('param_name') or pv.param_name
        if 'value' in item:
            pv.value = None if item.get('value') is None else str(item.get('value'))
        if 'unit' in item:
            pv.unit = item.get('unit') or pv.unit
        upserted += 1
        # 同步入时序: 仅数值参数 (try float). 失败 = 字符串/枚举, 跳过.
        if pv.value is not None:
            try:
                num_v = float(pv.value)
                ts_rows.append({'ts': now_ts, 'did': d.id, 'code': code_v, 'v': num_v})
            except (TypeError, ValueError):
                pass
    db.session.commit()

    # 时序入库 — 独立提交防影响主 upsert 成功路径
    if ts_rows:
        from sqlalchemy import text
        try:
            # ON CONFLICT DO NOTHING — 同一秒内重复上报取第一个 (避免 PK 冲突)
            db.session.execute(text(
                "INSERT INTO device_telemetry_ts (ts, device_id, metric, value) "
                "VALUES (:ts, :did, :code, :v) "
                "ON CONFLICT (ts, device_id, metric) DO NOTHING"
            ), ts_rows)
            db.session.commit()
        except Exception as _e:
            db.session.rollback()
            import logging
            logging.getLogger(__name__).warning(
                'device_telemetry_ts insert failed for device %s: %s', d.id, _e
            )

        # DDP-S4 (2026-05-27): telemetry 写入后即时触发参数告警 (5min 兑底走 scheduler).
        # try/except 包: 触发失败 log warn 但不影响 device upsert.
        try:
            from app.services.parameter_alarm_service import trigger_for_device_metric
            for row in ts_rows:
                trigger_for_device_metric(
                    row['did'], row['code'], row['v'],
                    project_id=d.project_id, system_id=d.system_id,
                )
        except Exception as _e:
            import logging
            logging.getLogger(__name__).warning(
                'parameter alarm trigger failed for device %s: %s', d.id, _e
            )

    return jsonify({'upserted': upserted, 'ts_rows': len(ts_rows)})


# Aggregate driver + params (defs + current values) + alarm types for a device.
# Used by the device detail drawer's 驱动基本信息 / 设备参数 / 告警 tabs.
@bp.route('/api/devices/<int:did>/driver-info', methods=['GET'])
@login_required
def device_driver_info(did):
    d = Device.query.filter_by(id=did).filter(Device.deleted_at.is_(None)).first_or_404()

    # Resolve product model — 同时仍用 model 作 matched_model 字段输出, 让前端兜底文案能引用
    model = None
    if d.device_type_id:
        pt = ProductType.query.get(d.device_type_id)
        if pt:
            model = pt.model or pt.name

    # 字典选取按"设备所属网关的 active 版本", 不再按 uploaded_at desc (与边缘 JVM 解耦的旧行为)
    # 详细设计 ref: ~/.claude/plans/zany-bouncing-widget.md
    from app.services.driver_resolver import (
        resolve_active_driver_version, summarize_active_target,
    )
    driver, dict_source, active_target = resolve_active_driver_version(d)

    params_def = []
    alarms_def = []
    if driver:
        params_def = DriverParam.query.filter_by(driver_version_id=driver.id).all()
        alarms_def = DriverAlarmCode.query.filter_by(driver_version_id=driver.id).all()

    # Current values for this device (keyed by param_code)
    pvs = {pv.param_code: pv for pv in DeviceParamValue.query.filter_by(device_id=d.id).all()}

    # Optionally attach XML drive metadata by quick parse (same as driver_manifest).
    xml_drive = {}
    # G-024 FixE: driver_params 表没有 devType 列 → 同一驱动 (sim) 既管近端机又管远端机的
    # paramCode 全混在一起返给 UI, 设备详情参数 Tab 显示 24 个 (近 7 + 远 17). 用 xml 解析
    # 时的 devType 字段反过来过滤 — 只保留跟当前设备 device_type 匹配的子集.
    _PT_CN_TO_DEV_X = {
        '近端机': 'DEV_JDJ',
        '远端机': 'DEV_YDJ',
        '信道机': 'DEV_XDJ',
        '对讲机': 'DEV_DJJ',
        '智能座充': 'DEV_ZNZC',
    }
    xml_param_dev_types = {}  # paramCode → devType, 用于过滤
    xml_alarm_codes_for_type = None  # alarmCode set 跟当前 device 匹配的; None=不过滤
    if driver:
        try:
            import tempfile as _tempfile
            import shutil as _shutil
            from app.utils.driver_xml import extract_meta_from_zip, parse_device_xml
            scratch = _tempfile.mkdtemp(prefix='drv-devinfo-')
            try:
                meta = extract_meta_from_zip(driver.file_path, scratch)
                if meta.get('device_xml'):
                    parsed = parse_device_xml(meta['device_xml'])
                    xml_drive = parsed.get('drive', {}) or {}
                    for p in parsed.get('params', []):
                        pc = p.get('paramCode')
                        if pc:
                            xml_param_dev_types[pc] = p.get('devType') or ''
            finally:
                _shutil.rmtree(scratch, ignore_errors=True)
        except Exception:
            pass

    # G-024 FixE: 按 devType 过滤 params_def
    target_dev_type = _PT_CN_TO_DEV_X.get(d.device_type)
    if target_dev_type and xml_param_dev_types:
        params_def = [
            p for p in params_def
            if xml_param_dev_types.get(p.param_code) in (target_dev_type, '')
        ]
        # devType 为空字符串视为通用 (e.g. 万一某些参数 xml 没填 devType), 仍然显示

    # G-024 FixE-2: 按 alarmCode 命名约定过滤 alarms_def.
    # xml <alarm> 只有 alarmName + alarmCode 没 devType 字段, 但 alarmCode 命名
    # 含明确的 _JD/_YD/_XD/_DJ hint (e.g. MNB_GJZT_JDSWG 近端收无光,
    # MNB_GJZT_YDZB 远端驻波比). 用 hint 匹配, 同时保留无 hint 的通用告警.
    _DEV_X_TO_ALARM_HINT = {
        'DEV_JDJ': '_JD',  # 近端
        'DEV_YDJ': '_YD',  # 远端
        'DEV_XDJ': '_XD',  # 信道
        'DEV_DJJ': '_DJ',  # 对讲
    }
    if target_dev_type and alarms_def:
        my_hint = _DEV_X_TO_ALARM_HINT.get(target_dev_type)
        other_hints = [h for h in _DEV_X_TO_ALARM_HINT.values() if h != my_hint]
        if my_hint:
            alarms_def = [
                a for a in alarms_def
                # 含本类型 hint 的留下; 或不属于任何明确类型 (通用告警) 也留下
                if (my_hint in (a.code or ''))
                or not any(h in (a.code or '') for h in other_hints)
            ]

    driver_out = None
    if driver:
        # `driver` 现在是 DriverVersion,name 在父 Driver 上
        parent = Driver.query.get(driver.driver_id)
        drv_name = parent.name if parent else ''
        driver_out = {
            'id': driver.id,
            'name': drv_name,
            'version': driver.version,
            'description': driver.description,
            'spring_port': driver.spring_port,
            'application_name': driver.application_name,
            'device_models': driver.device_models or [],
            'xml_name': xml_drive.get('name') or drv_name,
            'xml_code': xml_drive.get('code'),
            'unique_key': xml_drive.get('uniqueKey'),
            'driver_version': xml_drive.get('driVersion') or driver.version,
            'xml_port': xml_drive.get('port'),
            'drive_type': xml_drive.get('driveType'),
            'xml_description': xml_drive.get('description') or driver.description,
        }

    params_out = []
    for p in params_def:
        pv = pvs.get(p.param_code)
        d_ = p.to_dict()
        d_['current_value'] = pv.value if pv else None
        d_['value_updated_at'] = pv.updated_at.isoformat() if pv and pv.updated_at else None
        params_out.append(d_)

    # dict_source 拆为 source + reason 两段 (none:xxx → source=none, reason=xxx)
    if dict_source.startswith('none:'):
        ds, dr = 'none', dict_source.split(':', 1)[1]
    else:
        ds, dr = dict_source, None

    return jsonify({
        'device_id': d.id,
        'matched_model': model,
        'dict_source': ds,
        'dict_source_reason': dr,
        'active_target': summarize_active_target(active_target),
        'driver': driver_out,
        'params': params_out,
        'alarms': [a.to_dict() for a in alarms_def],
    })


# ── Product Types ─────────────────────────────────────────────────

@bp.route('/api/capabilities', methods=['GET'])
def list_capabilities():
    """返回所有可用的设备能力标签 + 中文名 (Sprint A.2).
    后续如果支持运行时增删, 改为查 capability_dict 表; 现在硬编码 12 个 tag."""
    return jsonify([
        {'code': 'driver_managed',     'name': '驱动发现',  'group': 'source'},
        {'code': 'manual_managed',     'name': '手动添加',  'group': 'source'},
        {'code': 'fixed_position',     'name': '地图位置',  'group': 'position'},
        {'code': 'mobile_position',    'name': '动态定位',  'group': 'position'},
        {'code': 'no_position',        'name': '无位置',    'group': 'position'},
        {'code': 'ble_beacon',         'name': '蓝牙信标',  'group': 'ble'},
        {'code': 'oneway_talkie',      'name': '语音对讲',  'group': 'comm'},
        {'code': 'twoway_talkie',      'name': '语音通话',  'group': 'comm'},
        {'code': 'message_dmr',        'name': '短消息',    'group': 'comm'},
        {'code': 'gps_dmr',            'name': 'GPS位置',   'group': 'comm'},
        {'code': 'ble_dmr',            'name': '蓝牙位置',  'group': 'comm'},
        {'code': 'remote_control',     'name': '远程控制',  'group': 'comm'},
        {'code': 'alarm_report',       'name': '告警上报',  'group': 'comm'},
        {'code': 'power_level',        'name': '电量等级',  'group': 'comm'},
        {'code': 'bindable_personnel', 'name': '人员绑定',  'group': 'binding'},
        {'code': 'bindable_asset',     'name': '资产绑定',  'group': 'binding'},
    ])


@bp.route('/api/device-types', methods=['GET'])
def list_device_types():
    """返回设备类型字典 (Sprint A.2)."""
    from app.models.device_type_dict import DeviceTypeDict
    rows = DeviceTypeDict.query.filter(DeviceTypeDict.deleted_at.is_(None)) \
        .order_by(DeviceTypeDict.sort_order, DeviceTypeDict.id).all()
    return jsonify([r.to_dict() for r in rows])


@bp.route('/api/product-types', methods=['GET'])
def list_product_types():
    q = ProductType.query.filter(ProductType.deleted_at.is_(None))
    if request.args.get('product_type'):
        q = q.filter_by(product_type=request.args['product_type'])
    if request.args.get('brand'):
        q = q.filter(ProductType.brand.ilike(f"%{request.args['brand']}%"))
    if request.args.get('capability'):
        # 筛选具有特定 capability 的 product_types (JSON contains)
        cap = request.args['capability']
        q = q.filter(db.func.cast(ProductType.capabilities, db.Text).ilike(f'%"{cap}"%'))
    if request.args.get('q'):
        search = f"%{request.args['q']}%"
        q = q.filter(
            db.or_(
                ProductType.name.ilike(search),
                ProductType.model.ilike(search),
                ProductType.mn.ilike(search),
                ProductType.brand.ilike(search),
            )
        )
    return jsonify([p.to_dict() for p in q.order_by(ProductType.id).all()])


@bp.route('/api/product-types', methods=['POST'])
@role_required('admin')
def create_product_type():
    data = request.get_json()
    # Q3 hotfix: (product_type, model, name, brand) 4-tuple 去重拦截
    dup = ProductType.query.filter(
        ProductType.product_type == data['product_type'],
        ProductType.model == data.get('model'),
        ProductType.name == data['name'],
        ProductType.brand == data.get('brand'),
        ProductType.deleted_at.is_(None),
    ).first()
    if dup:
        return jsonify({
            'error': 'product_type_duplicate',
            'message': f'已存在相同型号 (id={dup.id}): {dup.product_type} / {dup.model} / {dup.name}',
            'conflict_id': dup.id,
        }), 409
    pt = ProductType(
        product_type=data['product_type'],
        name=data['name'],
        model=data.get('model'),
        brand=data.get('brand'),
        mn=data.get('mn'),
        spec=data.get('spec'),
        description=data.get('description'),
        capabilities=data.get('capabilities') or [],
        frequency_range=data.get('frequency_range'),
        transmit_power=data.get('transmit_power'),
        positionable=bool(data.get('positionable', False)),
        device_category=data.get('device_category'),
        icon_asset_id=data.get('icon_asset_id'),
        display_color=data.get('display_color'),
        # Sprint 0: combiner sub_type + supported_bands
        sub_type=data.get('sub_type'),
        supported_bands=data.get('supported_bands') or [],
        # 补差 (2026-05-11): 绑定驱动版本
        driver_version_id=data.get('driver_version_id'),
    )
    db.session.add(pt)
    db.session.commit()
    return jsonify(pt.to_dict()), 201


@bp.route('/api/product-types/<int:pt_id>', methods=['PUT'])
@role_required('admin')
def update_product_type(pt_id):
    pt = ProductType.query.filter_by(id=pt_id).filter(
        ProductType.deleted_at.is_(None)
    ).first_or_404()
    data = request.get_json()
    for key in ('product_type', 'name', 'model', 'brand', 'mn', 'spec', 'description', 'capabilities', 'frequency_range', 'transmit_power', 'positionable', 'device_category', 'icon_asset_id', 'display_color', 'sub_type', 'supported_bands', 'driver_version_id'):  # Sprint 0: sub_type + supported_bands
        if key in data:
            setattr(pt, key, data[key])
    # Q3 hotfix: 改后去重检查 (排除自己)
    dup = ProductType.query.filter(
        ProductType.id != pt.id,
        ProductType.product_type == pt.product_type,
        ProductType.model == pt.model,
        ProductType.name == pt.name,
        ProductType.brand == pt.brand,
        ProductType.deleted_at.is_(None),
    ).first()
    if dup:
        db.session.rollback()
        return jsonify({
            'error': 'product_type_duplicate',
            'message': f'改后会与已有型号 (id={dup.id}) 重复',
            'conflict_id': dup.id,
        }), 409
    db.session.commit()
    return jsonify(pt.to_dict())


@bp.route('/api/product-types/<int:pt_id>', methods=['DELETE'])
@role_required('admin')
def delete_product_type(pt_id):
    """软删除产品型号。

    历史上这里是物理删除，导致 `devices.device_type_id` 出现孤立行。
    改软删后由查询端过滤。
    """
    pt = ProductType.query.filter_by(id=pt_id).filter(
        ProductType.deleted_at.is_(None)
    ).first_or_404()
    pt.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


# ── Device Bindings ───────────────────────────────────────────

@bp.route('/api/device-bindings', methods=['GET'])
def list_device_bindings():
    """
    active=true (default): 只看未解绑的; active=false: 全部历史
    system_id: 按设备所属系统过滤
    personnel_id / device_id: 精确过滤
    q: 搜索人员姓名 / 设备名
    """
    from app.models.org import System
    active_param = request.args.get('active', 'true')
    q = DeviceBinding.query
    if active_param.lower() == 'true':
        q = q.filter(DeviceBinding.unbound_at.is_(None))
    if request.args.get('personnel_id'):
        q = q.filter_by(personnel_id=int(request.args['personnel_id']))
    if request.args.get('device_id'):
        q = q.filter_by(device_id=int(request.args['device_id']))

    # 系统维度过滤: 通过 device.system_id
    sys_id = request.args.get('system_id')
    if sys_id:
        q = q.join(Device, Device.id == DeviceBinding.device_id) \
             .filter(Device.system_id == int(sys_id))

    bindings = q.order_by(DeviceBinding.bound_at.desc()).all()

    # 搜索关键字 (放内存里过滤避免复杂 join)
    kw = (request.args.get('q') or '').strip().lower()

    # 批量补系统名
    dev_ids = {b.device_id for b in bindings}
    dev_map = {d.id: d for d in Device.query.filter(Device.id.in_(dev_ids)).all()} if dev_ids else {}
    sys_ids = {d.system_id for d in dev_map.values() if d.system_id}
    sys_map = {s.id: s for s in System.query.filter(System.id.in_(sys_ids)).all()} if sys_ids else {}

    out = []
    for b in bindings:
        d = b.to_dict()
        dev = dev_map.get(b.device_id)
        if dev:
            d['device_code'] = dev.device_code
            d['system_id'] = dev.system_id
            sys = sys_map.get(dev.system_id) if dev.system_id else None
            if sys:
                d['system_name'] = sys.name
                d['system_code'] = sys.code
        if kw:
            haystack = ' '.join(filter(None, [
                d.get('personnel_name'), d.get('device_name'), d.get('device_code'), d.get('system_name'),
            ])).lower()
            if kw not in haystack:
                continue
        out.append(d)

    return jsonify(out)


@bp.route('/api/device-bindings', methods=['POST'])
@login_required
def create_device_binding():
    data = request.get_json()
    personnel_id = data['personnel_id']
    device_id = data['device_id']
    # 只允许 "对讲机" 类型设备绑定给人员; 信道机/远端机/天线 等不是手持终端
    dev = Device.query.filter_by(id=device_id).filter(Device.deleted_at.is_(None)).first()
    if not dev:
        return jsonify({'error': '设备不存在'}), 404
    if not dev.device_type_id:
        return jsonify({'error': '设备未分类产品类型, 无法判断是否为对讲机'}), 400
    pt = ProductType.query.get(dev.device_type_id)
    if not pt or pt.product_type != '对讲机':
        return jsonify({
            'error': f'仅对讲机可绑定给人员; 当前设备类型: {pt.product_type if pt else "未知"}',
            'reason': 'wrong_device_type',
        }), 400

    existing = DeviceBinding.query.filter_by(
        device_id=device_id, unbound_at=None
    ).first()
    if existing:
        return jsonify({'error': 'Device already bound', 'binding_id': existing.id}), 409
    binding = DeviceBinding(
        personnel_id=personnel_id,
        device_id=device_id,
    )
    db.session.add(binding)
    db.session.commit()
    return jsonify(binding.to_dict()), 201


@bp.route('/api/device-bindings/<int:bid>', methods=['PUT'])
@login_required
def update_device_binding(bid):
    binding = DeviceBinding.query.get_or_404(bid)
    data = request.get_json()
    if 'personnel_id' in data:
        binding.personnel_id = data['personnel_id']
    if 'device_id' in data:
        binding.device_id = data['device_id']
    db.session.commit()
    return jsonify(binding.to_dict())


@bp.route('/api/device-bindings/<int:bid>/unbind', methods=['POST'])
@login_required
def unbind_device(bid):
    binding = DeviceBinding.query.get_or_404(bid)
    binding.unbound_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(binding.to_dict())


# === Sprint H.7+: 白名单导入/导出/模板下载 ===
import io as _io
from urllib.parse import quote as _quote

from openpyxl import Workbook as _Workbook, load_workbook as _load_workbook
from openpyxl.styles import Font as _Font, PatternFill as _PatternFill, Alignment as _Align

from app.models.device import ProductType as _ProductType
from app.utils.export import export_xlsx as _export_xlsx


# 列定义: (header, model_attr, required, hint)
_IMPORT_COLUMNS = [
    ('设备名称', 'name',         True,  '必填'),
    ('设备类型', 'device_type',  True,  '必填; 必须是已存在的产品类型 (产品类型库)'),
    ('产品型号', 'model_name',   False, '可选; 按型号名称匹配产品类型库, 决定能力集'),
    ('设备 IP', 'device_ip',     False, '网关托管类设备必填; 同项目下唯一'),
    ('备注',     'remark',       False, '可选'),
]


def _xlsx_response(wb, filename):
    buf = _io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    encoded = _quote(filename)
    return (buf.read(), 200, {
        'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'Content-Disposition': f"attachment; filename*=UTF-8''{encoded}",
    })


# H.7+: 多 sheet 模板, 每个产品类型一个 sheet, 列按 capability 动态拼装
_BASE_COLS = [
    ('设备别名', 'name', True, '必填; 项目内唯一'),
    ('设备类型', 'device_type', True, '必填; 自动取自 sheet 名'),
    ('产品型号', 'model_name', True, '必填; 必须是产品库中该类型下的型号'),
    ('设备 IP', 'device_ip', False, '网关托管类必填; 项目内唯一'),
    ('上级近端机别名', 'parent_alias', False, '远端机必填'),
    ('UUID', 'ble_uuid', False, 'BLE 信标必填; 8-4-4-4-12 形式'),
    ('Major', 'major', False, 'BLE 信标必填; 0~65535'),
    ('Minor', 'minor', False, 'BLE 信标必填; 0~65535'),
    ('RSSI@1m', 'tx_power', False, 'BLE 信标可选; 不填默认 -56'),
    ('MAC', 'mac_address', False, '可选; aa:bb:cc:dd:ee:ff'),
    # T6: Sprint 1 字段 (全可选, 不动 capability 校验)
    ('序列号', 'sn', False, '可选; 设备序列号'),
    ('区域 ID', 'area_id', False, '可选; 整数, areas.id'),
    ('楼层 ID', 'floor_id', False, '可选; 整数, floors.id'),
    ('室内 X (米)', 'indoor_pos_x', False, '可选; 浮点数, 楼层图纸左上原点'),
    ('室内 Y (米)', 'indoor_pos_y', False, '可选; 浮点数'),
    ('位置描述', 'location', False, '可选; 文本描述如 "1F 大厅"'),
]


def _required_for_type(caps):
    req = {'name', 'device_type', 'model_name'}
    if 'driver_managed' in caps:
        req.add('device_ip')
    if 'ble_locator' in caps:
        req |= {'ble_uuid', 'major', 'minor'}
    return req


def _write_sheet(ws, type_name, models, required_keys):
    headers = [c[0] for c in _BASE_COLS]
    ws.append(headers)
    # 第二行: 必填/说明 (动态)
    hint_row = []
    for col in _BASE_COLS:
        is_req = col[1] in required_keys
        prefix = '必填' if is_req else '可选'
        hint_row.append(f'{prefix} - {col[3]}')
    ws.append(hint_row)
    # 第三行: 样例 (类型用 sheet 名, model 用第一个)
    sample = ['示例-1层主设备', type_name, (models[0] if models else ''), '192.168.2.21',
              '', '', '', '', '', '',
              '', '', '', '', '', '']  # T6: +sn/area/floor/x/y/location
    ws.append(sample)

    header_font = _Font(bold=True, size=11, color='FFFFFF')
    header_fill = _PatternFill(start_color='4F81BD', end_color='4F81BD', fill_type='solid')
    req_fill = _PatternFill(start_color='FEE2E2', end_color='FEE2E2', fill_type='solid')
    hint_fill = _PatternFill(start_color='FFFBE6', end_color='FFFBE6', fill_type='solid')
    hint_font = _Font(italic=True, size=10, color='666666')

    for i, col in enumerate(_BASE_COLS, 1):
        c = ws.cell(row=1, column=i)
        c.font = header_font
        c.fill = req_fill if col[1] in required_keys else header_fill
        c.alignment = _Align(horizontal='center', vertical='center')
        h = ws.cell(row=2, column=i)
        h.font = hint_font
        h.fill = hint_fill
    widths = [22, 14, 22, 18, 20, 36, 10, 10, 12, 22, 14, 10, 10, 14, 14, 24]  # T6: +6
    for i, w in enumerate(widths, 1):
        col_letter = chr(64 + i) if i <= 26 else 'A' + chr(64 + i - 26)
        ws.column_dimensions[col_letter].width = w


@bp.route('/api/devices/import-template', methods=['GET'])
@role_required('admin', 'service')
def device_import_template():
    """多 sheet 模板, 每个产品类型一个 sheet, 必填字段红底标记."""
    wb = _Workbook()
    # 删掉默认 sheet
    wb.remove(wb.active)

    pts = _ProductType.query.filter(
        _ProductType.deleted_at.is_(None)
    ).order_by(_ProductType.product_type, _ProductType.id).all()

    by_type = {}
    caps_by_type = {}
    for p in pts:
        by_type.setdefault(p.product_type, []).append(p.model or p.name)
        caps_by_type.setdefault(p.product_type, set()).update(p.capabilities or [])

    if not by_type:
        ws = wb.create_sheet('请先添加产品类型')
        ws.append(['产品库为空, 请先在产品类型库添加型号后再下载模板'])
    else:
        for type_name, models in by_type.items():
            ws = wb.create_sheet(type_name[:31])  # excel sheet 名最多 31 字符
            req = _required_for_type(caps_by_type[type_name])
            _write_sheet(ws, type_name, models, req)

    from datetime import datetime
    ts = datetime.now().strftime('%Y%m%d%H%M%S')
    return _xlsx_response(wb, f'设备白名单导入模板_{ts}.xlsx')


@bp.route('/api/devices/export', methods=['GET'])
@role_required('admin', 'service')
def device_export():
    """导出当前白名单 (复用 list_devices 的过滤参数)."""
    q = Device.query.filter(Device.deleted_at.is_(None))
    q = apply_project_scope(q, Device.project_id)
    if request.args.get('project_id'):
        q = q.filter_by(project_id=int(request.args['project_id']))
    if request.args.get('type'):
        q = q.filter_by(device_type=request.args['type'])
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])
    # T6: Sprint 1 字段过滤 (area/floor/search)
    if request.args.get('area_id'):
        q = q.filter_by(area_id=int(request.args['area_id']))
    if request.args.get('floor_id'):
        q = q.filter_by(floor_id=int(request.args['floor_id']))
    _search = (request.args.get('search') or '').strip()
    if _search:
        from sqlalchemy import or_ as _or_t6
        _like = f'%{_search}%'
        q = q.filter(_or_t6(Device.name.ilike(_like), Device.sn.ilike(_like),
                            Device.device_code.ilike(_like)))

    devices = q.order_by(Device.id.asc()).limit(10000).all()
    pt_map = {p.id: p for p in _ProductType.query.filter(
        _ProductType.deleted_at.is_(None)).all()}

    rows = []
    for d in devices:
        pt = pt_map.get(d.device_type_id)
        rows.append({
            'name':       d.name,
            'type':       d.device_type or '',
            'model':      pt.model if pt else '',
            'device_ip':  d.device_ip or '',
            'status':     d.status or '',
            'location':   d.location or '',
            'remark':     d.remark or '',
            'created_at': d.created_at.strftime('%Y-%m-%d %H:%M:%S') if d.created_at else '',
            # T6: Sprint 1 字段
            'id':           d.id,
            'device_code':  d.device_code or '',
            'sn':           d.sn or '',
            'mac_address':  d.mac_address or '',
            'ble_uuid':     d.ble_uuid or '',
            'major':        d.major if d.major is not None else '',
            'minor':        d.minor if d.minor is not None else '',
            'area_id':      d.area_id if d.area_id is not None else '',
            'floor_id':     d.floor_id if d.floor_id is not None else '',
            'indoor_pos_x': d.indoor_pos_x if d.indoor_pos_x is not None else '',
            'indoor_pos_y': d.indoor_pos_y if d.indoor_pos_y is not None else '',
            'project_id':   d.project_id if d.project_id is not None else '',
        })

    columns = [
        ('设备名称', 'name'),
        ('设备类型', 'type'),
        ('产品型号', 'model'),
        ('设备 IP', 'device_ip'),
        ('状态',     'status'),
        ('位置描述', 'location'),
        ('备注',     'remark'),
        ('创建时间', 'created_at'),
        # T6: Sprint 1 字段
        ('设备 ID',  'id'),
        ('设备编码', 'device_code'),
        ('序列号',   'sn'),
        ('MAC 地址', 'mac_address'),
        ('BLE UUID', 'ble_uuid'),
        ('Major',    'major'),
        ('Minor',    'minor'),
        ('区域 ID',  'area_id'),
        ('楼层 ID',  'floor_id'),
        ('室内 X (米)', 'indoor_pos_x'),
        ('室内 Y (米)', 'indoor_pos_y'),
        ('项目 ID',  'project_id'),
    ]
    from datetime import datetime
    ts = datetime.now().strftime('%Y%m%d%H%M%S')
    return _export_xlsx(columns, rows, filename=f'设备白名单_{ts}.xlsx',
                        sheet_name='白名单')


@bp.route('/api/devices/import', methods=['POST'])
@role_required('admin', 'service')
def device_import():
    """多 sheet 批量导入. 每个 sheet 名 = device_type, 列按 _BASE_COLS 对齐.

    返回 { created, restored, skipped, errors:[{sheet,row,alias,ip,message}] }
    校验顺序: 设备类型(sheet 名) → 产品型号 → 设备别名 → capability-driven 其它必填
    冲突策略:
      - 别名命中活跃设备 → 跳过 + 报告
      - IP 命中活跃设备 → 跳过 + 报告
      - IP 命中软删除同 type → 恢复
      - 校验失败 → 跳过 + 报告
    """
    f = request.files.get('file')
    if not f:
        return jsonify({'error': '请上传 xlsx 文件'}), 400

    try:
        wb = _load_workbook(f, read_only=True, data_only=True)
    except Exception as e:
        return jsonify({'error': f'文件解析失败: {e}'}), 400

    proj_id = request.args.get('project_id', type=int)
    if not proj_id:
        return jsonify({'error': '缺少 project_id 查询参数'}), 400

    pts = _ProductType.query.filter(_ProductType.deleted_at.is_(None)).all()
    pt_by_type = {}
    pt_by_type_model = {}
    caps_by_type = {}
    for pt in pts:
        pt_by_type.setdefault(pt.product_type, pt)
        if pt.model:
            pt_by_type_model[(pt.product_type, pt.model)] = pt
        caps_by_type.setdefault(pt.product_type, set()).update(pt.capabilities or [])

    base_keys = [c[1] for c in _BASE_COLS]

    created = 0
    restored = 0
    skipped = 0
    errors = []
    import uuid as _uuid
    from sqlalchemy.exc import IntegrityError as _IE

    for ws in wb.worksheets:
        type_from_sheet = ws.title.strip()
        # 跳过提示用 sheet
        if type_from_sheet not in pt_by_type:
            continue
        caps = caps_by_type.get(type_from_sheet, set())
        required_keys = _required_for_type(caps)

        rows_iter = ws.iter_rows(values_only=True)
        try:
            header = next(rows_iter)
        except StopIteration:
            continue
        header = [str(h or '').strip() for h in header]
        expected = [c[0] for c in _BASE_COLS]
        if header[:len(expected)] != expected:
            errors.append({'sheet': ws.title, 'row': 1, 'alias': '', 'ip': '',
                           'message': f'sheet 表头不匹配, 跳过整个 sheet'})
            continue

        row_idx = 1
        for raw in rows_iter:
            row_idx += 1
            if raw is None:
                continue
            cells = [str(c or '').strip() for c in (raw + (None,) * len(_BASE_COLS))[:len(_BASE_COLS)]]
            if not any(cells):
                continue
            if cells[0].startswith('必填') or cells[0].startswith('可选'):
                continue
            if cells[0].startswith('示例'):
                continue

            row = dict(zip(base_keys, cells))
            # sheet 名兜底 device_type (用户可能没填)
            if not row.get('device_type'):
                row['device_type'] = type_from_sheet
            elif row['device_type'] != type_from_sheet:
                row['device_type'] = type_from_sheet  # sheet 为准

            alias = (row.get('name') or '').strip()
            model_name = (row.get('model_name') or '').strip()
            dev_ip = (row.get('device_ip') or '').strip() or None
            parent_alias = (row.get('parent_alias') or '').strip()
            ble_uuid = (row.get('ble_uuid') or '').strip() or None
            major_s = (row.get('major') or '').strip()
            minor_s = (row.get('minor') or '').strip()
            tx_s = (row.get('tx_power') or '').strip()
            mac = (row.get('mac_address') or '').strip() or None
            # T6: Sprint 1 新字段 (全可选, 空或非法值→None)
            sn_in = (row.get('sn') or '').strip() or None
            def _opt_int(v):
                v = (v or '').strip()
                if not v: return None
                try: return int(v)
                except (ValueError, TypeError): return None
            def _opt_flt(v):
                v = (v or '').strip()
                if not v: return None
                try: return float(v)
                except (ValueError, TypeError): return None
            area_id_in = _opt_int(row.get('area_id'))
            floor_id_in = _opt_int(row.get('floor_id'))
            ipx_in = _opt_flt(row.get('indoor_pos_x'))
            ipy_in = _opt_flt(row.get('indoor_pos_y'))
            location_in = (row.get('location') or '').strip() or None

            ctx = {'sheet': ws.title, 'row': row_idx, 'alias': alias, 'ip': dev_ip}

            # 1) 必填三件套: type / model / alias
            if not alias:
                errors.append({**ctx, 'message': '设备别名必填'})
                skipped += 1; continue
            if not model_name:
                errors.append({**ctx, 'message': '产品型号必填'})
                skipped += 1; continue
            pt = pt_by_type_model.get((type_from_sheet, model_name))
            if not pt:
                errors.append({**ctx, 'message': f'产品型号 "{model_name}" 不在产品库 "{type_from_sheet}" 类目中'})
                skipped += 1; continue

            # 2) capability-driven 必填
            if 'driver_managed' in caps and not dev_ip:
                errors.append({**ctx, 'message': '该型号网关托管, 设备 IP 必填'})
                skipped += 1; continue
            if 'ble_locator' in caps:
                if not ble_uuid:
                    errors.append({**ctx, 'message': 'BLE 信标 UUID 必填'})
                    skipped += 1; continue
                import re as _re
                if not _re.match(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$', ble_uuid):
                    errors.append({**ctx, 'message': 'UUID 格式不正确, 应为 8-4-4-4-12'})
                    skipped += 1; continue
                if not major_s or not minor_s:
                    errors.append({**ctx, 'message': 'BLE 信标 Major/Minor 必填'})
                    skipped += 1; continue
            major = int(major_s) if major_s else None
            minor = int(minor_s) if minor_s else None
            tx_power = int(tx_s) if tx_s else (-56 if 'ble_locator' in caps else None)

            # 3) 别名查重 (项目内)
            dup_a = Device.query.filter(
                Device.project_id == proj_id,
                Device.name == alias,
                Device.deleted_at.is_(None),
            ).first()
            if dup_a:
                errors.append({**ctx, 'message': f'别名「{alias}」已存在 (id={dup_a.id})'})
                skipped += 1
                _log_op(proj_id, dup_a, 'import_skip', 'conflict',
                        detail=f'sheet={ws.title} row={row_idx} 别名冲突')
                continue

            # 4) IP 查重
            if dev_ip:
                active = Device.query.filter(
                    Device.project_id == proj_id,
                    Device.device_ip == dev_ip,
                    Device.deleted_at.is_(None),
                ).first()
                if active:
                    errors.append({**ctx, 'message': f'IP 已被「{active.name}」占用'})
                    skipped += 1
                    _log_op(proj_id, active, 'import_skip', 'conflict',
                            detail=f'sheet={ws.title} row={row_idx} IP 冲突')
                    continue
                soft = Device.query.filter(
                    Device.project_id == proj_id,
                    Device.device_ip == dev_ip,
                    Device.device_type == type_from_sheet,
                    Device.deleted_at.isnot(None),
                ).first()
                if soft:
                    soft.deleted_at = None
                    soft.name = alias
                    soft.device_type_id = pt.id
                    soft.major = major
                    soft.minor = minor
                    soft.tx_power = tx_power
                    soft.mac_address = mac
                    soft.ble_uuid = ble_uuid
                    # T6: Sprint 1 字段同步恢复
                    if sn_in is not None: soft.sn = sn_in
                    if area_id_in is not None: soft.area_id = area_id_in
                    if floor_id_in is not None: soft.floor_id = floor_id_in
                    if ipx_in is not None: soft.indoor_pos_x = ipx_in
                    if ipy_in is not None: soft.indoor_pos_y = ipy_in
                    if location_in is not None: soft.location = location_in
                    try:
                        db.session.commit()
                        restored += 1
                        _log_op(proj_id, soft, 'import', 'success',
                                detail=f'sheet={ws.title} row={row_idx} 恢复软删除')
                    except _IE as e:
                        db.session.rollback()
                        errors.append({**ctx, 'message': f'恢复失败: {e}'})
                        skipped += 1
                    continue

            # 5) parent_alias → parent_id
            parent_id = None
            if parent_alias:
                par = Device.query.filter(
                    Device.project_id == proj_id,
                    Device.name == parent_alias,
                    Device.deleted_at.is_(None),
                ).first()
                if not par:
                    errors.append({**ctx, 'message': f'上级近端机「{parent_alias}」不存在'})
                    skipped += 1; continue
                parent_id = par.id

            d = Device(
                name=alias,
                device_type=type_from_sheet,
                device_type_id=pt.id,
                device_ip=dev_ip,
                project_id=proj_id,
                status='offline',
                source='manual_managed',
                device_code=_uuid.uuid4().hex,
                device_image='radio',
                major=major, minor=minor, tx_power=tx_power,
                mac_address=mac, ble_uuid=ble_uuid,
                parent_id=parent_id,
                # T6: Sprint 1 字段
                sn=sn_in,
                area_id=area_id_in,
                floor_id=floor_id_in,
                indoor_pos_x=ipx_in,
                indoor_pos_y=ipy_in,
                location=location_in,
            )
            db.session.add(d)
            try:
                db.session.commit()
                created += 1
                _log_op(proj_id, d, 'import', 'success',
                        detail=f'sheet={ws.title} row={row_idx}')
            except _IE as e:
                db.session.rollback()
                err_msg = str(getattr(e, 'orig', e))
                errors.append({**ctx, 'message': err_msg})
                skipped += 1
                _log_op(proj_id, None, 'import', 'failed',
                        detail=f'sheet={ws.title} row={row_idx} {alias}: {err_msg}')

    return jsonify({
        'created':  created,
        'restored': restored,
        'skipped':  skipped,
        'total':    created + restored + skipped,
        'errors':   errors,
    })



@bp.route('/api/device-op-logs', methods=['GET'])
@role_required('admin', 'service')
def list_device_op_logs():
    q = DeviceOpLog.query
    pid = request.args.get('project_id', type=int)
    if pid:
        q = q.filter(DeviceOpLog.project_id == pid)
    act = request.args.get('action')
    if act:
        q = q.filter(DeviceOpLog.action == act)
    since = request.args.get('since')
    if since:
        try:
            from datetime import datetime as _dt
            q = q.filter(DeviceOpLog.created_at >= _dt.fromisoformat(since))
        except ValueError:
            pass
    # I1-B: 多拍 2x 禁用分页, 拿更多原始数据再合并 (同设备同动作+结果, 时间窗 30 秒 折叠)
    limit = min(request.args.get('limit', 200, type=int), 1000)
    raw_limit = limit * 3 if limit < 500 else limit
    rows = q.order_by(DeviceOpLog.created_at.desc()).limit(raw_limit).all()
    # 相邻去重: 已按 created_at desc 排序, 同 device_id+action+result 且 30s 内合并
    DEDUP_WINDOW_SEC = 30
    out = []
    for r in rows:
        if out:
            prev = out[-1]
            same = (
                prev.device_id == r.device_id and
                prev.action == r.action and
                prev.result == r.result and
                prev.created_at and r.created_at and
                (prev.created_at - r.created_at).total_seconds() <= DEDUP_WINDOW_SEC
            )
            if same:
                # 折叠到上条, 本条直接跳
                if not getattr(prev, '_collapsed_count', None):
                    prev._collapsed_count = 1
                prev._collapsed_count += 1
                continue
        out.append(r)
        if len(out) >= limit:
            break
    def _to_dict_w_count(r):
        d = r.to_dict()
        c = getattr(r, '_collapsed_count', None)
        if c and c > 1:
            d['collapsed_count'] = c
        return d
    return jsonify([_to_dict_w_count(r) for r in out])

