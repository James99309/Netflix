"""驱动仓库 + 指派 — 三级模型 (DriverType → Driver → DriverVersion) + 指派历史槽位。

URL 兼容策略:
  - 旧 URL 里 <driver_name> 路径参数在新模型下解释为 type.slug (因为迁移时 slug=旧name)
  - /api/drivers/<id> 仍指向 DriverVersion (为维持前端既有对"id"的语义)
  - 新的槽位操作端点挂在 /api/edges/<sa_id>/slots/<type_id>/* 下
"""

import hashlib
import logging
import os
import shutil
import tempfile
from datetime import datetime, timezone

import requests
from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import get_jwt
from sqlalchemy import or_, cast, Text
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import (
    DriverType, Driver, DriverVersion, DriverAlarmCode, DriverParam, DriverTarget,
    ServiceAccount, User,
)
from app.utils.auth import role_required
from app.utils.comm_log_hook import log_edge_inbound
from app.utils.driver_xml import extract_meta_from_zip, parse_device_xml

bp = Blueprint('drivers', __name__)
logger = logging.getLogger(__name__)

DRIVER_UPLOAD_DIR = 'uploads/drivers'
_RUN_OK = {'running', 'active', 'installed'}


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


def _type_by_slug(slug):
    return DriverType.query.filter_by(slug=slug, deleted_at=None).first()


def _active_target(edge_sa_id, type_id):
    return DriverTarget.query.filter_by(
        edge_sa_id=edge_sa_id, type_id=type_id, is_active=True, deleted_at=None
    ).first()


# ════════════════════════════════════════════════════════════
# 仓库管理: 上传
# ════════════════════════════════════════════════════════════

def _extract_xml_identity(zip_path):
    """从 ZIP 里抽取驱动身份字段(uniqueKey/code/driveType)。出错返回 (None, None, None)。"""
    if not zip_path or not os.path.isfile(zip_path):
        return None, None, None
    scratch = tempfile.mkdtemp(prefix='drv-id-')
    try:
        m = extract_meta_from_zip(zip_path, scratch)
        if not m.get('device_xml'):
            return None, None, None
        p = parse_device_xml(m['device_xml'])
        d = p.get('drive') or {}
        return d.get('uniqueKey') or None, d.get('code') or None, d.get('driveType') or None
    except Exception:
        return None, None, None
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def _find_identity_match(unique_key):
    """在活动版本中找 uniqueKey 匹配的 Driver。当前规模小,直接 O(N) 解析。"""
    if not unique_key:
        return None
    for v in DriverVersion.query.filter(DriverVersion.deleted_at.is_(None)).all():
        uk, _, _ = _extract_xml_identity(v.file_path)
        if uk == unique_key:
            return v  # 返回其中任一版本,调用方用 v.driver_id 回到产品身份
    return None


@bp.route('/api/drivers/preview', methods=['POST'])
@role_required('admin')
def preview_driver_zip():
    """解析 ZIP 但不入库,返回元数据 + 身份匹配结果供前端决策。

    multipart: file=<zip>
    返回:
      - version / application_name / spring_port / device_models / sha256 / file_size / alarm_count / param_count
      - unique_key / drive_code / drive_type (XML 身份字段)
      - duplicate_sha256: SHA 匹配的版本信息 (可能为 None)
      - identity_match: uniqueKey 匹配的现有驱动 + 版本冲突状态 (可能为 None)
    """
    if 'file' not in request.files:
        return jsonify({'error': 'file required'}), 400

    f = request.files['file']
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.zip')
    try:
        f.save(tmp.name)
        tmp.close()
        file_size = os.path.getsize(tmp.name)
        sha = _sha256(tmp.name)
        scratch = tempfile.mkdtemp(prefix='drv-preview-')
        try:
            meta = extract_meta_from_zip(tmp.name, scratch)
            if not meta.get('device_xml'):
                return jsonify({'error': 'xml/device-xml.xml not found in zip'}), 400
            try:
                parsed = parse_device_xml(meta['device_xml'])
            except ValueError as e:
                return jsonify({'error': f'xml parse: {e}'}), 400
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    finally:
        try: os.unlink(tmp.name)
        except OSError: pass

    drive = parsed.get('drive') or {}
    xml_ver = drive.get('driVersion') or None
    unique_key = drive.get('uniqueKey') or None
    drive_code = drive.get('code') or None
    drive_type = drive.get('driveType') or None

    # 1) SHA-256 查重
    dup_active = DriverVersion.query.filter_by(sha256=sha, deleted_at=None).first()
    dup_deleted = None
    if not dup_active:
        dup_deleted = DriverVersion.query.filter(
            DriverVersion.sha256 == sha,
            DriverVersion.deleted_at.isnot(None),
        ).order_by(DriverVersion.deleted_at.desc()).first()
    dup = dup_active or dup_deleted
    dup_info = None
    if dup:
        dup_drv = Driver.query.get(dup.driver_id)
        dup_type = DriverType.query.get(dup_drv.type_id) if dup_drv else None
        dup_info = {
            'version_id': dup.id,
            'version': dup.version,
            'driver_id': dup.driver_id,
            'driver_name': dup_drv.name if dup_drv else '(已删除驱动)',
            'type_id': dup_drv.type_id if dup_drv else None,
            'type_name': dup_type.name if dup_type else '',
            'state': 'active' if dup_active else 'deleted',
            'deleted_at': dup.deleted_at.isoformat() if dup.deleted_at else None,
        }

    # 2) uniqueKey 身份匹配
    id_info = None
    match_v = _find_identity_match(unique_key)
    if match_v:
        drv = Driver.query.get(match_v.driver_id)
        dtype = DriverType.query.get(drv.type_id) if drv else None
        existing = DriverVersion.query.filter_by(
            driver_id=drv.id, deleted_at=None,
        ).order_by(DriverVersion.uploaded_at.desc()).all() if drv else []
        ver_set = {str(v.version).lstrip('vV') for v in existing}
        normalized_new = str(xml_ver or '').lstrip('vV')
        version_conflict = normalized_new and normalized_new in ver_set
        id_info = {
            'driver_id': drv.id if drv else None,
            'driver_name': drv.name if drv else '',
            'type_id': drv.type_id if drv else None,
            'type_name': dtype.name if dtype else '',
            'type_slug': dtype.slug if dtype else '',
            'existing_versions': [v.version for v in existing],
            'new_version': xml_ver,
            'version_conflict': version_conflict,
        }

    return jsonify({
        'version': xml_ver,
        'description': drive.get('description'),
        'application_name': meta.get('application_name'),
        'spring_port': meta.get('spring_port'),
        'device_models': parsed.get('models') or [],
        'sha256': sha,
        'file_size': file_size,
        'alarm_count': len(parsed.get('alarms') or []),
        'param_count': len(parsed.get('params') or []),
        'unique_key': unique_key,
        'drive_code': drive_code,
        'drive_type': drive_type,
        'duplicate_sha256': dup_info,
        'identity_match': id_info,
    })


