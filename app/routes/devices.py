from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt
from app.extensions import db
from app.models import Device, ProductType, DeviceBinding, DeviceParamValue, Driver, DriverVersion, DriverParam, DriverAlarmCode
from app.utils.auth import login_required, role_required
from app.utils.comm_log_hook import log_edge_inbound
from app.utils.data_scope import apply_project_scope
from sqlalchemy import and_, or_

bp = Blueprint('devices', __name__)

# Sprint H.5: 设备类型枚举 (前后端共识)
ALLOWED_DEVICE_TYPES = {'信道机', '近端机', '远端机', '对讲机', '蓝牙标签', 'RF天线', '定位天线'}

def _validate_device_type(t):
    if t and t not in ALLOWED_DEVICE_TYPES:
        return ('type 必须是: ' + ' / '.join(sorted(ALLOWED_DEVICE_TYPES)) + f' (got: {t!r})', 400)
    return None


# Phase 6: indoor_pos 写入校验 — 楼层必标定 scale (契约 v1)
def _validate_indoor_floor(floor_id, indoor):
    if not indoor:
        return None  # 无 indoor_pos 不用校验
    if not floor_id:
        return ('indoor_pos requires floor_id', 400)
    from app.models.area import Floor
    floor = Floor.query.filter_by(id=floor_id).filter(Floor.deleted_at.is_(None)).first()
    if not floor:
        return (f'Floor {floor_id} not found', 404)
    if floor.scale is None:
        return ('Floor has no scale calibration. Calibrate scale before writing indoor_pos.', 400)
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

    # 规则 2: fixed_position + floor_id 时必须有 indoor_pos
    if 'fixed_position' in caps and floor_id:
        if indoor_x is None or indoor_y is None:
            return (f'设备能力为固定位置 (fixed_position), 关联了楼层但未提供 indoor_pos 米点', 400)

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
    else:
        if request.args.get('project_id'):
            q = q.filter_by(project_id=int(request.args['project_id']))
        q = apply_project_scope(q, Device.project_id)

    if request.args.get('system_id'):
        q = q.filter_by(system_id=int(request.args['system_id']))
    if request.args.get('area_id'):
        q = q.filter_by(area_id=int(request.args['area_id']))
    if request.args.get('type'):
        q = q.filter_by(device_type=request.args['type'])
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])
    # Sprint B.1: 来源筛选 (driver_managed / manual_managed)
    src = request.args.get('source')
    if src:
        q = q.filter_by(source=src)
    items = [d.to_dict() for d in q.all()]
    # Sprint B.1: capability 维度过滤
    cap = request.args.get('capability')
    if cap:
        from app.models.device import ProductType
        pt_caps = {pt.id: (pt.capabilities or []) for pt in
                   ProductType.query.filter(ProductType.deleted_at.is_(None)).all()}
        items = [d for d in items
                 if cap in pt_caps.get(d.get('product_type_id'), [])]
    return jsonify(items)


LEGACY_DEVICE_FIELDS = (
    'parent_id', 'sn', 'device_code', 'device_ip', 'device_port',
    'device_channel_id', 'address', 'location_index', 'location_image',
    'is_online', 'active_time', 'remark', 'tag', 'sort_order',
    'project_id', 'system_id', 'zone_id', 'alarm_type_config',
    'cabinet_no', 'cabinet_sub_no', 'cradle_charger_type',
    # Sprint B.2: BLE 信标 + 对讲机 MAC
    'major', 'minor', 'tx_power', 'mac_address',
)


@bp.route('/api/devices', methods=['POST'])
@role_required('admin', 'service', 'edge_gateway')
def create_device():
    data = request.get_json() or {}
    for req in ('name', 'type'):
        if not data.get(req):
            return jsonify({'error': f'{req} required'}), 400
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
        if 'uq_proj_ip' in msg or 'device_ip' in msg.lower():
            return jsonify({'error': '该项目下此 IP 已存在, 请改用其它 IP'}), 409
        return jsonify({'error': 'integrity error: ' + msg}), 409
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
    for key in LEGACY_DEVICE_FIELDS:
        if key in data:
            setattr(d, key, data[key])
    db.session.commit()
    return jsonify(d.to_dict())


