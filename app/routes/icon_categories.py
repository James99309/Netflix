from flask import Blueprint, request, jsonify, abort
from app.extensions import db
from app.models import IconCategory, IconAsset
from app.utils.auth import login_required
import re
import time

bp = Blueprint("icon_categories", __name__)

VALID_CATEGORIES = ("device", "building_marker")


def _generate_sub_category(name: str) -> str:
    """中文名 → 拼音 slug. '应急救援' → 'ying_ji_jiu_yuan'.
    冲突时追加 _2 / _3, 极端 fallback 用 timestamp."""
    if not name:
        return f"category_{int(time.time())}"
    try:
        from pypinyin import lazy_pinyin
        base = "_".join(lazy_pinyin(name)).lower()
    except Exception:
        # 装包失败 fallback: ASCII fold + timestamp
        base = re.sub(r"[^a-zA-Z0-9_]+", "_", name).strip("_").lower() or "category"
        return f"{base}_{int(time.time())}"
    base = re.sub(r"[^a-z0-9_]+", "_", base).strip("_") or "category"
    if not IconCategory.query.filter_by(sub_category=base).first():
        return base
    for n in range(2, 100):
        candidate = f"{base}_{n}"
        if not IconCategory.query.filter_by(sub_category=candidate).first():
            return candidate
    return f"{base}_{int(time.time())}"


@bp.route("/api/icon-categories", methods=["GET"])
def list_categories():
    q = IconCategory.query
    if request.args.get("category"):
        q = q.filter_by(category=request.args["category"])
    if request.args.get("is_active") == "true":
        q = q.filter_by(is_active=True)
    items = q.order_by(IconCategory.category, IconCategory.sort_order, IconCategory.id).all()
    return jsonify({"items": [c.to_dict() for c in items]})


@bp.route("/api/icon-categories/preview-slug", methods=["GET"])
def preview_slug():
    """前端 debounced 调, 给 sub_category 自动生成的预览."""
    name = (request.args.get("name") or "").strip()
    if not name:
        return jsonify({"sub_category": ""})
    return jsonify({"sub_category": _generate_sub_category(name)})


@bp.route("/api/icon-categories", methods=["POST"])
@login_required
def create_category():
    data = request.get_json() or {}
    if not data.get("category") or not data.get("name"):
        abort(400, "category, name 必填")
    if data["category"] not in VALID_CATEGORIES:
        abort(400, f"category must be one of {VALID_CATEGORIES}")

    # sub_category 可选; 空则后端自动生成 (中文名→拼音)
    sub = (data.get("sub_category") or "").strip()
    if not sub:
        sub = _generate_sub_category(data["name"])
    else:
        # 用户手填的 sub_category — 仍需唯一性校验
        if IconCategory.query.filter_by(category=data["category"], sub_category=sub).first():
            abort(409, "该 sub_category 已存在")

    c = IconCategory(
        category=data["category"],
        sub_category=sub,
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

    # sub_category 锁死 — 不论传啥都不改 (per Sprint 2.1 #4)
    # category 可改 (per #3 双向); 改时校验 (new_category, sub_category) 唯一性
    if "category" in data and data["category"] != c.category:
        if data["category"] not in VALID_CATEGORIES:
            abort(400, f"category must be one of {VALID_CATEGORIES}")
        if IconCategory.query.filter_by(category=data["category"], sub_category=c.sub_category).first():
            abort(409, "目标大类下已存在同名 sub_category")
        c.category = data["category"]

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
        return jsonify({
            "error": "category_is_system",
            "message": "系统预置分类不可删除",
        }), 403
    asset_count = IconAsset.query.filter_by(category_id=cat_id).count()
    if asset_count > 0:
        return jsonify({
            "error": "category_has_assets",
            "message": f"该分类下有 {asset_count} 个图标资源, 删除前请先迁移或删除这些图标",
            "asset_count": asset_count,
        }), 409
    db.session.delete(c)
    db.session.commit()
    return "", 204


@bp.route("/api/icon-categories/<int:cat_id>/usage", methods=["GET"])
def category_usage(cat_id):
    count = IconAsset.query.filter_by(category_id=cat_id).count()
    return jsonify({"icon_asset_count": count})