@bp.route('/api/drivers', methods=['POST'])
@role_required('admin')
def upload_driver():
    """上传 .driver ZIP。
    multipart:
      file=<zip>
      type_id=<int>           必填 - 所属类型
      driver_name=<str>       必填(新建时)或可选(身份匹配时使用已有名)
      description=<str?>      可选 - 版本描述

    身份匹配规则:
      - ZIP 里解析出 uniqueKey → 若匹配到现有 Driver,忽略 type_id/driver_name,
        直接把新版本追加到该 Driver (要求 type_id 若传入与现有一致)
      - uniqueKey 不匹配 → 按 (type_id, driver_name) 找或建 Driver

    拒绝条件:
      - SHA-256 与任何活动版本一致 (完全相同的构建)
      - 同驱动 + 同 driVersion (未 bump 版本号)
      - uniqueKey 匹配但与指定 type_id 归属冲突
    """
    if 'file' not in request.files:
        return jsonify({'error': 'file required'}), 400

    f = request.files['file']
    type_id = request.form.get('type_id', type=int)
    driver_name = (request.form.get('driver_name') or request.form.get('name') or '').strip()
    description = (request.form.get('description') or '').strip() or None

    # 落临时文件以便解析 XML 再决定最终归属
    os.makedirs(DRIVER_UPLOAD_DIR, exist_ok=True)
    tmp_path = tempfile.NamedTemporaryFile(delete=False, suffix='.zip', dir=DRIVER_UPLOAD_DIR).name
    f.save(tmp_path)

    cleanup_path = tmp_path  # 若最终落盘到别处,置 None 避免误删

    try:
        file_size = os.path.getsize(tmp_path)
        sha = _sha256(tmp_path)
        scratch = tempfile.mkdtemp(prefix='drv-parse-')
        try:
            meta = extract_meta_from_zip(tmp_path, scratch)
            if not meta.get('device_xml'):
                return jsonify({'error': 'xml/device-xml.xml not found in zip'}), 400
            parsed = parse_device_xml(meta['device_xml'])
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

        drive = parsed.get('drive') or {}
        version = (drive.get('driVersion') or '').strip()
        unique_key = drive.get('uniqueKey') or None
        if not version:
            return jsonify({'error': 'driVersion missing in XML'}), 400

        # 1) SHA 级拒绝: 完全相同构建已存在
        dup_sha = DriverVersion.query.filter_by(sha256=sha, deleted_at=None).first()
        if dup_sha:
            dup_drv = Driver.query.get(dup_sha.driver_id)
            return jsonify({
                'error': 'identical_build',
                'message': (f'相同内容(SHA-256) 已存在: '
                            f'{dup_drv.name if dup_drv else "?"} v{dup_sha.version}'),
                'existing_driver_id': dup_sha.driver_id,
                'existing_version_id': dup_sha.id,
            }), 409

        # 2) 身份匹配: uniqueKey → 现有 Driver
        drv = None
        identity_matched = False
        if unique_key:
            match_v = _find_identity_match(unique_key)
            if match_v:
                candidate = Driver.query.get(match_v.driver_id)
                if candidate and candidate.deleted_at is None:
                    if type_id and candidate.type_id != type_id:
                        dtype_user = DriverType.query.get(type_id)
                        dtype_owner = DriverType.query.get(candidate.type_id)
                        return jsonify({
                            'error': 'identity_type_mismatch',
                            'message': (f'此驱动(uniqueKey={unique_key}) 已在类型 '
                                        f'"{dtype_owner.name if dtype_owner else ""}" 下; '
                                        f'不能加到 "{dtype_user.name if dtype_user else ""}"'),
                        }), 409
                    drv = candidate
                    identity_matched = True

        # 3) 无身份匹配 → 按用户输入的 (type_id, driver_name) 找或建
        if drv is None:
            if not type_id:
                return jsonify({'error': 'type_id required'}), 400
            if not driver_name:
                return jsonify({'error': 'driver_name required'}), 400
            dtype_input = DriverType.query.filter_by(id=type_id, deleted_at=None).first()
            if not dtype_input:
                return jsonify({'error': f'type {type_id} not found'}), 404
            drv = Driver.query.filter_by(type_id=type_id, name=driver_name, deleted_at=None).first()
            if drv is None:
                drv = Driver(type_id=type_id, name=driver_name, created_by=_current_user_id())
                db.session.add(drv)
                db.session.flush()

        # 4) 同驱动同 driVersion 拒绝 (未 bump 版本号)
        normalized = version.lstrip('vV')
        same_ver = [x for x in DriverVersion.query.filter_by(
            driver_id=drv.id, deleted_at=None).all()
            if str(x.version).lstrip('vV') == normalized]
        if same_ver:
            return jsonify({
                'error': 'version_conflict',
                'message': (f'驱动 "{drv.name}" 已存在版本 v{normalized}; '
                            f'请在 XML 中 bump driVersion 后重新打包。'),
                'driver_id': drv.id,
                'version_id': same_ver[0].id,
            }), 409

        # 5) 通过: 临时文件移到正式位置 + 写 DB
        dtype_final = DriverType.query.get(drv.type_id)
        safe = secure_filename(f'{dtype_final.slug}-{drv.id}-{normalized}.zip')
        file_path = os.path.join(DRIVER_UPLOAD_DIR, safe)
        os.rename(tmp_path, file_path)
        cleanup_path = None  # 已移走,不再清理 tmp_path

        try:
            ver = DriverVersion(
                driver_id=drv.id,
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
            db.session.add(ver)
            db.session.flush()

            for a in parsed.get('alarms', []):
                db.session.add(DriverAlarmCode(
                    driver_version_id=ver.id,
                    code=a['alarmCode'],
                    name=a['alarmName'] or a['alarmCode'],
                ))
            for p in parsed.get('params', []):
                db.session.add(DriverParam(
                    driver_version_id=ver.id,
                    param_code=p['paramCode'],
                    param_name=p.get('paramName') or None,
                    val_type=p.get('valType') or None,
                    val_scope=p.get('valScope') or None,
                    def_value=p.get('defValue') or None,
                    unit=p.get('paramNuit') or None,
                    power_rw=p.get('powerRW') or None,
                    param_type=p.get('type') or None,
                    # Sprint 1: 健康度元数据 (XML 中 <healthMetric>/<isCommonMetric>/<healthDefaultThresholds>)
                    is_health_metric=bool(p.get('is_health_metric')),
                    is_common_metric=bool(p.get('is_common_metric')),
                    health_default_thresholds=p.get('health_default_thresholds'),
                    # G-019.5: XML <dataClass>config|telemetry|status</dataClass>, 老驱动无此字段 → None
                    data_class=p.get('dataClass'),
                ))
            db.session.commit()
        except Exception:
            db.session.rollback()
            try: os.unlink(file_path)
            except OSError: pass
            raise

        body = ver.to_dict(include_counts=True)
        body.update({
            'driver_id': drv.id,
            'driver_name': drv.name,
            'type_id': drv.type_id,
            'type_name': dtype_final.name,
            'type_slug': dtype_final.slug,
            'identity_matched': identity_matched,
        })
        return jsonify(body), 201

    finally:
        if cleanup_path and os.path.isfile(cleanup_path):
            try: os.unlink(cleanup_path)
            except OSError: pass


# ════════════════════════════════════════════════════════════
# 仓库管理: 列表/详情/删除/下载/manifest
# ════════════════════════════════════════════════════════════

def _collect_version_stats(driver_ids):
    """返回 {driver_id: {latest_version, latest_id, version_count, latest_description, latest_uploaded_at, ...}}"""
    if not driver_ids:
        return {}
    vers = DriverVersion.query.filter(
        DriverVersion.driver_id.in_(driver_ids),
        DriverVersion.deleted_at.is_(None),
    ).order_by(DriverVersion.uploaded_at.desc()).all()
    stats = {}
    for v in vers:
        s = stats.setdefault(v.driver_id, {
            'versions': [], 'spring_port': None, 'application_name': None, 'device_models': [],
        })
        s['versions'].append(v)
        if s['spring_port'] is None:
            s['spring_port'] = v.spring_port
        if s['application_name'] is None:
            s['application_name'] = v.application_name
        if not s['device_models']:
            s['device_models'] = v.device_models or []
    return stats


@bp.route('/api/drivers', methods=['GET'])
@role_required('admin', 'edge_gateway')
def list_drivers():
    """驱动聚合列表 (按 type→driver 分组), 或 ?flat=1 返回所有版本平铺 (供边缘缓存)。"""
    if request.args.get('flat') == '1':
        q = DriverVersion.query.filter_by(deleted_at=None)
        items = []
        for v in q.order_by(DriverVersion.uploaded_at.desc()).all():
            d = v.to_dict(include_counts=True)
            drv = Driver.query.get(v.driver_id)
            if drv:
                d['driver_id'] = drv.id
                d['driver_name'] = drv.name
                d['type_id'] = drv.type_id
                t = DriverType.query.get(drv.type_id)
                if t:
                    d['type_name'] = t.name
                    d['type_slug'] = t.slug
                    d['name'] = t.slug  # 兼容旧边缘契约: name = type.slug
            items.append(d)
        return jsonify(items)

    search = (request.args.get('search') or '').strip()
    edge_id = request.args.get('edge_id', type=int)
    version_filter = (request.args.get('version') or '').strip()
    device_model = (request.args.get('device_model') or '').strip()
    type_id_filter = request.args.get('type_id', type=int)
    uploader_id = request.args.get('uploader_id', type=int)
    assign_status = (request.args.get('assign_status') or '').strip()
    running_status = (request.args.get('running_status') or '').strip()
    date_from = (request.args.get('date_from') or '').strip()
    date_to = (request.args.get('date_to') or '').strip()
    page = max(1, request.args.get('page', 1, type=int))
    page_size = max(1, min(200, request.args.get('page_size', 20, type=int)))

    # 第一步: 筛选 Driver 候选 (按类型/名称搜索)
    dq = Driver.query.filter(Driver.deleted_at.is_(None))
    if type_id_filter:
        dq = dq.filter(Driver.type_id == type_id_filter)
    if search:
        like = f'%{search}%'
        dq = dq.filter(or_(
            Driver.name.ilike(like),
        ))

    drivers_all = dq.all()
    if not drivers_all:
        return jsonify({'items': [], 'total': 0, 'page': page, 'page_size': page_size})

    driver_ids = [d.id for d in drivers_all]
    stats = _collect_version_stats(driver_ids)
    # 兜底: 过滤掉没有任何活动版本的驱动(可能是历史遗留空壳)
    drivers_all = [d for d in drivers_all if stats.get(d.id, {}).get('versions')]
    driver_ids = [d.id for d in drivers_all]
    if not drivers_all:
        return jsonify({'items': [], 'total': 0, 'page': page, 'page_size': page_size})

    # 第二步: 逐 driver 应用版本/设备型号/上传人/日期筛选 (在版本层面判)
    def version_matches(v):
        if version_filter and version_filter not in v.version:
            return False
        if device_model and (not v.device_models or device_model not in v.device_models):
            return False
        if uploader_id and v.uploaded_by != uploader_id:
            return False
        if date_from:
            try:
                if v.uploaded_at and v.uploaded_at < datetime.fromisoformat(date_from):
                    return False
            except Exception:
                pass
        if date_to:
            try:
                if v.uploaded_at and v.uploaded_at > datetime.fromisoformat(date_to):
                    return False
            except Exception:
                pass
        return True

    filtered_drivers = []
    for d in drivers_all:
        s = stats.get(d.id, {'versions': []})
        matching_versions = [v for v in s['versions'] if version_matches(v)]
        if not matching_versions:
            # 若明确指定了细粒度筛选且无匹配版本 -> 排除该驱动
            if version_filter or device_model or uploader_id or date_from or date_to:
                continue
        filtered_drivers.append((d, matching_versions or s['versions']))

    # 第三步: 指派统计 (按 (edge_sa_id, driver_id, is_active=True))
    targets_by_driver = {}  # driver_id -> list of DriverTarget (active only)
    if filtered_drivers:
        dids = [d.id for d, _ in filtered_drivers]
        tq = DriverTarget.query.filter(
            DriverTarget.driver_id.in_(dids),
            DriverTarget.is_active.is_(True),
            DriverTarget.deleted_at.is_(None),
        )
        if edge_id:
            tq = tq.filter(DriverTarget.edge_sa_id == edge_id)
        for t in tq.all():
            targets_by_driver.setdefault(t.driver_id, []).append(t)

    # 类型 + 上传人字典
    type_ids = {d.type_id for d, _ in filtered_drivers}
    type_map = {t.id: t for t in DriverType.query.filter(DriverType.id.in_(type_ids)).all()} if type_ids else {}
    uploader_ids = set()
    for _, vs in filtered_drivers:
        for v in vs:
            if v.uploaded_by:
                uploader_ids.add(v.uploaded_by)
    uploader_name_map = {}
    if uploader_ids:
        for u in User.query.filter(User.id.in_(uploader_ids)).all():
            uploader_name_map[u.id] = u.realname or u.account

    # G-021 阶段 3: ever_targeted_ids — 哪些 driver_id 曾经有任何 driver_target (含 is_active=False, 含 deleted_at)
    # 用于区分 'archived' (曾用过但现在都停了) vs 'unassigned' (从未指派过)
    ever_targeted_ids = set()
    if filtered_drivers:
        dids_set = [d.id for d, _ in filtered_drivers]
        for (did,) in db.session.query(DriverTarget.driver_id).filter(
            DriverTarget.driver_id.in_(dids_set),
        ).distinct().all():
            ever_targeted_ids.add(did)

    # G-021 阶段 3: running_gateways_by_driver — 每个 driver 当前 running 的网关名列表 (前端 tooltip 用)
    # 复用现有 targets_by_driver (active only), 过滤 status in _RUN_OK
    sa_ids_to_lookup = set()
    for tgts in targets_by_driver.values():
        for tgt in tgts:
            if tgt.status in _RUN_OK:
                sa_ids_to_lookup.add(tgt.edge_sa_id)
    sa_name_map = {}
    if sa_ids_to_lookup:
        for sa in ServiceAccount.query.filter(
            ServiceAccount.id.in_(sa_ids_to_lookup)
        ).all():
            sa_name_map[sa.id] = sa.name
    running_gateways_by_driver = {}
    for did, tgts in targets_by_driver.items():
        names = [sa_name_map[t.edge_sa_id] for t in tgts
                 if t.status in _RUN_OK and t.edge_sa_id in sa_name_map]
        if names:
            running_gateways_by_driver[did] = names

    groups = []
    for d, versions in filtered_drivers:
        t = type_map.get(d.type_id)
        targets = targets_by_driver.get(d.id, [])
        has_target = bool(targets)

        if edge_id and not has_target:
            continue
        if assign_status == 'assigned' and not has_target:
            continue
        if assign_status == 'unassigned' and has_target:
            continue
        running = sum(1 for tgt in targets if tgt.status in _RUN_OK)
        stopped = len(targets) - running
        if running_status == 'running' and (not has_target or stopped > 0):
            continue
        if running_status == 'stopped' and (not has_target or stopped == 0):
            continue

        # G-021 阶段 3: effective_status 4 种值
        # 优先级 running > failed > archived > unassigned
        if running > 0:
            effective_status = 'running'
        elif has_target:
            effective_status = 'failed'   # active target 存在但都没 running
        elif d.id in ever_targeted_ids:
            effective_status = 'archived' # 曾指派过但当前都已暂停
        else:
            effective_status = 'unassigned'

        latest = versions[0] if versions else None
        groups.append({
            'driver_id': d.id,
            'name': d.name,  # 显示名 (Chinese)
            'type_id': d.type_id,
            'type_name': t.name if t else '',
            'type_slug': t.slug if t else '',
            'latest_version': latest.version if latest else None,
            'latest_id': latest.id if latest else None,  # version_id, 前端下载/删除/详情时用
            'version_count': len(versions),
            'application_name': stats.get(d.id, {}).get('application_name'),
            'spring_port': stats.get(d.id, {}).get('spring_port'),
            'device_models': stats.get(d.id, {}).get('device_models') or [],
            'targets_count': len(targets),
            'targets_running': running,
            'targets_stopped': stopped,
            'effective_status': effective_status,                              # G-021
            'running_gateways': running_gateways_by_driver.get(d.id, []),       # G-021
            'assigned': has_target,
            'latest_uploaded_at': latest.uploaded_at.isoformat() if latest and latest.uploaded_at else None,
            'latest_uploaded_by': uploader_name_map.get(latest.uploaded_by) if latest else None,
            'latest_uploaded_by_id': latest.uploaded_by if latest else None,
            'latest_description': latest.description if latest else None,
        })

    groups.sort(key=lambda x: (x['type_name'] or '', x['name']))
    total = len(groups)
    start = (page - 1) * page_size
    paged = groups[start:start + page_size]
    return jsonify({'items': paged, 'total': total, 'page': page, 'page_size': page_size})


@bp.route('/api/drivers/filter-options', methods=['GET'])
@role_required('admin')
def driver_filter_options():
    edges = ServiceAccount.query.filter_by(role='edge_gateway', deleted_at=None) \
        .order_by(ServiceAccount.name.asc()).all()

    types = DriverType.query.filter_by(deleted_at=None).order_by(
        DriverType.sort_order.asc(), DriverType.id.asc()).all()

    versions_rows = db.session.query(DriverVersion.version) \
        .filter(DriverVersion.deleted_at.is_(None)).distinct().all()
    versions = sorted({r[0] for r in versions_rows if r[0]}, reverse=True)

    models_set = set()
    for v in DriverVersion.query.filter(DriverVersion.deleted_at.is_(None)).all():
        for m in (v.device_models or []):
            if m:
                models_set.add(m)

    uploader_id_rows = db.session.query(DriverVersion.uploaded_by) \
        .filter(DriverVersion.deleted_at.is_(None)) \
        .filter(DriverVersion.uploaded_by.isnot(None)).distinct().all()
    uids = [r[0] for r in uploader_id_rows]
    uploaders = []
    if uids:
        for u in User.query.filter(User.id.in_(uids)).all():
            uploaders.append({'id': u.id, 'label': u.realname or u.account})

    return jsonify({
        'edges': [{'id': e.id, 'name': e.name} for e in edges],
        'types': [t.to_dict() for t in types],
        'versions': versions,
        'device_models': sorted(models_set),
        'uploaders': sorted(uploaders, key=lambda x: x['label']),
    })


# ── 按 driver_id 列该驱动下的版本 + 活动指派 (新 UI 主用) ──
@bp.route('/api/drivers/by-id/<int:driver_id>/versions', methods=['GET'])
@role_required('admin')
def list_driver_versions(driver_id):
    """某个具体 Driver (产品身份) 下的所有版本 + 当前活动的指派目标。"""
    drv = Driver.query.filter_by(id=driver_id, deleted_at=None).first_or_404()
    t = DriverType.query.get(drv.type_id)

    versions_q = DriverVersion.query.filter_by(
        driver_id=driver_id, deleted_at=None
    ).order_by(DriverVersion.uploaded_at.desc()).all()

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
        'spring_port': v.spring_port,
        'uploaded_at': v.uploaded_at.isoformat() if v.uploaded_at else None,
        'uploaded_by': v.uploaded_by,
        'uploaded_by_name': uploader_map.get(v.uploaded_by),
    } for v in versions_q]

    # 仅本 driver 的活动指派
    active_targets_q = DriverTarget.query.filter_by(
        driver_id=driver_id, is_active=True, deleted_at=None).all()

    sa_ids = {x.edge_sa_id for x in active_targets_q}
    sa_map = {s.id: s for s in ServiceAccount.query.filter(
        ServiceAccount.id.in_(sa_ids)).all()} if sa_ids else {}
    version_map = {v.id: v for v in versions_q}

    targets = []
    for tg in active_targets_q:
        sa = sa_map.get(tg.edge_sa_id)
        desired = version_map.get(tg.version_id)
        applied = version_map.get(tg.applied_version_id) if tg.applied_version_id else None
        targets.append({
            'id': tg.id,
            'edge_sa_id': tg.edge_sa_id,
            'edge_name': sa.name if sa else None,
            'edge_enabled': sa.enabled if sa else False,
            'desired_version': desired.version if desired else None,
            'applied_version': applied.version if applied else None,
            'status': tg.status,
            'applied_spring_port': tg.applied_spring_port,
            'applied_at': tg.activated_at.isoformat() if tg.activated_at else None,
            'assigned_at': tg.assigned_at.isoformat() if tg.assigned_at else None,
            'last_error': tg.last_error,
            'port_conflict_with': tg.port_conflict_with,
        })
    targets.sort(key=lambda x: (x['edge_name'] or ''))

    return jsonify({
        'driver_id': driver_id,
        'driver_name': drv.name,
        'type_id': drv.type_id,
        'type_name': t.name if t else '',
        'type_slug': t.slug if t else '',
        'versions': versions,
        'targets': targets,
    })


