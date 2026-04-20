"""驱动注册仓库 + 派发目标 — 云端权威。

工作流:
  1. POST /api/drivers          管理员上传 .driver ZIP → 解析 XML → 入仓
  2. PUT  /api/edges/.../targets/<name>   管理员把版本指派给特定边缘
  3. GET  /api/drivers/me/targets         边缘网关问"我该装啥"
  4. GET  /api/drivers/<id>/download      边缘下载 ZIP
  5. POST /api/drivers/me/report-status   边缘装完上报状态
"""

import hashlib
import logging
import os
import shutil
import tempfile
from datetime import datetime, timezone

import requests
from flask import Blueprint, jsonify, request, send_file, current_app
from flask_jwt_extended import get_jwt
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import (
    Driver, DriverAlarmCode, DriverParam, DriverTarget, ServiceAccount, User,
)
from app.utils.auth import login_required, role_required
from app.utils.comm_log_hook import log_edge_inbound
from app.utils.driver_xml import extract_meta_from_zip, parse_device_xml

bp = Blueprint('drivers', __name__)
logger = logging.getLogger(__name__)

DRIVER_UPLOAD_DIR = 'uploads/drivers'


def _utcnow():
    return datetime.now(timezone.utc)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def _current_user_id():
    claims = get_jwt() or {}
    return claims.get('sub') if isinstance(claims.get('sub'), int) else None


# ════════════════════════════════════════════════════════════
# 仓库管理 (admin)
# ════════════════════════════════════════════════════════════

@bp.route('/api/drivers', methods=['POST'])
@role_required('admin')
def upload_driver():
    """上传 .driver ZIP。multipart: file=<zip>, name=<str>, version=<str>, description=<str?>"""
    if 'file' not in request.files:
        return jsonify({'error': 'file required'}), 400

    f = request.files['file']
    name = (request.form.get('name') or '').strip()
    version = (request.form.get('version') or '').strip()
    description = (request.form.get('description') or '').strip() or None

    if not name or not version:
        return jsonify({'error': 'name and version required'}), 400

    existing = Driver.query.filter_by(name=name, version=version, deleted_at=None).first()
    if existing:
        return jsonify({'error': f'{name}-{version} already exists',
                        'driver_id': existing.id}), 409

    os.makedirs(DRIVER_UPLOAD_DIR, exist_ok=True)
    safe_name = secure_filename(f'{name}-{version}.zip')
    file_path = os.path.join(DRIVER_UPLOAD_DIR, safe_name)
    f.save(file_path)

    # 事务化:文件落盘后,任何后续步骤(XML 解析 / DB commit)失败都要把文件删掉,
    # 否则会留孤儿 ZIP。反过来,DB 成功 / 文件丢失 的错位在 download_driver 里
    # 用 410 + 告警日志暴露。
    try:
        file_size = os.path.getsize(file_path)
        sha = _sha256(file_path)

        scratch = tempfile.mkdtemp(prefix='drv-parse-')
        try:
            meta = extract_meta_from_zip(file_path, scratch)
            if not meta['device_xml']:
                return jsonify({'error': 'xml/device-xml.xml not found in zip'}), 400
            try:
                parsed = parse_device_xml(meta['device_xml'])
            except ValueError as e:
                return jsonify({'error': f'xml parse: {e}'}), 400
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

        drv = Driver(
            name=name,
            version=version,
            description=description,
            file_path=file_path,
            file_size=file_size,
            sha256=sha,
            spring_port=meta.get('spring_port'),
            application_name=meta.get('application_name'),
            device_models=parsed.get('models') or [],
            uploaded_by=_current_user_id(),
        )
        db.session.add(drv)
        db.session.flush()

        for a in parsed.get('alarms', []):
            db.session.add(DriverAlarmCode(
                driver_id=drv.id,
                code=a['alarmCode'],
                name=a['alarmName'] or a['alarmCode'],
            ))
        for p in parsed.get('params', []):
            db.session.add(DriverParam(
                driver_id=drv.id,
                param_code=p['paramCode'],
                param_name=p.get('paramName') or None,
                val_type=p.get('valType') or None,
                val_scope=p.get('valScope') or None,
                def_value=p.get('defValue') or None,
                unit=p.get('paramNuit') or None,
                power_rw=p.get('powerRW') or None,
                param_type=p.get('type') or None,
            ))
        db.session.commit()
    except Exception:
        # 任何失败:回滚 DB + 清理落盘文件,不留孤儿
        db.session.rollback()
        try:
            os.unlink(file_path)
        except OSError:
            pass
        raise
    else:
        # 显式的"到这里事务已成功,出错退出分支要处理文件"逻辑已在上面 except 处理,
        # 正常分支不需要额外动作。
        pass

    body = drv.to_dict(include_counts=True)
    return jsonify(body), 201


