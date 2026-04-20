import os
from flask import Blueprint, jsonify, send_file, abort, current_app, request
from app.models import Area, Personnel, Device, ProductType

bp = Blueprint('static_files', __name__)


def _project_root():
    return os.path.dirname(current_app.root_path)


def _vue_dist():
    return os.path.join(_project_root(), 'frontend', 'dist')


def _has_vue():
    return os.path.isfile(os.path.join(_vue_dist(), 'index.html'))


@bp.route('/')
def index():
    if _has_vue():
        return send_file(os.path.join(_vue_dist(), 'index.html'))
    return send_file(os.path.join(_project_root(), 'login.html'))


@bp.route('/<path:filename>')
def serve_file(filename):
    # Vue frontend assets (js/css/images)
    if _has_vue():
        vue_path = os.path.join(_vue_dist(), filename)
        if os.path.isfile(vue_path):
            return send_file(vue_path)
    # Legacy demo HTML files
    full = os.path.join(_project_root(), filename)
    if os.path.isfile(full):
        return send_file(full)
    # Vue SPA fallback: non-API, non-file routes → index.html
    if _has_vue() and not filename.startswith('api/') and not filename.startswith('uploads/'):
        return send_file(os.path.join(_vue_dist(), 'index.html'))
    abort(404)


@bp.route('/api/map-data', methods=['GET'])
def map_data():
    project_id = request.args.get('project_id', type=int)

    areas_q = Area.query.filter(Area.deleted_at.is_(None))
    personnel_q = Personnel.query.filter(Personnel.deleted_at.is_(None))
    devices_q = Device.query.filter(Device.deleted_at.is_(None))
    if project_id is not None:
        areas_q = areas_q.filter_by(project_id=project_id)
        personnel_q = personnel_q.filter_by(project_id=project_id)
        devices_q = devices_q.filter_by(project_id=project_id)

    areas = areas_q.order_by(Area.sort_order, Area.id).all()
    # Scope nested floors to the same project when filtering,
    # skip soft-deleted floors.
    areas_out = []
    for a in areas:
        d = a.to_dict(include_floors=False)
        active_floors = [f for f in a.floors if f.deleted_at is None]
        if project_id is not None:
            d['floors'] = [f.to_dict() for f in active_floors if f.project_id == project_id]
        else:
            d['floors'] = [f.to_dict() for f in active_floors]
        areas_out.append(d)

    return jsonify({
        'areas': areas_out,
        'personnel': [p.to_dict() for p in personnel_q.all()],
        'devices': [d.to_dict() for d in devices_q.all()],
        'product_types': [pt.to_dict() for pt in
                          ProductType.query.filter(ProductType.deleted_at.is_(None)).all()],
    })