# ── 兼容旧接口: /api/drivers/name/<name>/targets ──
# <name> 解释为 type.slug (迁移后 slug 与旧 driver.name 相等)
@bp.route('/api/drivers/name/<string:name>/targets', methods=['GET'])
@role_required('admin')
def list_driver_name_targets(name):
    """[兼容层] 某类型下的版本历史 + 全部网关派发 (按 type.slug 查找)。

    新 UI 优先用 /api/drivers/by-id/<driver_id>/versions。
    """
    t = _type_by_slug(name)
    if not t:
        return jsonify({'error': 'driver not found', 'name': name}), 404

    drivers_list = Driver.query.filter_by(type_id=t.id, deleted_at=None).all()
    drv_ids = [d.id for d in drivers_list]
    versions_q = DriverVersion.query.filter(
        DriverVersion.driver_id.in_(drv_ids),
        DriverVersion.deleted_at.is_(None),
    ).order_by(DriverVersion.uploaded_at.desc()).all() if drv_ids else []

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
        'spring_port': v.spring_port,
        'uploaded_at': v.uploaded_at.isoformat() if v.uploaded_at else None,
        'uploaded_by': v.uploaded_by,
        'uploaded_by_name': uploader_map.get(v.uploaded_by),
    } for v in versions_q]

    version_map = {v.id: v for v in versions_q}
    active_targets_q = DriverTarget.query.filter_by(
        type_id=t.id, is_active=True, deleted_at=None).all()

    sa_ids = {x.edge_sa_id for x in active_targets_q}
    sa_map = {s.id: s for s in ServiceAccount.query.filter(ServiceAccount.id.in_(sa_ids)).all()} \
        if sa_ids else {}

    targets = []
    for tg in active_targets_q:
        sa = sa_map.get(tg.edge_sa_id)
        desired = version_map.get(tg.version_id)
        applied = version_map.get(tg.applied_version_id) if tg.applied_version_id else None
        targets.append({
            'id': tg.id,
            'edge_sa_id': tg.edge_sa_id,
            'edge_name': sa.name if sa else None,
            'edge_enabled': sa.enabled if sa else False,
            'desired_version': desired.version if desired else None,
            'applied_version': applied.version if applied else None,
            'status': tg.status,
            'applied_spring_port': tg.applied_spring_port,
            'applied_at': tg.activated_at.isoformat() if tg.activated_at else None,
            'assigned_at': tg.assigned_at.isoformat() if tg.assigned_at else None,
            'last_error': tg.last_error,
            'port_conflict_with': tg.port_conflict_with,
        })
    targets.sort(key=lambda x: (x['edge_name'] or ''))

    return jsonify({'name': name, 'versions': versions, 'targets': targets})