@bp.route('/api/drivers', methods=['GET'])
@role_required('admin', 'edge_gateway')
def list_drivers():
    """驱动列表 - 两种模式: ?flat=1 返回老平铺格式 (边缘用); 默认返回按 name 聚合 + 分页 + 筛选。"""
    from sqlalchemy import or_, cast, Text

    if request.args.get('flat') == '1':
        q = Driver.query.filter_by(deleted_at=None)
        if request.args.get('name'):
            q = q.filter_by(name=request.args['name'])
        items = q.order_by(Driver.name.asc(), Driver.uploaded_at.desc()).all()
        return jsonify([d.to_dict(include_counts=True) for d in items])

    search = (request.args.get('search') or '').strip()
    edge_id = request.args.get('edge_id', type=int)
    version = (request.args.get('version') or '').strip()
    device_model = (request.args.get('device_model') or '').strip()
    uploader_id = request.args.get('uploader_id', type=int)
    assign_status = (request.args.get('assign_status') or '').strip()
    running_status = (request.args.get('running_status') or '').strip()
    date_from = (request.args.get('date_from') or '').strip()
    date_to = (request.args.get('date_to') or '').strip()
    page = max(1, request.args.get('page', 1, type=int))
    page_size = max(1, min(200, request.args.get('page_size', 20, type=int)))

    q = Driver.query.filter(Driver.deleted_at.is_(None))

    if search:
        like = f'%{search}%'
        edge_names_rows = db.session.query(DriverTarget.driver_name).join(
            ServiceAccount, ServiceAccount.id == DriverTarget.edge_sa_id
        ).filter(
            ServiceAccount.name.ilike(like),
            ServiceAccount.deleted_at.is_(None),
        ).distinct().all()
        matched_driver_names = [r[0] for r in edge_names_rows]
        conds = [
            Driver.name.ilike(like),
            cast(Driver.device_models, Text).ilike(like),
        ]
        if matched_driver_names:
            conds.append(Driver.name.in_(matched_driver_names))
        q = q.filter(or_(*conds))

    if version:
        q = q.filter(Driver.version.ilike(f'%{version}%'))
    if device_model:
        q = q.filter(cast(Driver.device_models, Text).ilike(f'%{device_model}%'))
    if uploader_id:
        q = q.filter(Driver.uploaded_by == uploader_id)
    if date_from:
        try:
            q = q.filter(Driver.uploaded_at >= datetime.fromisoformat(date_from))
        except Exception:
            pass
    if date_to:
        try:
            q = q.filter(Driver.uploaded_at <= datetime.fromisoformat(date_to))
        except Exception:
            pass

    all_matched = q.all()

    by_name = {}
    for d in all_matched:
        g = by_name.setdefault(d.name, {
            'versions': [],
            'application_name': d.application_name,
            'spring_port': d.spring_port,
            'device_models': d.device_models or [],
        })
        g['versions'].append(d)
    _fb = datetime.min.replace(tzinfo=timezone.utc)
    for g in by_name.values():
        g['versions'].sort(key=lambda x: x.uploaded_at or _fb, reverse=True)

    targets_by_name = {}
    if by_name:
        tq = DriverTarget.query.filter(DriverTarget.driver_name.in_(by_name.keys()))
        if edge_id:
            tq = tq.filter(DriverTarget.edge_sa_id == edge_id)
        for t in tq.all():
            targets_by_name.setdefault(t.driver_name, []).append(t)

    uploader_ids = {v.uploaded_by for g in by_name.values() for v in g['versions'] if v.uploaded_by}
    uploader_name_map = {}
    if uploader_ids:
        for u in User.query.filter(User.id.in_(uploader_ids)).all():
            uploader_name_map[u.id] = u.realname or u.account

    groups = []
    for name, g in by_name.items():
        targets = targets_by_name.get(name, [])
        has_target = bool(targets)

        if edge_id and not has_target:
            continue
        if assign_status == 'assigned' and not has_target:
            continue
        if assign_status == 'unassigned' and has_target:
            continue

        # running-like: 边缘实际上报 'running' (进程存活) / 'active' / 'installed';
        # 其它 ('pending','stopped','failed','port_conflict') 视为未运行
        _RUN_OK = {'running', 'active', 'installed'}
        running = sum(1 for t in targets if t.status in _RUN_OK)
        stopped = len(targets) - running

        if running_status == 'running':
            if not has_target or stopped > 0:
                continue
        elif running_status == 'stopped':
            if not has_target or stopped == 0:
                continue

        latest = g['versions'][0]
        groups.append({
            'name': name,
            'latest_version': latest.version,
            'latest_id': latest.id,
            'version_count': len(g['versions']),
            'application_name': g['application_name'],
            'spring_port': g['spring_port'],
            'device_models': g['device_models'],
            'targets_count': len(targets),
            'targets_running': running,
            'targets_stopped': stopped,
            'assigned': has_target,
            'latest_uploaded_at': latest.uploaded_at.isoformat() if latest.uploaded_at else None,
            'latest_uploaded_by': uploader_name_map.get(latest.uploaded_by),
            'latest_uploaded_by_id': latest.uploaded_by,
        })

    groups.sort(key=lambda x: x['name'])
    total = len(groups)
    start = (page - 1) * page_size
    paged = groups[start:start + page_size]
    return jsonify({
        'items': paged,
        'total': total,
        'page': page,
        'page_size': page_size,
    })


