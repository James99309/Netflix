"""Favorites CRUD - current user scope. Spec: RTP-PL S2."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.favorite import Favorite
from app.utils.auth import login_required

bp = Blueprint("favorites", __name__)

ALLOWED_TYPES = {"person", "device"}


@bp.route("/api/me/favorites", methods=["GET"])
@login_required
def list_my_favorites():
    uid = int(get_jwt_identity())
    items = Favorite.query.filter_by(user_id=uid) \
        .order_by(Favorite.created_at.desc()).all()
    return jsonify([f.to_dict() for f in items])


@bp.route("/api/me/favorites", methods=["POST"])
@login_required
def add_favorite():
    uid = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    entity_type = data.get("entity_type")
    entity_id_raw = data.get("entity_id")
    if entity_type not in ALLOWED_TYPES:
        return jsonify({"error": "entity_type must be person|device"}), 400
    try:
        entity_id = int(entity_id_raw)
    except (TypeError, ValueError):
        return jsonify({"error": "entity_id required (int)"}), 400

    f = Favorite(user_id=uid, entity_type=entity_type, entity_id=entity_id)
    db.session.add(f)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "already favorited"}), 409
    return jsonify(f.to_dict()), 201


@bp.route("/api/me/favorites/<entity_type>/<int:entity_id>", methods=["DELETE"])
@login_required
def remove_favorite(entity_type, entity_id):
    uid = int(get_jwt_identity())
    if entity_type not in ALLOWED_TYPES:
        return jsonify({"error": "entity_type must be person|device"}), 400
    f = Favorite.query.filter_by(
        user_id=uid, entity_type=entity_type, entity_id=entity_id,
    ).first()
    if not f:
        return jsonify({"error": "not found"}), 404
    db.session.delete(f)
    db.session.commit()
    return "", 204