@bp.route('/api/drivers/<int:version_id>', methods=['GET'])
@role_required('admin', 'edge_gateway')
def get_driver(version_id):
    """获取单个版本详情 (含 alarm/param)。兼容旧 /api/drivers/<id>。"""
    v = DriverVersion.query.filter_by(id=version_id, deleted_at=None).first_or_404()
    body = v.to_dict(include_counts=True)
    drv = Driver.query.get(v.driver_id)
    t = DriverType.query.get(drv.type_id) if drv else None
    uploader_name = None
    if v.uploaded_by:
        u = User.query.get(v.uploaded_by)
        if u:
            uploader_name = u.realname or u.account
    body.update({
        'driver_id': drv.id if drv else None,
        'name': drv.name if drv else '',
        'type_id': drv.type_id if drv else None,
        'type_name': t.name if t else '',
        'type_slug': t.slug if t else '',
        'uploaded_by_name': uploader_name,
    })
    body['alarms'] = [a.to_dict() for a in
                      DriverAlarmCode.query.filter_by(driver_version_id=v.id).all()]
    body['params'] = [p.to_dict() for p in
                      DriverParam.query.filter_by(driver_version_id=v.id).all()]

    # G-021 阶段 3: 当前生效范围 — 哪些网关在 active 用这个 version
    usage_targets = []
    active_tgts = DriverTarget.query.filter_by(
        version_id=v.id, is_active=True, deleted_at=None,
    ).all()
    if active_tgts:
        sa_ids = {tg.edge_sa_id for tg in active_tgts}
        sa_map = {s.id: s for s in ServiceAccount.query.filter(
            ServiceAccount.id.in_(sa_ids)).all()}
        applied_ids = {tg.applied_version_id for tg in active_tgts
                       if tg.applied_version_id}
        applied_map = {av.id: av for av in DriverVersion.query.filter(
            DriverVersion.id.in_(applied_ids)).all()} if applied_ids else {}
        for tg in active_tgts:
            sa = sa_map.get(tg.edge_sa_id)
            applied = applied_map.get(tg.applied_version_id) if tg.applied_version_id else None
            usage_targets.append({
                'edge_sa_id': tg.edge_sa_id,
                'edge_name': sa.name if sa else None,
                'edge_enabled': sa.enabled if sa else False,
                'desired_version': v.version,
                'applied_version': applied.version if applied else None,
                'status': tg.status,
                'applied_spring_port': tg.applied_spring_port,
                'activated_at': tg.activated_at.isoformat() if tg.activated_at else None,
                'last_error': tg.last_error,
            })
        usage_targets.sort(key=lambda x: (x['edge_name'] or ''))
    body['usage_targets'] = usage_targets
    return jsonify(body)