@bp.route('/api/drivers/filter-options', methods=['GET'])
@role_required('admin')
def driver_filter_options():
    """筛选下拉数据源 - 网关/版本/设备型号/上传人。"""
    edges = ServiceAccount.query.filter_by(role='edge_gateway', deleted_at=None) \
        .order_by(ServiceAccount.name.asc()).all()

    versions_rows = db.session.query(Driver.version) \
        .filter(Driver.deleted_at.is_(None)).distinct().all()
    versions = sorted({r[0] for r in versions_rows if r[0]}, reverse=True)

    models_set = set()
    for d in Driver.query.filter(Driver.deleted_at.is_(None)).all():
        for m in (d.device_models or []):
            if m:
                models_set.add(m)

    uploader_id_rows = db.session.query(Driver.uploaded_by) \
        .filter(Driver.deleted_at.is_(None)) \
        .filter(Driver.uploaded_by.isnot(None)).distinct().all()
    uids = [r[0] for r in uploader_id_rows]
    uploaders = []
    if uids:
        for u in User.query.filter(User.id.in_(uids)).all():
            uploaders.append({'id': u.id, 'label': u.realname or u.account})

    return jsonify({
        'edges': [{'id': e.id, 'name': e.name} for e in edges],
        'versions': versions,
        'device_models': sorted(models_set),
        'uploaders': sorted(uploaders, key=lambda x: x['label']),
    })


