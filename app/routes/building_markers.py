from flask import Blueprint, request, jsonify, abort
from app.extensions import db
from app.models import BuildingMarker, IconAsset, Floor
from app.utils.auth import login_required

bp = Blueprint("building_markers", __name__)


@bp.route("/api/floors/<int:floor_id>/building-markers", methods=["GET"])
def list_floor_markers(floor_id):
    Floor.query.get_or_404(floor_id)
    items = BuildingMarker.query.filter_by(
        floor_id=floor_id, location_mode='indoor'
    ).order_by(BuildingMarker.id).all()
    return jsonify({"items": [m.to_dict() for m in items]})


# Sprint 2.5: outdoor 标识物列表 (按 project_id 过滤)
@bp.route("/api/projects/<int:project_id>/outdoor-building-markers", methods=["GET"])
def list_project_outdoor_markers(project_id):
    items = BuildingMarker.query.filter_by(
        project_id=project_id, location_mode='outdoor'
    ).order_by(BuildingMarker.id).all()
    return jsonify({"items": [m.to_dict() for m in items]})


@bp.route("/api/building-markers", methods=["POST"])
@login_required
def create_marker():
    data = request.get_json() or {}
    icon_asset_id = data.get("icon_asset_id")
    if icon_asset_id is None:
        abort(400, "icon_asset_id required")
    IconAsset.query.get_or_404(int(icon_asset_id))
    mode = data.get("location_mode") or 'indoor'

    if mode == 'indoor':
        floor_id = data.get("floor_id")
        x = data.get("indoor_pos_x")
        y = data.get("indoor_pos_y")
        if floor_id is None or x is None or y is None:
            abort(400, "indoor 模式: floor_id, indoor_pos_x/y 必填")
        Floor.query.get_or_404(int(floor_id))
        m = BuildingMarker(
            floor_id=int(floor_id),
            icon_asset_id=int(icon_asset_id),
            name=data.get("name"),
            indoor_pos_x=float(x),
            indoor_pos_y=float(y),
            rotation_deg=float(data.get("rotation_deg", 0)),
            direction=data.get("direction"),
            capacity=data.get("capacity"),
            notes=data.get("notes"),
            location_mode='indoor',
        )
    else:  # outdoor
        project_id = data.get("project_id")
        outdoor_pos = data.get("outdoor_pos") or []
        if project_id is None:
            abort(400, "outdoor 模式: project_id 必填")
        if len(outdoor_pos) != 2 or outdoor_pos[0] is None or outdoor_pos[1] is None:
            abort(400, "outdoor 模式: outdoor_pos [lng, lat] 必填")
        m = BuildingMarker(
            floor_id=None,
            icon_asset_id=int(icon_asset_id),
            name=data.get("name"),
            indoor_pos_x=None,
            indoor_pos_y=None,
            rotation_deg=float(data.get("rotation_deg", 0)),
            direction=data.get("direction"),
            capacity=data.get("capacity"),
            notes=data.get("notes"),
            location_mode='outdoor',
            project_id=int(project_id),
            outdoor_pos_lng=float(outdoor_pos[0]),
            outdoor_pos_lat=float(outdoor_pos[1]),
        )
    db.session.add(m)
    db.session.commit()
    return jsonify(m.to_dict()), 201


@bp.route("/api/building-markers/<int:mid>", methods=["PUT"])
@login_required
def update_marker(mid):
    m = BuildingMarker.query.get_or_404(mid)
    data = request.get_json() or {}
    for k in ("name", "rotation_deg", "direction", "capacity", "notes"):
        if k in data:
            setattr(m, k, data[k])
    # 室内坐标更新
    if "indoor_pos_x" in data:
        m.indoor_pos_x = data["indoor_pos_x"]
    if "indoor_pos_y" in data:
        m.indoor_pos_y = data["indoor_pos_y"]
    # 室外坐标更新 (outdoor_pos: [lng, lat])
    if "outdoor_pos" in data:
        op = data["outdoor_pos"]
        if op is None or len(op) != 2:
            m.outdoor_pos_lng = None
            m.outdoor_pos_lat = None
        else:
            m.outdoor_pos_lng = op[0]
            m.outdoor_pos_lat = op[1]
    if "icon_asset_id" in data:
        IconAsset.query.get_or_404(int(data["icon_asset_id"]))
        m.icon_asset_id = int(data["icon_asset_id"])
    if "floor_id" in data:
        if data["floor_id"] is None:
            m.floor_id = None
        else:
            Floor.query.get_or_404(int(data["floor_id"]))
            m.floor_id = int(data["floor_id"])
    if "project_id" in data:
        m.project_id = data["project_id"]
    # location_mode 切换 — 互斥清反向字段
    if "location_mode" in data:
        new_mode = data["location_mode"]
        m.location_mode = new_mode
        if new_mode == 'indoor':
            m.outdoor_pos_lng = None
            m.outdoor_pos_lat = None
        elif new_mode == 'outdoor':
            m.floor_id = None
            m.indoor_pos_x = None
            m.indoor_pos_y = None
    db.session.commit()
    return jsonify(m.to_dict())


@bp.route("/api/building-markers/<int:mid>", methods=["DELETE"])
@login_required
def delete_marker(mid):
    m = BuildingMarker.query.get_or_404(mid)
    db.session.delete(m)
    db.session.commit()
    return "", 204