@bp.route('/api/drivers/<int:version_id>/delete-preview', methods=['GET'])
@role_required('admin')
def delete_driver_preview(version_id):
    """删除版本的影响预检: 返回所有引用该版本的 DriverTarget 行 (含历史)。"""
    v = DriverVersion.query.filter_by(id=version_id, deleted_at=None).first_or_404()
    drv = Driver.query.get(v.driver_id)
    t = DriverType.query.get(drv.type_id) if drv else None

    targets = DriverTarget.query.filter(
        DriverTarget.deleted_at.is_(None),
        or_(DriverTarget.version_id == version_id,
            DriverTarget.applied_version_id == version_id),
    ).all()
    sa_ids = {x.edge_sa_id for x in targets}
    sa_map = {s.id: s for s in ServiceAccount.query.filter(ServiceAccount.id.in_(sa_ids)).all()} \
        if sa_ids else {}
    affected = []
    for tg in targets:
        sa = sa_map.get(tg.edge_sa_id)
        affected.append({
            'target_id': tg.id,
            'edge_sa_id': tg.edge_sa_id,
            'edge_name': sa.name if sa else f'#{tg.edge_sa_id}',
            'status': tg.status,
            'is_active': tg.is_active,
            'desired_match': tg.version_id == version_id,
            'applied_match': tg.applied_version_id == version_id,
        })
    version_count = DriverVersion.query.filter_by(
        driver_id=v.driver_id, deleted_at=None).count()
    return jsonify({
        'driver_id': drv.id if drv else None,
        'name': drv.name if drv else '',
        'type_name': t.name if t else '',
        'version': v.version,
        'is_only_version': version_count == 1,
        'affected_count': len(affected),
        'affected': affected,
    })


@bp.route('/api/drivers/<int:version_id>', methods=['DELETE'])
@role_required('admin')
def delete_driver(version_id):
    """删除版本。默认拒绝被任何 DriverTarget 引用;
    ?force=true 时级联软删所有引用该版本的 DriverTarget。
    删除最后一个活动版本时, 同步软删父 Driver (避免空壳驱动残留在列表)。"""
    v = DriverVersion.query.filter_by(id=version_id, deleted_at=None).first_or_404()
    force = (request.args.get('force') or '').lower() in ('1', 'true', 'yes')
    in_use_q = DriverTarget.query.filter(
        DriverTarget.deleted_at.is_(None),
        or_(DriverTarget.version_id == version_id,
            DriverTarget.applied_version_id == version_id),
    )
    if not force and in_use_q.first():
        return jsonify({'error': 'version still targeted by edges; reassign first'}), 409

    now = _utcnow()
    removed = 0
    if force:
        for tg in in_use_q.all():
            tg.deleted_at = now
            if tg.is_active:
                tg.is_active = False
                tg.deactivated_at = now
            removed += 1

    v.deleted_at = now
    # 若这是该 Driver 的最后一个活动版本, 同步软删 Driver
    sibling_alive = DriverVersion.query.filter(
        DriverVersion.driver_id == v.driver_id,
        DriverVersion.id != v.id,
        DriverVersion.deleted_at.is_(None),
    ).first()
    drv_cleared = False
    if sibling_alive is None:
        drv = Driver.query.get(v.driver_id)
        if drv and drv.deleted_at is None:
            drv.deleted_at = now
            drv_cleared = True

    db.session.commit()
    return jsonify({
        'ok': True, 'unassigned_count': removed,
        'forced': force, 'driver_cleared': drv_cleared,
    })


@bp.route('/api/drivers/<int:version_id>/download', methods=['GET'])
@role_required('admin', 'edge_gateway')
def download_driver(version_id):
    v = DriverVersion.query.filter_by(id=version_id, deleted_at=None).first_or_404()
    drv = Driver.query.get(v.driver_id)
    if not v.file_path or not os.path.isfile(v.file_path):
        logger.error('driver file missing: version_id=%s path=%s', v.id, v.file_path)
        return jsonify({
            'error': 'file missing on server',
            'version_id': v.id,
            'version': v.version,
            'expected_path': v.file_path,
        }), 410
    return send_file(
        os.path.abspath(v.file_path),
        as_attachment=True,
        download_name=f'{(drv.name if drv else "driver")}-{v.version}.zip',
        mimetype='application/zip',
    )


@bp.route('/api/drivers/<int:version_id>/manifest', methods=['GET'])
@role_required('admin', 'edge_gateway')
def driver_manifest(version_id):
    v = DriverVersion.query.filter_by(id=version_id, deleted_at=None).first_or_404()
    drv = Driver.query.get(v.driver_id)
    t = DriverType.query.get(drv.type_id) if drv else None

    xml_drive = {}
    if v.file_path and os.path.isfile(v.file_path):
        try:
            scratch = tempfile.mkdtemp(prefix='drv-manifest-')
            try:
                meta = extract_meta_from_zip(v.file_path, scratch)
                if meta.get('device_xml'):
                    parsed = parse_device_xml(meta['device_xml'])
                    xml_drive = parsed.get('drive', {}) or {}
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
        except Exception:
            pass

    return jsonify({
        'version_id': v.id,
        'driver_id': drv.id if drv else None,
        'name': drv.name if drv else '',
        'type_slug': t.slug if t else '',
        'version': v.version,
        'description': v.description,
        'sha256': v.sha256,
        'spring_port': v.spring_port,
        'application_name': v.application_name,
        'device_models': v.device_models or [],
        'xml_name': xml_drive.get('name') or (drv.name if drv else ''),
        'xml_code': xml_drive.get('code'),
        'unique_key': xml_drive.get('uniqueKey'),
        'driver_version': xml_drive.get('driVersion') or v.version,
        'xml_port': xml_drive.get('port'),
        'drive_type': xml_drive.get('driveType'),
        'xml_description': xml_drive.get('description') or v.description,
        'alarms': [a.to_dict() for a in
                   DriverAlarmCode.query.filter_by(driver_version_id=v.id).all()],
        'params': [p.to_dict() for p in
                   DriverParam.query.filter_by(driver_version_id=v.id).all()],
    })


# ════════════════════════════════════════════════════════════
# 边缘列表 + 槽位管理
# ════════════════════════════════════════════════════════════