@bp.route('/api/drivers/name/<string:name>/targets', methods=['GET'])
@role_required('admin')
def list_driver_name_targets(name):
    """某驱动名下的版本历史 + 全部网关派发详情 (用于主行展开)。"""
    versions_q = Driver.query.filter_by(name=name, deleted_at=None) \
        .order_by(Driver.uploaded_at.desc()).all()
    if not versions_q:
        return jsonify({'error': 'driver not found', 'name': name}), 404

    uploader_ids = [v.uploaded_by for v in versions_q if v.uploaded_by]
    uploader_map = {}
    if uploader_ids:
        for u in User.query.filter(User.id.in_(uploader_ids)).all():
            uploader_map[u.id] = u.realname or u.account

    versions = [{
        'id': v.id,
        'version': v.version,
        'description': v.description,
        'sha256': v.sha256,
        'file_size': v.file_size,
        'uploaded_at': v.uploaded_at.isoformat() if v.uploaded_at else None,
        'uploaded_by': v.uploaded_by,
        'uploaded_by_name': uploader_map.get(v.uploaded_by),
    } for v in versions_q]

    by_id = {d.id: d for d in versions_q}
    targets_q = DriverTarget.query.filter_by(driver_name=name).all()

    sa_ids = {t.edge_sa_id for t in targets_q}
    sa_map = {}
    if sa_ids:
        for sa in ServiceAccount.query.filter(ServiceAccount.id.in_(sa_ids)).all():
            sa_map[sa.id] = sa

    targets = []
    for t in targets_q:
        sa = sa_map.get(t.edge_sa_id)
        desired = by_id.get(t.desired_driver_id)
        applied = by_id.get(t.applied_driver_id) if t.applied_driver_id else None
        targets.append({
            'id': t.id,
            'edge_sa_id': t.edge_sa_id,
            'edge_name': sa.name if sa else None,
            'edge_enabled': sa.enabled if sa else False,
            'desired_version': desired.version if desired else None,
            'applied_version': applied.version if applied else None,
            'status': t.status,
            'applied_spring_port': t.applied_spring_port,
            'applied_at': t.applied_at.isoformat() if t.applied_at else None,
            'assigned_at': t.assigned_at.isoformat() if t.assigned_at else None,
            'last_error': t.last_error,
            'port_conflict_with': t.port_conflict_with,
        })
    targets.sort(key=lambda x: (x['edge_name'] or ''))

    return jsonify({
        'name': name,
        'versions': versions,
        'targets': targets,
    })


@bp.route('/api/drivers/<int:driver_id>', methods=['GET'])
@role_required('admin', 'edge_gateway')
def get_driver(driver_id):
    drv = Driver.query.filter_by(id=driver_id, deleted_at=None).first_or_404()
    body = drv.to_dict(include_counts=True)
    body['alarms'] = [a.to_dict() for a in DriverAlarmCode.query.filter_by(driver_id=drv.id).all()]
    body['params'] = [p.to_dict() for p in DriverParam.query.filter_by(driver_id=drv.id).all()]
    return jsonify(body)


@bp.route('/api/drivers/<int:driver_id>', methods=['DELETE'])
@role_required('admin')
def delete_driver(driver_id):
    drv = Driver.query.filter_by(id=driver_id, deleted_at=None).first_or_404()
    in_use = DriverTarget.query.filter(
        (DriverTarget.desired_driver_id == driver_id) |
        (DriverTarget.applied_driver_id == driver_id)
    ).first()
    if in_use:
        return jsonify({'error': 'driver still targeted by edges; reassign first'}), 409
    drv.deleted_at = _utcnow()
    db.session.commit()
    return jsonify({'ok': True})


@bp.route('/api/drivers/<int:driver_id>/download', methods=['GET'])
@role_required('admin', 'edge_gateway')
def download_driver(driver_id):
    drv = Driver.query.filter_by(id=driver_id, deleted_at=None).first_or_404()
    if not os.path.isfile(drv.file_path):
        # 数据不一致(DB 有记录但磁盘无文件)是生产事故级别问题,
        # 写 ERROR 日志便于 admin 看到;返回 410 让边缘 driver_sync 识别并
        # 把 target 标为 failed 而非死循环重试。
        logger.error(
            'driver file missing on disk: driver_id=%s name=%s version=%s expected_path=%s',
            drv.id, drv.name, drv.version, drv.file_path,
        )
        return jsonify({
            'error': 'file missing on server',
            'driver_id': drv.id,
            'name': drv.name,
            'version': drv.version,
            'expected_path': drv.file_path,
        }), 410
    return send_file(
        os.path.abspath(drv.file_path),
        as_attachment=True,
        download_name=f'{drv.name}-{drv.version}.zip',
        mimetype='application/zip',
    )