# === Sprint H.4: 网关陌生尝试代理 ===
# 通俗讲: 网关 rejected_attempts 表 (被拒接入设备) 由平台代理拉给前端展示
import os as _os
import requests as _requests

GATEWAY_BASE_URL = _os.getenv('GATEWAY_BASE_URL', 'http://host.docker.internal:5000')


@bp.route('/api/edge-rejected-attempts', methods=['GET'])
@role_required('admin', 'service')
def proxy_rejected_attempts():
    """代理调网关 GET /api/admin/rejected-attempts, 返回被拒接入清单."""
    try:
        params = {'limit': request.args.get('limit', 200)}
        # Sprint H.5: 透传 status 查询 (pending/all/dismissed/promoted)
        if request.args.get('status'):
            params['status'] = request.args.get('status')
        r = _requests.get(f'{GATEWAY_BASE_URL}/api/admin/rejected-attempts',
                          params=params, timeout=5)
        return (r.text, r.status_code, {'Content-Type': 'application/json'})
    except _requests.RequestException as e:
        return jsonify({'error': f'gateway unreachable: {e}'}), 502


@bp.route('/api/edge-rejected-attempts/<int:rid>/viewed', methods=['PATCH'])
@role_required('admin', 'service')
def proxy_patch_rejected_viewed(rid):
    """Sprint H.6: 代理标记单条记录已读."""
    try:
        r = _requests.patch(f'{GATEWAY_BASE_URL}/api/admin/rejected-attempts/{rid}/viewed', timeout=5)
        return (r.text, r.status_code, {'Content-Type': 'application/json'})
    except _requests.RequestException as e:
        return jsonify({'error': f'gateway unreachable: {e}'}), 502


@bp.route('/api/edge-rejected-attempts/batch-viewed', methods=['POST'])
@role_required('admin', 'service')
def proxy_batch_mark_viewed():
    """Sprint H.6: 代理批量已阅."""
    body = request.get_json(silent=True) or {}
    try:
        r = _requests.post(f'{GATEWAY_BASE_URL}/api/admin/rejected-attempts/batch-viewed', json=body, timeout=5)
        return (r.text, r.status_code, {'Content-Type': 'application/json'})
    except _requests.RequestException as e:
        return jsonify({'error': f'gateway unreachable: {e}'}), 502


@bp.route('/api/edge-rejected-attempts/<int:rid>/status', methods=['PATCH'])
@role_required('admin', 'service')
def proxy_patch_rejected_attempt_status(rid):
    """Sprint H.5: 代理更新被拒记录处理状态 (转正/忽略, soft 不真删)."""
    body = request.get_json(silent=True) or {}
    try:
        r = _requests.patch(f'{GATEWAY_BASE_URL}/api/admin/rejected-attempts/{rid}/status',
                            json=body, timeout=5)
        return (r.text, r.status_code, {'Content-Type': 'application/json'})
    except _requests.RequestException as e:
        return jsonify({'error': f'gateway unreachable: {e}'}), 502


# Sprint H.5: 老 DELETE 路由保留兼容, 内部转 status='dismissed'
@bp.route('/api/edge-rejected-attempts/<int:rid>', methods=['DELETE'])
@role_required('admin', 'service')
def proxy_delete_rejected_attempt(rid):
    try:
        r = _requests.delete(f'{GATEWAY_BASE_URL}/api/admin/rejected-attempts/{rid}',
                             timeout=5)
        return (r.text, r.status_code, {'Content-Type': 'application/json'})
    except _requests.RequestException as e:
        return jsonify({'error': f'gateway unreachable: {e}'}), 502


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