@bp.route('/api/edges', methods=['GET'])
@role_required('admin')
def list_edges():
    """所有边缘网关 + 当前 active 指派摘要 (向下兼容旧 targets 形状)。"""
    edges = ServiceAccount.query.filter_by(role='edge_gateway', deleted_at=None) \
        .order_by(ServiceAccount.id).all()
    targets = DriverTarget.query.filter_by(is_active=True, deleted_at=None).all()

    version_ids = {t.version_id for t in targets} | \
                  {t.applied_version_id for t in targets if t.applied_version_id}
    v_map = {v.id: v for v in DriverVersion.query.filter(
        DriverVersion.id.in_(version_ids)).all()} if version_ids else {}
    type_ids = {t.type_id for t in targets}
    t_map = {x.id: x for x in DriverType.query.filter(
        DriverType.id.in_(type_ids)).all()} if type_ids else {}
    drv_ids = {t.driver_id for t in targets}
    d_map = {d.id: d for d in Driver.query.filter(
        Driver.id.in_(drv_ids)).all()} if drv_ids else {}

    by_edge = {}
    for tg in targets:
        by_edge.setdefault(tg.edge_sa_id, []).append(tg)

    out = []
    for e in edges:
        ts = []
        for tg in by_edge.get(e.id, []):
            dtype = t_map.get(tg.type_id)
            drv = d_map.get(tg.driver_id)
            desired = v_map.get(tg.version_id)
            applied = v_map.get(tg.applied_version_id) if tg.applied_version_id else None
            ts.append({
                'id': tg.id,
                'edge_sa_id': tg.edge_sa_id,
                'type_id': tg.type_id,
                'type_name': dtype.name if dtype else '',
                'driver_name': dtype.slug if dtype else '',  # 兼容: 旧 UI 把 driver_name 当 slot 键
                'driver_display_name': drv.name if drv else '',
                'driver_id': tg.driver_id,
                'version_id': tg.version_id,
                'desired_driver_id': tg.version_id,  # 兼容旧字段
                'desired_version': desired.version if desired else None,
                'applied_driver_id': tg.applied_version_id,
                'applied_version': applied.version if applied else None,
                'status': tg.status,
                'assigned_by': tg.assigned_by,
                'assigned_at': tg.assigned_at.isoformat() if tg.assigned_at else None,
                'applied_at': tg.activated_at.isoformat() if tg.activated_at else None,
                'last_error': tg.last_error,
                'applied_spring_port': tg.applied_spring_port,
                'port_conflict_with': tg.port_conflict_with,
            })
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
    """某网关的 active 指派清单 (兼容旧接口)。"""
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway',
                                        deleted_at=None).first_or_404()
    targets = DriverTarget.query.filter_by(
        edge_sa_id=sa.id, is_active=True, deleted_at=None).all()

    version_ids = {t.version_id for t in targets} | \
                  {t.applied_version_id for t in targets if t.applied_version_id}
    v_map = {v.id: v for v in DriverVersion.query.filter(
        DriverVersion.id.in_(version_ids)).all()} if version_ids else {}
    type_ids = {t.type_id for t in targets}
    t_map = {x.id: x for x in DriverType.query.filter(
        DriverType.id.in_(type_ids)).all()} if type_ids else {}

    out = []
    for tg in targets:
        dtype = t_map.get(tg.type_id)
        desired = v_map.get(tg.version_id)
        applied = v_map.get(tg.applied_version_id) if tg.applied_version_id else None
        out.append({
            'id': tg.id,
            'edge_sa_id': tg.edge_sa_id,
            'type_id': tg.type_id,
            'type_name': dtype.name if dtype else '',
            'driver_name': dtype.slug if dtype else '',
            'driver_id': tg.driver_id,
            'version_id': tg.version_id,
            'desired_driver_id': tg.version_id,
            'desired_version': desired.version if desired else None,
            'applied_driver_id': tg.applied_version_id,
            'applied_version': applied.version if applied else None,
            'status': tg.status,
            'last_error': tg.last_error,
            'applied_spring_port': tg.applied_spring_port,
            'port_conflict_with': tg.port_conflict_with,
            'applied_at': tg.activated_at.isoformat() if tg.activated_at else None,
            'assigned_at': tg.assigned_at.isoformat() if tg.assigned_at else None,
        })
    return jsonify(out)


@bp.route('/api/edges/<int:sa_id>/slots/<int:type_id>/history', methods=['GET'])
@role_required('admin')
def slot_history(sa_id, type_id):
    """某槽位的全部指派历史 (含已停用), 按 assigned_at desc。"""
    ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway',
                                   deleted_at=None).first_or_404()
    DriverType.query.filter_by(id=type_id, deleted_at=None).first_or_404()
    rows = DriverTarget.query.filter_by(
        edge_sa_id=sa_id, type_id=type_id, deleted_at=None,
    ).order_by(DriverTarget.assigned_at.desc()).all()

    version_ids = {r.version_id for r in rows} | \
                  {r.applied_version_id for r in rows if r.applied_version_id}
    v_map = {v.id: v for v in DriverVersion.query.filter(
        DriverVersion.id.in_(version_ids)).all()} if version_ids else {}
    drv_ids = {r.driver_id for r in rows}
    d_map = {d.id: d for d in Driver.query.filter(
        Driver.id.in_(drv_ids)).all()} if drv_ids else {}

    out = []
    for r in rows:
        desired = v_map.get(r.version_id)
        drv = d_map.get(r.driver_id)
        out.append({
            'id': r.id,
            'is_active': r.is_active,
            'driver_id': r.driver_id,
            'driver_name': drv.name if drv else '',
            'version_id': r.version_id,
            'version': desired.version if desired else None,
            'version_description': desired.description if desired else None,
            'status': r.status,
            'last_error': r.last_error,
            'assigned_at': r.assigned_at.isoformat() if r.assigned_at else None,
            'activated_at': r.activated_at.isoformat() if r.activated_at else None,
            'deactivated_at': r.deactivated_at.isoformat() if r.deactivated_at else None,
        })
    return jsonify({'items': out})


@bp.route('/api/edges/<int:sa_id>/slots/<int:type_id>/assign', methods=['POST'])
@role_required('admin')
def slot_assign(sa_id, type_id):
    """指派一个版本到某槽位。

    body: {driver_id, version_id, activate?: bool}
      - activate=true  (默认, 保持向后兼容): 新行 is_active=True, 旧 active 降为 inactive
      - activate=false (G-020 阶段 2 新增): 仅指派为 staged, 不激活, 不影响现有 active

    若 (slot, version_id) 已存在则复用该行 (复活 deleted_at, 重置 status);
    否则新建。
    """
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway',
                                        deleted_at=None).first_or_404()
    t = DriverType.query.filter_by(id=type_id, deleted_at=None).first_or_404()
    data = request.get_json(silent=True) or {}
    driver_id = data.get('driver_id')
    version_id = data.get('version_id')
    activate = data.get('activate', True)   # G-020: 默认 true 保持向后兼容
    if not driver_id or not version_id:
        return jsonify({'error': 'driver_id and version_id required'}), 400

    drv = Driver.query.filter_by(id=driver_id, deleted_at=None).first()
    if not drv or drv.type_id != type_id:
        return jsonify({'error': 'driver not in this type'}), 400
    v = DriverVersion.query.filter_by(id=version_id, deleted_at=None).first()
    if not v or v.driver_id != driver_id:
        return jsonify({'error': 'version not in this driver'}), 400

    now = _utcnow()

    # 仅当 activate=True 时降级旧 active; 否则保留现有 active 不动
    if activate:
        old_active = _active_target(sa.id, type_id)
        if old_active and old_active.version_id != version_id:
            old_active.is_active = False
            old_active.deactivated_at = now

    # 找或建目标行
    existing = DriverTarget.query.filter_by(
        edge_sa_id=sa.id, type_id=type_id, version_id=version_id, deleted_at=None,
    ).first()
    if existing:
        existing.assigned_by = _current_user_id()
        existing.assigned_at = now
        if activate:
            existing.is_active = True
            existing.activated_at = now
            existing.deactivated_at = None
            existing.status = 'pending'
            existing.last_error = None
        # activate=False 且 existing 当前已 active: 保持 active 不动 (重复 staged 无效)
        # activate=False 且 existing 当前 staged: 仅更新 assigned_at, status 不变
        tgt = existing
    else:
        tgt = DriverTarget(
            edge_sa_id=sa.id,
            type_id=type_id,
            driver_id=driver_id,
            version_id=version_id,
            is_active=activate,
            status='pending' if activate else 'staged',
            assigned_by=_current_user_id(),
            assigned_at=now,
            activated_at=now if activate else None,
        )
        db.session.add(tgt)

    db.session.commit()
    return jsonify({
        'id': tgt.id,
        'type_id': type_id,
        'type_slug': t.slug,
        'driver_id': driver_id,
        'version_id': version_id,
        'is_active': tgt.is_active,
        'status': tgt.status,
    })