@bp.route('/api/drivers/<int:driver_id>/manifest', methods=['GET'])
@role_required('admin', 'edge_gateway')
def driver_manifest(driver_id):
    """边缘单独拉清单(不下载 ZIP),用于本地字典缓存刷新。

    XML drive 元数据(driveType/uniqueKey/port/description)在上传解析时
    没有持久化到 Driver 表,这里通过临时解压 ZIP 即时解析。
    解析失败不阻塞主干数据返回。
    """
    drv = Driver.query.filter_by(id=driver_id, deleted_at=None).first_or_404()

    xml_drive = {}
    try:
        scratch = tempfile.mkdtemp(prefix='drv-manifest-')
        try:
            meta = extract_meta_from_zip(drv.file_path, scratch)
            if meta.get('device_xml'):
                parsed = parse_device_xml(meta['device_xml'])
                xml_drive = parsed.get('drive', {}) or {}
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    except Exception:
        # 解析失败不影响基础信息返回
        pass

    return jsonify({
        'driver_id': drv.id,
        'name': drv.name,
        'version': drv.version,
        'description': drv.description,
        'sha256': drv.sha256,
        'spring_port': drv.spring_port,
        'application_name': drv.application_name,
        'device_models': drv.device_models or [],
        # XML 原始元数据 (优先 XML,DB 字段兜底)
        'xml_name': xml_drive.get('name') or drv.name,
        'xml_code': xml_drive.get('code'),
        'unique_key': xml_drive.get('uniqueKey'),
        'driver_version': xml_drive.get('driVersion') or drv.version,
        'xml_port': xml_drive.get('port'),
        'drive_type': xml_drive.get('driveType'),
        'xml_description': xml_drive.get('description') or drv.description,
        'alarms': [a.to_dict() for a in DriverAlarmCode.query.filter_by(driver_id=drv.id).all()],
        'params': [p.to_dict() for p in DriverParam.query.filter_by(driver_id=drv.id).all()],
    })


# ════════════════════════════════════════════════════════════
# 边缘清单 + 目标管理 (admin)
# ════════════════════════════════════════════════════════════

@bp.route('/api/edges', methods=['GET'])
@role_required('admin')
def list_edges():
    """所有边缘网关 + 当前各驱动 desired/applied 版本。"""
    edges = ServiceAccount.query.filter_by(role='edge_gateway', deleted_at=None).order_by(ServiceAccount.id).all()
    targets = DriverTarget.query.all()
    by_edge = {}
    for t in targets:
        by_edge.setdefault(t.edge_sa_id, []).append(t)

    drv_ids = {t.desired_driver_id for t in targets} | {t.applied_driver_id for t in targets if t.applied_driver_id}
    drv_map = {d.id: d for d in Driver.query.filter(Driver.id.in_(drv_ids)).all()} if drv_ids else {}

    out = []
    for e in edges:
        ts = []
        for t in by_edge.get(e.id, []):
            ts.append(t.to_dict(
                desired=drv_map.get(t.desired_driver_id),
                applied=drv_map.get(t.applied_driver_id),
            ))
        out.append({
            'id': e.id,
            'name': e.name,
            'role': e.role,
            'project_id': e.project_id,
            'enabled': e.enabled,
            'last_used_at': e.last_used_at.isoformat() if e.last_used_at else None,
            'last_used_ip': e.last_used_ip,
            'targets': ts,
        })
    return jsonify(out)


