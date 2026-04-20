"""Recording management CRUD + file upload."""

import os
from datetime import datetime, timezone

from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import Device, Personnel
from app.models.recording import Recording
from app.utils.auth import login_required, role_required
from app.utils.comm_log_hook import log_edge_inbound

bp = Blueprint('recordings', __name__)

UPLOAD_DIR = 'uploads/recordings'
ALLOWED_EXT = {'wav', 'mp3', 'ogg', 'flac', 'aac', 'm4a', 'wma'}


def _utcnow():
    return datetime.now(timezone.utc)


def _allowed(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXT


def _build_device_map(items):
    dids = {i.device_id for i in items if i.device_id}
    if not dids:
        return {}
    return {d.id: d for d in Device.query.filter(Device.id.in_(dids)).all()}


def _build_personnel_map(items):
    pids = {i.personnel_id for i in items if i.personnel_id}
    if not pids:
        return {}
    return {p.id: p for p in Personnel.query.filter(Personnel.id.in_(pids)).all()}


# ── List ─────────────────────────────────────────────────────

@bp.route('/api/recordings', methods=['GET'])
@login_required
def list_recordings():
    q = Recording.query

    project_id = request.args.get('project_id', type=int)
    if project_id is not None:
        q = q.filter(Recording.project_id == project_id)

    device_id = request.args.get('device_id', type=int)
    if device_id is not None:
        q = q.filter(Recording.device_id == device_id)

    personnel_id = request.args.get('personnel_id', type=int)
    if personnel_id is not None:
        q = q.filter(Recording.personnel_id == personnel_id)

    call_type = request.args.get('call_type', type=int)
    if call_type is not None:
        q = q.filter(Recording.call_type == call_type)

    tag = request.args.get('tag')
    if tag:
        q = q.filter(Recording.tag == tag)

    since = request.args.get('since')
    if since:
        q = q.filter(Recording.start_time >= since)
    until = request.args.get('until')
    if until:
        q = q.filter(Recording.start_time <= until)

    keyword = request.args.get('q', '').strip()
    if keyword:
        like = f'%{keyword}%'
        q = q.filter(db.or_(Recording.file_name.ilike(like), Recording.tag.ilike(like)))

    q = q.order_by(Recording.start_time.desc().nullslast(), Recording.created_at.desc())
    page = max(1, request.args.get('page', 1, type=int))
    page_size = min(200, max(1, request.args.get('page_size', 20, type=int)))
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    dev_map = _build_device_map(items)
    p_map = _build_personnel_map(items)

    return jsonify({
        'items': [r.to_dict(device_map=dev_map, personnel_map=p_map) for r in items],
        'total': total,
        'page': page,
        'page_size': page_size,
    })


# ── Detail ───────────────────────────────────────────────────

@bp.route('/api/recordings/<int:rid>', methods=['GET'])
@login_required
def get_recording(rid):
    rec = Recording.query.get_or_404(rid)
    dev_map = {rec.device_id: Device.query.get(rec.device_id)} if rec.device_id else {}
    p_map = {rec.personnel_id: Personnel.query.get(rec.personnel_id)} if rec.personnel_id else {}
    dev_map = {k: v for k, v in dev_map.items() if v}
    p_map = {k: v for k, v in p_map.items() if v}
    return jsonify(rec.to_dict(device_map=dev_map, personnel_map=p_map))


# ── Upload / Create ──────────────────────────────────────────

@bp.route('/api/recordings', methods=['POST'])
@role_required('admin', 'service', 'edge_gateway')
@log_edge_inbound
def create_recording():
    """Upload an audio file and create a recording record.

    Content-Type: multipart/form-data
      file         (required) audio blob; filename ext ∈ .wav/.mp3/.ogg/.flac/.aac/.m4a/.wma
      device_id    (optional) int
      personnel_id (optional) int
      call_type    (optional) int, default 0
      duration     (optional) int seconds
      start_time   (optional) ISO 8601
      over_time    (optional) ISO 8601
      tag          (optional) str
    """
    f = request.files.get('file')
    if not f:
        return jsonify({'error': 'multipart field "file" required'}), 400
    if not _allowed(f.filename):
        return jsonify({
            'error': '不支持的音频格式,需 wav/mp3/ogg/flac/aac/m4a/wma',
            'got_filename': f.filename,
        }), 400

    # Ensure upload dir
    upload_path = os.path.join(current_app.root_path, '..', UPLOAD_DIR)
    os.makedirs(upload_path, exist_ok=True)

    # Unique filename
    ext = f.filename.rsplit('.', 1)[1].lower()
    ts = _utcnow().strftime('%Y%m%d%H%M%S%f')
    safe_name = f'{ts}.{ext}'
    full_path = os.path.join(upload_path, safe_name)
    f.save(full_path)
    file_size = os.path.getsize(full_path)

    # Parse form fields
    device_id = request.form.get('device_id', type=int)
    personnel_id = request.form.get('personnel_id', type=int)
    call_type = request.form.get('call_type', 0, type=int)
    duration = request.form.get('duration', type=int)
    tag = request.form.get('tag', '')

    start_time = None
    if request.form.get('start_time'):
        try:
            start_time = datetime.fromisoformat(request.form['start_time'])
        except ValueError:
            pass

    over_time = None
    if request.form.get('over_time'):
        try:
            over_time = datetime.fromisoformat(request.form['over_time'])
        except ValueError:
            pass

    rec = Recording(
        device_id=device_id,
        personnel_id=personnel_id,
        call_type=call_type,
        duration=duration,
        start_time=start_time,
        over_time=over_time,
        file_name=safe_name,
        file_size=file_size,
        tag=tag,
    )
    db.session.add(rec)
    db.session.commit()
    return jsonify(rec.to_dict()), 201


# ── Delete ───────────────────────────────────────────────────

@bp.route('/api/recordings/<int:rid>', methods=['DELETE'])
@login_required
def delete_recording(rid):
    rec = Recording.query.get_or_404(rid)
    # Remove file
    upload_path = os.path.join(current_app.root_path, '..', UPLOAD_DIR, rec.file_name)
    if rec.file_name and os.path.exists(upload_path):
        os.remove(upload_path)
    db.session.delete(rec)
    db.session.commit()
    return jsonify({'ok': True})