@bp.route('/api/edges/<int:sa_id>/slots/<int:type_id>/activate/<int:target_id>', methods=['POST'])
@role_required('admin')
def slot_activate(sa_id, type_id, target_id):
    """从历史中激活某条已指派记录 (等同于 slot_assign 但不新建版本行)。"""
    ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway',
                                   deleted_at=None).first_or_404()
    DriverType.query.filter_by(id=type_id, deleted_at=None).first_or_404()
    tgt = DriverTarget.query.filter_by(
        id=target_id, edge_sa_id=sa_id, type_id=type_id, deleted_at=None).first_or_404()

    now = _utcnow()
    old_active = _active_target(sa_id, type_id)
    if old_active and old_active.id != tgt.id:
        old_active.is_active = False
        old_active.deactivated_at = now

    tgt.is_active = True
    tgt.activated_at = now
    tgt.deactivated_at = None
    tgt.status = 'pending'
    tgt.last_error = None
    db.session.commit()
    return jsonify({'ok': True, 'active_target_id': tgt.id})


@bp.route('/api/edges/<int:sa_id>/slots/<int:type_id>', methods=['DELETE'])
@role_required('admin')
def slot_clear(sa_id, type_id):
    """清空整个槽位 (所有历史软删)。"""
    ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway',
                                   deleted_at=None).first_or_404()
    now = _utcnow()
    count = 0
    for tg in DriverTarget.query.filter_by(
        edge_sa_id=sa_id, type_id=type_id, deleted_at=None,
    ).all():
        tg.deleted_at = now
        if tg.is_active:
            tg.is_active = False
            tg.deactivated_at = now
        count += 1
    db.session.commit()
    return jsonify({'ok': True, 'removed': count})


@bp.route('/api/edges/<int:sa_id>/slots/<int:type_id>/targets/<int:target_id>', methods=['DELETE'])
@role_required('admin')
def slot_remove_target(sa_id, type_id, target_id):
    """从槽位历史中删除一条 (若是 active, 则槽位变空)。"""
    tgt = DriverTarget.query.filter_by(
        id=target_id, edge_sa_id=sa_id, type_id=type_id, deleted_at=None).first_or_404()
    now = _utcnow()
    tgt.deleted_at = now
    if tgt.is_active:
        tgt.is_active = False
        tgt.deactivated_at = now
    db.session.commit()
    return jsonify({'ok': True})


# ── 兼容旧指派接口 (<driver_name> 解释为 type.slug) ──

@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>', methods=['PUT'])
@role_required('admin')
def assign_target_by_slug(sa_id, driver_name):
    """[兼容层] 旧 PUT, body: {desired_driver_id (= version_id), driver_id?}

    要求 type.slug = driver_name; 若 driver_id 未传, 通过版本反查。
    """
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway',
                                        deleted_at=None).first_or_404()
    t = _type_by_slug(driver_name)
    if not t:
        return jsonify({'error': f'type slug "{driver_name}" not found'}), 404

    data = request.get_json(silent=True) or {}
    version_id = data.get('desired_driver_id') or data.get('version_id')
    driver_id = data.get('driver_id')

    if not version_id:
        return jsonify({'error': 'desired_driver_id (version_id) required'}), 400

    v = DriverVersion.query.filter_by(id=version_id, deleted_at=None).first()
    if not v:
        return jsonify({'error': 'version not found'}), 404

    if not driver_id:
        driver_id = v.driver_id

    drv = Driver.query.filter_by(id=driver_id, deleted_at=None).first()
    if not drv or drv.type_id != t.id:
        return jsonify({'error': 'version not in this type'}), 400

    # 复用 slot_assign 逻辑
    now = _utcnow()
    old_active = _active_target(sa.id, t.id)
    if old_active:
        old_active.is_active = False
        old_active.deactivated_at = now

    existing = DriverTarget.query.filter_by(
        edge_sa_id=sa.id, type_id=t.id, version_id=version_id, deleted_at=None,
    ).first()
    if existing:
        existing.is_active = True
        existing.activated_at = now
        existing.deactivated_at = None
        existing.driver_id = driver_id
        existing.status = 'pending'
        existing.last_error = None
        existing.assigned_by = _current_user_id()
        existing.assigned_at = now
        tgt = existing
    else:
        tgt = DriverTarget(
            edge_sa_id=sa.id, type_id=t.id, driver_id=driver_id,
            version_id=version_id, is_active=True, status='pending',
            assigned_by=_current_user_id(), assigned_at=now, activated_at=now,
        )
        db.session.add(tgt)
    db.session.commit()

    return jsonify({
        'id': tgt.id,
        'driver_name': t.slug,
        'type_id': t.id,
        'desired_driver_id': version_id,
        'desired_version': v.version,
        'status': tgt.status,
        'applied_driver_id': tgt.applied_version_id,
    })


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>/retry', methods=['POST'])
@role_required('admin')
def retry_target(sa_id, driver_name):
    t = _type_by_slug(driver_name)
    if not t:
        return jsonify({'error': 'type not found'}), 404
    tgt = _active_target(sa_id, t.id)
    if not tgt:
        return jsonify({'error': 'no active target'}), 404
    tgt.status = 'pending'
    tgt.last_error = None
    tgt.assigned_at = _utcnow()
    db.session.commit()
    return jsonify({'ok': True, 'target_id': tgt.id})


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>', methods=['DELETE'])
@role_required('admin')
def unassign_target(sa_id, driver_name):
    """[兼容层] 取消 active 指派 (不清空历史, 相当于 deactivate)。"""
    t = _type_by_slug(driver_name)
    if not t:
        return jsonify({'ok': True, 'note': 'type not found'})
    tgt = _active_target(sa_id, t.id)
    if not tgt:
        return jsonify({'ok': True, 'note': 'no active target'})
    tgt.is_active = False
    tgt.deactivated_at = _utcnow()
    db.session.commit()
    return jsonify({'ok': True})


# ── 运行态命令: 代理到边缘 ──
def _edge_base_url(sa):
    override = os.getenv('EDGE_API_URL')
    if override:
        return override.rstrip('/')
    host = sa.last_used_ip or 'host.docker.internal'
    if host.startswith('172.') or host == '127.0.0.1':
        host = 'host.docker.internal'
    port = os.getenv('EDGE_API_PORT', '5000')
    return f'http://{host}:{port}'


def _proxy_cmd(sa_id, driver_name, action):
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway',
                                        deleted_at=None).first_or_404()
    t = _type_by_slug(driver_name)
    if not t:
        return jsonify({'error': 'type not found'}), 404
    tgt = _active_target(sa.id, t.id)
    if not tgt:
        return jsonify({'error': 'no active target'}), 404

    url = f'{_edge_base_url(sa)}/api/drivers/by-name/{driver_name}/{action}'
    try:
        r = requests.post(url, timeout=10)
    except requests.RequestException as e:
        logger.warning('edge %s %s %s failed: %s', sa.id, driver_name, action, e)
        return jsonify({'error': f'edge unreachable: {e}'}), 502
    body = r.json() if r.headers.get('content-type', '').startswith('application/json') \
        else {'raw': r.text}
    if r.ok:
        new_status = body.get('status')
        if new_status:
            tgt.status = new_status
            db.session.commit()
    return jsonify(body), r.status_code