@bp.route('/api/edges/<int:sa_id>/targets', methods=['GET'])
@role_required('admin')
def get_edge_targets(sa_id):
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway', deleted_at=None).first_or_404()
    targets = DriverTarget.query.filter_by(edge_sa_id=sa.id).all()
    drv_ids = {t.desired_driver_id for t in targets} | {t.applied_driver_id for t in targets if t.applied_driver_id}
    drv_map = {d.id: d for d in Driver.query.filter(Driver.id.in_(drv_ids)).all()} if drv_ids else {}
    return jsonify([t.to_dict(desired=drv_map.get(t.desired_driver_id),
                              applied=drv_map.get(t.applied_driver_id)) for t in targets])


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>', methods=['PUT'])
@role_required('admin')
def assign_target(sa_id, driver_name):
    """指派(或改派)某边缘装某驱动的特定版本。

    body: {desired_driver_id: <id>}
    """
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway', deleted_at=None).first_or_404()
    data = request.get_json(silent=True) or {}
    drv_id = data.get('desired_driver_id')
    if not drv_id:
        return jsonify({'error': 'desired_driver_id required'}), 400
    drv = Driver.query.filter_by(id=drv_id, deleted_at=None).first()
    if not drv:
        return jsonify({'error': 'driver not found'}), 404
    if drv.name != driver_name:
        return jsonify({'error': f'driver {drv_id} name={drv.name!r} != path {driver_name!r}'}), 400

    target = DriverTarget.query.filter_by(edge_sa_id=sa.id, driver_name=driver_name).first()
    if target is None:
        target = DriverTarget(edge_sa_id=sa.id, driver_name=driver_name,
                              desired_driver_id=drv.id, assigned_by=_current_user_id())
        db.session.add(target)
    else:
        target.desired_driver_id = drv.id
        target.assigned_by = _current_user_id()
        target.assigned_at = _utcnow()
        target.status = 'pending'
        target.last_error = None
    db.session.commit()
    return jsonify(target.to_dict(desired=drv,
                                  applied=Driver.query.get(target.applied_driver_id) if target.applied_driver_id else None))


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>/retry', methods=['POST'])
@role_required('admin')
def retry_target(sa_id, driver_name):
    """清掉 failed/rolled_back 状态、bump assigned_at,边缘下次 tick 会重试。

    边缘其实每次 tick 都会自动重试 failed/rolled_back,这个端点只是 UX:
    立刻把 status 翻到 pending,并清掉旧 last_error,前端不再显示陈旧错误。
    """
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway', deleted_at=None).first_or_404()
    t = DriverTarget.query.filter_by(edge_sa_id=sa.id, driver_name=driver_name).first_or_404()
    t.status = 'pending'
    t.last_error = None
    t.assigned_at = _utcnow()
    db.session.commit()
    desired = Driver.query.get(t.desired_driver_id) if t.desired_driver_id else None
    applied = Driver.query.get(t.applied_driver_id) if t.applied_driver_id else None
    return jsonify(t.to_dict(desired=desired, applied=applied))


# ── 运行态命令:转发到边缘 /api/drivers/by-name/<name>/<action> ──
def _edge_base_url(sa: 'ServiceAccount') -> str:
    """边缘 HTTP API 根。优先环境变量,兜底 last_used_ip:5000。"""
    override = os.getenv('EDGE_API_URL')
    if override:
        return override.rstrip('/')
    host = sa.last_used_ip or 'host.docker.internal'
    # Docker 网桥 IP(172.20.x.x) 不可反向连,改用宿主机
    if host.startswith('172.') or host == '127.0.0.1':
        host = 'host.docker.internal'
    port = os.getenv('EDGE_API_PORT', '5000')
    return f'http://{host}:{port}'


