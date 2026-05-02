from flask import Blueprint, request, jsonify, abort
from app.extensions import db
from app.models import IconCategory, IconAsset
from app.utils.auth import login_required

bp = Blueprint("icon_categories", __name__)


@bp.route("/api/icon-categories", methods=["GET"])
def list_categories():
    q = IconCategory.query
    if request.args.get("category"):
        q = q.filter_by(category=request.args["category"])
    if request.args.get("is_active") == "true":
        q = q.filter_by(is_active=True)
    items = q.order_by(IconCategory.category, IconCategory.sort_order, IconCategory.id).all()
    return jsonify({"items": [c.to_dict() for c in items]})


@bp.route("/api/icon-categories", methods=["POST"])
@login_required
def create_category():
    data = request.get_json() or {}
    if not data.get("category") or not data.get("sub_category") or not data.get("name"):
        abort(400, "category, sub_category, name 必填")
    if data["category"] not in ("device", "building_marker", "system"):
        abort(400, "category must be device/building_marker/system")
    # 唯一性校验
    if IconCategory.query.filter_by(category=data["category"], sub_category=data["sub_category"]).first():
        abort(409, "该 sub_category 已存在")
    c = IconCategory(
        category=data["category"],
        sub_category=data["sub_category"],
        name=data["name"],
        icon_color=data.get("icon_color"),
        sort_order=data.get("sort_order", 100),
        is_system=False,
        is_active=True,
        notes=data.get("notes"),
    )
    db.session.add(c)
    db.session.commit()
    return jsonify(c.to_dict()), 201


@bp.route("/api/icon-categories/<int:cat_id>", methods=["PUT"])
@login_required
def update_category(cat_id):
    c = IconCategory.query.get_or_404(cat_id)
    data = request.get_json() or {}
    # 系统预置: 不可改 category/sub_category, 只能改 name/color/sort_order/notes
    if not c.is_system:
        if "sub_category" in data and data["sub_category"] != c.sub_category:
            if IconCategory.query.filter_by(category=c.category, sub_category=data["sub_category"]).first():
                abort(409, "该 sub_category 已存在")
            c.sub_category = data["sub_category"]
    for k in ("name", "icon_color", "sort_order", "is_active", "notes"):
        if k in data:
            setattr(c, k, data[k])
    db.session.commit()
    return jsonify(c.to_dict())


@bp.route("/api/icon-categories/<int:cat_id>", methods=["DELETE"])
@login_required
def delete_category(cat_id):
    c = IconCategory.query.get_or_404(cat_id)
    if c.is_system:
        abort(403, "系统预置分类不可删除")
    if IconAsset.query.filter_by(category_id=cat_id).first():
        abort(409, "该分类下还有图标, 请先迁移或删除")
    db.session.delete(c)
    db.session.commit()
    return "", 204


@bp.route("/api/icon-categories/<int:cat_id>/usage", methods=["GET"])
def category_usage(cat_id):
    count = IconAsset.query.filter_by(category_id=cat_id).count()
    return jsonify({"icon_asset_count": count})