@bp.route('/api/edges/<int:sa_id>/ops/restart', methods=['POST'])
@role_required('admin')
def restart_edge_gateway(sa_id):
    """远程重启边缘网关容器 (gunicorn SIGTERM + docker 自动拉起)。"""
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway',
                                        deleted_at=None).first_or_404()
    url = f'{_edge_base_url(sa)}/api/ops/restart-self'
    try:
        r = requests.post(url, timeout=10)
    except requests.RequestException as e:
        logger.warning('restart edge %s failed: %s', sa.id, e)
        return jsonify({'error': f'edge unreachable: {e}'}), 502
    body = r.json() if r.headers.get('content-type', '').startswith('application/json') \
        else {'raw': r.text}
    return jsonify(body), r.status_code


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>/start', methods=['POST'])
@role_required('admin')
def start_target(sa_id, driver_name):
    return _proxy_cmd(sa_id, driver_name, 'start')


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>/stop', methods=['POST'])
@role_required('admin')
def stop_target(sa_id, driver_name):
    return _proxy_cmd(sa_id, driver_name, 'stop')


@bp.route('/api/edges/<int:sa_id>/targets/<driver_name>/restart', methods=['POST'])
@role_required('admin')
def restart_target(sa_id, driver_name):
    return _proxy_cmd(sa_id, driver_name, 'restart')


# ════════════════════════════════════════════════════════════
# 边缘自取 (edge_gateway) — 兼容旧契约
# ════════════════════════════════════════════════════════════

@bp.route('/api/drivers/me/targets', methods=['GET'])
@role_required('edge_gateway')
def my_targets():
    """边缘问"我该装哪些驱动哪个版本"。只返回 active 的。

    返回字段兼容旧契约: driver_name = type.slug, desired_driver_id = version_id。
    """
    claims = get_jwt() or {}
    sa_id = claims.get('sa_id')
    targets = DriverTarget.query.filter_by(
        edge_sa_id=sa_id, is_active=True, deleted_at=None).all()

    version_ids = {t.version_id for t in targets}
    v_map = {v.id: v for v in DriverVersion.query.filter(
        DriverVersion.id.in_(version_ids)).all()} if version_ids else {}
    type_ids = {t.type_id for t in targets}
    t_map = {x.id: x for x in DriverType.query.filter(
        DriverType.id.in_(type_ids)).all()} if type_ids else {}

    out = []
    for tg in targets:
        v = v_map.get(tg.version_id)
        t = t_map.get(tg.type_id)
        if v is None or v.deleted_at is not None or t is None or t.deleted_at is not None:
            continue
        out.append({
            'driver_name': t.slug,
            'desired_driver_id': v.id,   # 旧边缘契约: 这是"版本唯一 id",语义等同 version.id
            'desired_version': v.version,
            'sha256': v.sha256,
            'spring_port': v.spring_port,
            'applied_driver_id': tg.applied_version_id,
            'status': tg.status,
        })
    return jsonify(out)


@bp.route('/api/drivers/me/report-status', methods=['POST'])
@role_required('edge_gateway')
@log_edge_inbound
def report_status():
    """边缘上报装载结果 {driver_name (=slug), applied_driver_id (=version_id), status, ...}"""
    claims = get_jwt() or {}
    sa_id = claims.get('sa_id')
    data = request.get_json(silent=True) or {}
    driver_name = data.get('driver_name')
    if not driver_name:
        return jsonify({'error': 'driver_name required'}), 400

    t = _type_by_slug(driver_name)
    if not t:
        return jsonify({'error': f'type slug "{driver_name}" not found'}), 404

    tgt = _active_target(sa_id, t.id)
    if not tgt:
        return jsonify({'error': 'no active target for this slot'}), 404

    tgt.applied_version_id = data.get('applied_driver_id')
    tgt.activated_at = _utcnow()
    tgt.status = data.get('status') or 'active'
    tgt.last_error = data.get('last_error')
    tgt.applied_spring_port = data.get('applied_spring_port')
    tgt.port_conflict_with = data.get('port_conflict_with')
    db.session.commit()
    return jsonify({'ok': True, 'target_id': tgt.id})


# ── 驱动告警码字典 (2026-05-22) ─────────────────────────────────
# 按 device_type → driver_version 两级分组返回所有活驱动的告警码,
# 配合前端 AlarmRuleTemplates.vue "驱动告警码字典" tab.

@bp.route('/api/driver_alarm_codes/groups', methods=['GET'])
@role_required('admin', 'super_admin')
def driver_alarm_codes_groups():
    """按 device_type → version 两级分组返回所有活驱动的告警码."""
    rows = db.session.query(
        DriverType.id, DriverType.name, DriverType.slug,
        Driver.id, Driver.name,
        DriverVersion.id, DriverVersion.version,
    ).join(Driver, Driver.type_id == DriverType.id) \
     .join(DriverVersion, DriverVersion.driver_id == Driver.id) \
     .filter(
        DriverType.deleted_at.is_(None),
        Driver.deleted_at.is_(None),
        DriverVersion.deleted_at.is_(None),
     ).order_by(DriverType.sort_order, DriverType.id, Driver.id, DriverVersion.id).all()

    # 标准化映射 (2026-05-22): 已映射 standard_code 的驱动码, level/category 优先取
    # alarm_codes (平台标准码), 让 "源头从告警规则归一到平台标准码".
    from app.models.alarm import AlarmCode
    std_map = {ac.code: ac for ac in AlarmCode.query.all()}

    type_index = {}
    for tid, tname, tslug, did, dname, vid, ver in rows:
        bucket = type_index.setdefault(tid, {
            'device_type_id': tid,
            'device_type': tname,
            'device_type_slug': tslug,
            'versions': [],
            '_seen_versions': set(),
        })
        if vid in bucket['_seen_versions']:
            continue
        bucket['_seen_versions'].add(vid)
        codes = []
        for dac in (DriverAlarmCode.query.filter_by(driver_version_id=vid)
                    .order_by(DriverAlarmCode.code).all()):
            d = dac.to_dict()
            std = std_map.get(dac.standard_code) if dac.standard_code else None
            if std:
                d['level'] = std.level or d.get('level')
                d['category'] = std.category or d.get('category')
                d['standard_code_name'] = std.name
            codes.append(d)
        bucket['versions'].append({
            'id': vid,
            'driver_id': did,
            'driver_name': dname,
            'version': ver,
            'codes': codes,
        })

    out = []
    for tid in sorted(type_index.keys()):
        b = type_index[tid]
        b.pop('_seen_versions', None)
        out.append(b)
    return jsonify(out)


@bp.route('/api/driver_alarm_codes/<int:dac_id>', methods=['PATCH'])
@role_required('admin', 'super_admin')
def patch_driver_alarm_code(dac_id):
    """更新 driver_alarm_codes 单行 (standard_code 主用, name/level/category 兼容)."""
    from app.models.alarm import AlarmCode
    dac = DriverAlarmCode.query.get(dac_id)
    if not dac:
        return jsonify({'error': 'not_found'}), 404
    data = request.get_json(silent=True) or {}

    if 'standard_code' in data:
        sc = data['standard_code']
        if sc in (None, ''):
            dac.standard_code = None
        else:
            sc = str(sc).strip()
            if not AlarmCode.query.filter_by(code=sc).first():
                return jsonify({'error': 'invalid_standard_code',
                                'message': f'平台标准码 {sc} 不存在'}), 400
            dac.standard_code = sc
    if 'name' in data and data['name']:
        dac.name = str(data['name']).strip()[:128]
    if 'level' in data:
        lv = data['level']
        dac.level = str(lv).strip()[:16] if lv else None
    if 'category' in data:
        cat = data['category']
        dac.category = str(cat).strip()[:16] if cat else None

    db.session.commit()
    return jsonify(dac.to_dict())
