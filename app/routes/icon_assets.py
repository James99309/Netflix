from flask import Blueprint, request, jsonify, abort, send_file
from app.extensions import db
from app.models import IconAsset, IconCategory, BuildingMarker, ProductType
from app.utils.auth import login_required
from app.utils.icon_storage import save_icon_file, delete_icon_file

bp = Blueprint("icon_assets", __name__)


@bp.route("/api/icon-assets", methods=["GET"])
def list_assets():
    q = IconAsset.query.join(IconCategory)
    if request.args.get("category"):
        q = q.filter(IconCategory.category == request.args["category"])
    if request.args.get("category_id"):
        q = q.filter(IconAsset.category_id == int(request.args["category_id"]))
    if request.args.get("is_active") == "true":
        q = q.filter(IconAsset.is_active.is_(True))
    items = q.order_by(IconAsset.id).all()
    return jsonify({"items": [a.to_dict() for a in items]})


@bp.route("/api/icon-assets", methods=["POST"])
@login_required
def create_asset():
    if "file" not in request.files:
        abort(400, "缺少 file 字段")
    file_storage = request.files["file"]
    name = request.form.get("name")
    category_id = request.form.get("category_id")
    if not name or not category_id:
        abort(400, "name, category_id 必填")
    cat = IconCategory.query.get_or_404(int(category_id))
    try:
        file_path, file_url, file_format, file_size = save_icon_file(
            file_storage, cat.sub_category
        )
    except ValueError as e:
        abort(400, str(e))

    a = IconAsset(
        name=name,
        category_id=cat.id,
        file_path=file_path,
        file_url=file_url,
        file_format=file_format,
        file_size=file_size,
        display_color=request.form.get("display_color"),
        width_px=int(request.form.get("width_px", 32)),
        height_px=int(request.form.get("height_px", 32)),
        bg_opacity=int(request.form.get("bg_opacity", 20)),
        is_system=False,
        is_active=True,
        notes=request.form.get("notes"),
    )
    db.session.add(a)
    db.session.flush()  # 拿到 a.id 后才能绑 ProductType
    # 关联 ProductType (单选, 与 PUT 逻辑一致)
    pt_id = request.form.get("product_type_id")
    if pt_id and str(pt_id).strip() and str(pt_id).strip().lower() != "null":
        try:
            new_pt_id = int(pt_id)
            ProductType.query.filter_by(icon_asset_id=a.id).update(
                {"icon_asset_id": None}, synchronize_session=False
            )
            ProductType.query.filter_by(id=new_pt_id).update(
                {"icon_asset_id": a.id}, synchronize_session=False
            )
        except (ValueError, TypeError):
            pass
    db.session.commit()
    return jsonify(a.to_dict()), 201


@bp.route("/api/icon-assets/<int:aid>", methods=["PUT"])
@login_required
def update_asset(aid):
    a = IconAsset.query.get_or_404(aid)
    data = request.get_json() or {}
    for k in ("name", "display_color", "width_px", "height_px", "bg_opacity", "is_active", "notes"):
        if k in data:
            setattr(a, k, data[k])
    if "category_id" in data and data["category_id"] != a.category_id:
        IconCategory.query.get_or_404(int(data["category_id"]))
        a.category_id = int(data["category_id"])

    # 单选: 同步关联的产品类型 (一个图标只能关联一个产品类型)
    if "product_type_id" in data:
        new_pt_id = data.get("product_type_id")  # None 或 int
        # 1) 解绑当前关联到此 IconAsset 的所有 ProductType
        ProductType.query.filter_by(icon_asset_id=a.id).update(
            {"icon_asset_id": None}, synchronize_session=False
        )
        # 2) 如果传了 ID, 把这个 ProductType 绑到此 IconAsset
        if new_pt_id is not None:
            ProductType.query.filter_by(id=int(new_pt_id)).update(
                {"icon_asset_id": a.id}, synchronize_session=False
            )

    db.session.commit()
    return jsonify(a.to_dict())


@bp.route("/api/icon-assets/<int:aid>/replace-file", methods=["PUT"])
@login_required
def replace_asset_file(aid):
    a = IconAsset.query.get_or_404(aid)
    if "file" not in request.files:
        abort(400, "缺少 file 字段")
    file_storage = request.files["file"]
    cat = IconCategory.query.get(a.category_id)
    try:
        # 先删旧
        delete_icon_file(a.file_path)
        file_path, file_url, file_format, file_size = save_icon_file(
            file_storage, cat.sub_category if cat else "misc"
        )
    except ValueError as e:
        abort(400, str(e))
    a.file_path = file_path
    a.file_url = file_url
    a.file_format = file_format
    a.file_size = file_size
    db.session.commit()
    return jsonify(a.to_dict())


@bp.route("/api/icon-assets/<int:aid>", methods=["DELETE"])
@login_required
def delete_asset(aid):
    a = IconAsset.query.get_or_404(aid)
    pt_count = ProductType.query.filter_by(icon_asset_id=aid).count() if hasattr(ProductType, "icon_asset_id") else 0
    bm_count = BuildingMarker.query.filter_by(icon_asset_id=aid).count()
    if pt_count > 0 or bm_count > 0:
        return jsonify({
            "error": "asset_in_use",
            "message": f"该图标被 {pt_count} 个产品类型 / {bm_count} 个建筑标识引用, 不可删除",
            "product_type_count": pt_count,
            "building_marker_count": bm_count,
        }), 409
    delete_icon_file(a.file_path)
    db.session.delete(a)
    db.session.commit()
    return "", 204


@bp.route("/api/icon-assets/<int:aid>/usage", methods=["GET"])
def asset_usage(aid):
    pt_count = ProductType.query.filter_by(icon_asset_id=aid).count()
    bm_count = BuildingMarker.query.filter_by(icon_asset_id=aid).count()
    return jsonify({
        "product_type_count": pt_count,
        "building_marker_count": bm_count,
    })


@bp.route("/api/icon-assets/<int:aid>/product-types", methods=["GET"])
def asset_linked_product_types(aid):
    """返回当前关联到此图标的产品类型列表 (单选 UI 取首项即可)"""
    items = ProductType.query.filter_by(icon_asset_id=aid).filter(
        ProductType.deleted_at.is_(None)
    ).all()
    return jsonify({
        "items": [{
            "id": pt.id, "name": pt.name, "model": pt.model,
            "product_type": pt.product_type, "brand": pt.brand,
        } for pt in items]
    })