def _proxy_edge_cmd(sa_id, driver_name, action):
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway', deleted_at=None).first_or_404()
    t = DriverTarget.query.filter_by(edge_sa_id=sa.id, driver_name=driver_name).first_or_404()
    url = f'{_edge_base_url(sa)}/api/drivers/by-name/{driver_name}/{action}'
    try:
        r = requests.post(url, timeout=10)
    except requests.RequestException as e:
        logger.warning('edge %s %s %s failed: %s', sa.id, driver_name, action, e)
        return jsonify({'error': f'edge unreachable: {e}'}), 502
    body = r.json() if r.headers.get('content-type', '').startswith('application/json') else {'raw': r.text}
    if r.ok:
        # 同步状态:边缘返回 status 时更新本地 applied/status
        new_status = body.get('status')
        if new_status:
            t.status = new_status
            db.session.commit()
    return jsonify(body), r.status_code


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>/start', methods=['POST'])
@role_required('admin')
def start_target(sa_id, driver_name):
    return _proxy_edge_cmd(sa_id, driver_name, 'start')


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>/stop', methods=['POST'])
@role_required('admin')
def stop_target(sa_id, driver_name):
    return _proxy_edge_cmd(sa_id, driver_name, 'stop')


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>/restart', methods=['POST'])
@role_required('admin')
def restart_target(sa_id, driver_name):
    return _proxy_edge_cmd(sa_id, driver_name, 'restart')


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>', methods=['DELETE'])
@role_required('admin')
def unassign_target(sa_id, driver_name):
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway', deleted_at=None).first_or_404()
    t = DriverTarget.query.filter_by(edge_sa_id=sa.id, driver_name=driver_name).first()
    if not t:
        return jsonify({'ok': True, 'note': 'no such target'})
    db.session.delete(t)
    db.session.commit()
    return jsonify({'ok': True})


# ════════════════════════════════════════════════════════════
# 边缘自取 (edge_gateway)
# ════════════════════════════════════════════════════════════

@bp.route('/api/drivers/me/targets', methods=['GET'])
@role_required('edge_gateway')
def my_targets():
    """边缘问"我该装哪些驱动哪个版本"。"""
    claims = get_jwt() or {}
    sa_id = claims.get('sa_id')
    targets = DriverTarget.query.filter_by(edge_sa_id=sa_id).all()
    drv_ids = {t.desired_driver_id for t in targets} | {t.applied_driver_id for t in targets if t.applied_driver_id}
    drv_map = {d.id: d for d in Driver.query.filter(Driver.id.in_(drv_ids)).all()} if drv_ids else {}
    out = []
    for t in targets:
        d = drv_map.get(t.desired_driver_id)
        if d is None or d.deleted_at is not None:
            continue
        out.append({
            'driver_name': t.driver_name,
            'desired_driver_id': d.id,
            'desired_version': d.version,
            'sha256': d.sha256,
            'spring_port': d.spring_port,
            'applied_driver_id': t.applied_driver_id,
            'status': t.status,
        })
    return jsonify(out)


@bp.route('/api/drivers/me/report-status', methods=['POST'])
@role_required('edge_gateway')
@log_edge_inbound
def report_status():
    """边缘装机后回报: {driver_name, applied_driver_id, status, last_error?}"""
    claims = get_jwt() or {}
    sa_id = claims.get('sa_id')
    data = request.get_json(silent=True) or {}
    driver_name = data.get('driver_name')
    if not driver_name:
        return jsonify({'error': 'driver_name required'}), 400

    t = DriverTarget.query.filter_by(edge_sa_id=sa_id, driver_name=driver_name).first()
    if not t:
        return jsonify({'error': 'no target for this driver on this edge'}), 404

    applied_id = data.get('applied_driver_id')
    status = data.get('status') or 'active'
    last_error = data.get('last_error')
    applied_spring_port = data.get('applied_spring_port')
    port_conflict_with = data.get('port_conflict_with')

    t.applied_driver_id = applied_id
    t.applied_at = _utcnow()
    t.status = status
    t.last_error = last_error
    t.applied_spring_port = applied_spring_port
    t.port_conflict_with = port_conflict_with
    db.session.commit()
    return jsonify({'ok': True})