@bp.route('/api/devices/<int:did>/trajectory', methods=['GET'])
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
    return jsonify({'ok': True})


# Edge gateway heartbeat: update by device_code (cloud-side id unknown to edge).
# Only status fields are writable — no schema-level mutation over this path.
_BY_CODE_ALLOWED = {'is_online', 'status', 'active_time', 'sn', 'mn'}


@bp.route('/api/devices/by-code/<string:code>', methods=['PATCH'])
@role_required('admin', 'service', 'edge_gateway')
@log_edge_inbound
def patch_device_by_code(code):
    d = Device.query.filter_by(device_code=code).filter(Device.deleted_at.is_(None)).first()
    if not d:
        return jsonify({'error': 'device not found'}), 404
    data = request.get_json() or {}
    touched = []
    for k, v in data.items():
        if k in _BY_CODE_ALLOWED:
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
    db.session.commit()
    return jsonify({'upserted': upserted})


# Aggregate driver + params (defs + current values) + alarm types for a device.
# Used by the device detail drawer's 驱动基本信息 / 设备参数 / 告警 tabs.
@bp.route('/api/devices/<int:did>/driver-info', methods=['GET'])
@login_required
def device_driver_info(did):
    d = Device.query.filter_by(id=did).filter(Device.deleted_at.is_(None)).first_or_404()

    # Resolve product model → find driver whose device_models JSON contains this model
    model = None
    if d.device_type_id:
        pt = ProductType.query.get(d.device_type_id)
        if pt:
            model = pt.model or pt.name

    driver = None
    params_def = []
    alarms_def = []
    if model:
        # Latest non-deleted DriverVersion whose device_models array contains `model`.
        versions = DriverVersion.query.filter(DriverVersion.deleted_at.is_(None)) \
            .order_by(DriverVersion.uploaded_at.desc()).all()
        matched = next((v for v in versions if (v.device_models or []) and model in v.device_models), None)
        if matched:
            driver = matched
            params_def = DriverParam.query.filter_by(driver_version_id=matched.id).all()
            alarms_def = DriverAlarmCode.query.filter_by(driver_version_id=matched.id).all()

    # Current values for this device (keyed by param_code)
    pvs = {pv.param_code: pv for pv in DeviceParamValue.query.filter_by(device_id=d.id).all()}

    # Optionally attach XML drive metadata by quick parse (same as driver_manifest).
    xml_drive = {}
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
            finally:
                _shutil.rmtree(scratch, ignore_errors=True)
        except Exception:
            pass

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

    return jsonify({
        'device_id': d.id,
        'matched_model': model,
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
        {'code': 'driver_managed',     'name': '网关驱动管理',     'group': 'source'},
        {'code': 'manual_managed',     'name': '手动添加管理',     'group': 'source'},
        {'code': 'fixed_position',     'name': '固定位置 (落地图)','group': 'position'},
        {'code': 'mobile_position',    'name': '移动位置 (实时算)','group': 'position'},
        {'code': 'no_position',        'name': '不需要位置',       'group': 'position'},
        {'code': 'ble_locator',        'name': '蓝牙定位信标',     'group': 'ble'},
        {'code': 'ble_scanner',        'name': '蓝牙定位扫描器',   'group': 'ble'},
        {'code': 'ble_advertiser',     'name': '蓝牙广播器',       'group': 'ble'},
        {'code': 'voice_talkie',       'name': '对讲功能',         'group': 'comm'},
        {'code': 'antenna_radiator',   'name': '射频辐射',         'group': 'comm'},
        {'code': 'bindable_personnel', 'name': '可绑定人员',       'group': 'binding'},
        {'code': 'bindable_asset',     'name': '可绑定资产',       'group': 'binding'},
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
    for key in ('product_type', 'name', 'model', 'brand', 'mn', 'spec', 'description', 'capabilities', 'frequency_range', 'transmit_power'):
        if key in data:
            setattr(pt, key, data[key])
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
