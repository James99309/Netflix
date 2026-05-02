from flask import Blueprint, request, jsonify, abort
from app.extensions import db
from app.models import BuildingMarker, IconAsset, Floor
from app.utils.auth import login_required

bp = Blueprint("building_markers", __name__)


@bp.route("/api/floors/<int:floor_id>/building-markers", methods=["GET"])
def list_floor_markers(floor_id):
    Floor.query.get_or_404(floor_id)
    items = BuildingMarker.query.filter_by(floor_id=floor_id).order_by(BuildingMarker.id).all()
    return jsonify({"items": [m.to_dict() for m in items]})


@bp.route("/api/building-markers", methods=["POST"])
@login_required
def create_marker():
    data = request.get_json() or {}
    floor_id = data.get("floor_id")
    icon_asset_id = data.get("icon_asset_id")
    x = data.get("indoor_pos_x")
    y = data.get("indoor_pos_y")
    if floor_id is None or icon_asset_id is None or x is None or y is None:
        abort(400, "floor_id, icon_asset_id, indoor_pos_x, indoor_pos_y 必填")
    Floor.query.get_or_404(int(floor_id))
    IconAsset.query.get_or_404(int(icon_asset_id))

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
    )
    db.session.add(m)
    db.session.commit()
    return jsonify(m.to_dict()), 201


@bp.route("/api/building-markers/<int:mid>", methods=["PUT"])
@login_required
def update_marker(mid):
    m = BuildingMarker.query.get_or_404(mid)
    data = request.get_json() or {}
    for k in ("name", "indoor_pos_x", "indoor_pos_y", "rotation_deg",
              "direction", "capacity", "notes"):
        if k in data:
            setattr(m, k, data[k])
    if "icon_asset_id" in data:
        IconAsset.query.get_or_404(int(data["icon_asset_id"]))
        m.icon_asset_id = int(data["icon_asset_id"])
    if "floor_id" in data:
        Floor.query.get_or_404(int(data["floor_id"]))
        m.floor_id = int(data["floor_id"])
    db.session.commit()
    return jsonify(m.to_dict())


@bp.route("/api/building-markers/<int:mid>", methods=["DELETE"])
@login_required
def delete_marker(mid):
    m = BuildingMarker.query.get_or_404(mid)
    db.session.delete(m)
    db.session.commit()
    return "", 204
