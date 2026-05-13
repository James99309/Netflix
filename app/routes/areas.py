import json
import os
from datetime import datetime, timezone

from flask import Blueprint, request, jsonify, abort, send_file, current_app
from app.extensions import db
from app.models import Area, Floor, Device
from app.utils.image import save_floor_image, delete_floor_image
from app.utils.pdf_to_svg import PdfConversionError
from app.utils.auth import login_required

bp = Blueprint('areas', __name__)


# ── Areas ────────────────────────────────────────────────────────────

@bp.route('/api/areas', methods=['GET'])
def list_areas():
    q = Area.query.filter(Area.deleted_at.is_(None))
    if request.args.get('project_id'):
        q = q.filter_by(project_id=int(request.args['project_id']))
    areas = q.order_by(Area.sort_order, Area.id).all()
    # When filtering by project, also scope nested floors to that project
    project_id = int(request.args['project_id']) if request.args.get('project_id') else None
    result = []
    for a in areas:
        d = a.to_dict(include_floors=False)
        active_floors = [f for f in a.floors if f.deleted_at is None]
        if project_id is not None:
            d['floors'] = [f.to_dict() for f in active_floors if f.project_id == project_id]
        else:
            d['floors'] = [f.to_dict() for f in active_floors]
        result.append(d)
    return jsonify(result)


@bp.route('/api/areas/check-name', methods=['GET'])
@login_required
def check_area_name():
    """区域名是否已存在 (Item 1: 创建/编辑前预校验). 返回 {exists: bool}."""
    name = (request.args.get('name') or '').strip()
    if not name:
        return jsonify({'exists': False})
    project_id = request.args.get('project_id', type=int)
    exclude_id = request.args.get('exclude_id', type=int)
    q = Area.query.filter_by(name=name, project_id=project_id).filter(Area.deleted_at.is_(None))
    if exclude_id is not None:
        q = q.filter(Area.id != exclude_id)
    return jsonify({'exists': q.first() is not None})


@bp.route('/api/areas', methods=['POST'])
@login_required
def create_area():
    data = request.get_json()
    center = data.get('center', [0, 0])
    bounds = data.get('bounds', {})
    sw = bounds.get('sw', [center[0] - 0.0005, center[1] - 0.0005])
    ne = bounds.get('ne', [center[0] + 0.0005, center[1] + 0.0005])

    # 重名检查 (同 project 下排除软删除)
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': '区域名称不能为空'}), 400
    pid = data.get('project_id')
    dup = Area.query.filter_by(name=name, project_id=pid).filter(Area.deleted_at.is_(None)).first()
    if dup:
        return jsonify({'error': f'区域名称 "{name}" 已存在'}), 409

    area = Area(
        name=name,
        project_id=data.get('project_id'),
        center_lng=center[0], center_lat=center[1],
        bounds_sw_lng=sw[0], bounds_sw_lat=sw[1],
        bounds_ne_lng=ne[0], bounds_ne_lat=ne[1],
        layer_transform=data.get('layerTransform', {
            'opacity': 100, 'scale': 100, 'x': 0, 'y': 0, 'rotate': 0
        }),
        sort_order=data.get('sort_order', 0),
        scale=float(data['scale']) if data.get('scale') not in (None, '') else None,
    )
    db.session.add(area)
    db.session.commit()
    return jsonify(area.to_dict()), 201


def _get_active_area_or_404(area_id):
    return Area.query.filter_by(id=area_id).filter(
        Area.deleted_at.is_(None)
    ).first_or_404()


def _get_active_floor_or_404(floor_id):
    return Floor.query.filter_by(id=floor_id).filter(
        Floor.deleted_at.is_(None)
    ).first_or_404()


@bp.route('/api/areas/<int:area_id>', methods=['PUT'])
@login_required
def update_area(area_id):
    area = _get_active_area_or_404(area_id)
    data = request.get_json()

    if 'name' in data:
        new_name = (data.get('name') or '').strip()
        if not new_name:
            return jsonify({'error': '区域名称不能为空'}), 400
        if new_name != area.name:
            dup = Area.query.filter_by(name=new_name, project_id=area.project_id).filter(
                Area.deleted_at.is_(None), Area.id != area.id).first()
            if dup:
                return jsonify({'error': f'区域名称 "{new_name}" 已存在'}), 409
        area.name = new_name
    if 'center' in data:
        area.center_lng, area.center_lat = data['center']
    if 'bounds' in data:
        b = data['bounds']
        if 'sw' in b:
            area.bounds_sw_lng, area.bounds_sw_lat = b['sw']
        if 'ne' in b:
            area.bounds_ne_lng, area.bounds_ne_lat = b['ne']
    if 'layerTransform' in data:
        area.layer_transform = data['layerTransform']
    if 'sort_order' in data:
        area.sort_order = data['sort_order']
    if 'boundaryPolygon' in data:
        area.boundary_polygon = data['boundaryPolygon']
    if 'scale' in data:
        new_scale = float(data['scale']) if data['scale'] not in (None, '') else None
        area.scale = new_scale
        # 区域比例尺改变时, 若 sync_to_floors=True, 同步到该区域所有未删除楼层
        if data.get('sync_to_floors') and new_scale is not None:
            updated_count = 0
            for f in area.floors:
                if f.deleted_at is None:
                    f.scale = new_scale
                    updated_count += 1
            db.session.commit()
            return jsonify({**area.to_dict(), 'synced_floors': updated_count})

    db.session.commit()
    return jsonify(area.to_dict())


@bp.route('/api/areas/<int:area_id>/sync-scale', methods=['POST'])
@login_required
def sync_scale_to_floors(area_id):
    """将 area.scale 同步到该区域所有未删除楼层. 用于补全历史 NULL scale."""
    area = _get_active_area_or_404(area_id)
    if area.scale is None:
        return jsonify({'error': '区域比例尺未配置, 无法下发'}), 400
    updated = 0
    for f in area.floors:
        if f.deleted_at is None:
            f.scale = area.scale
            updated += 1
    db.session.commit()
    return jsonify({'ok': True, 'synced_floors': updated, 'scale': area.scale})


@bp.route('/api/areas/<int:area_id>', methods=['DELETE'])
@login_required
def delete_area(area_id):
    """软删除区域。

    历史上这里是物理删除 + floors cascade 物理删除，导致
    `devices.area_id` / `devices.floor_id` 出现孤立行，pg_dump 带出来
    新实例初始化时 FK 校验失败（见 测试问题及建议记录.md 2026-04-15）。
    改为软删：devices.area_id 保持不变（前端查询走软删过滤），
    删除区域时级联物理删除所有楼层图纸文件。
    """
    area = _get_active_area_or_404(area_id)

    # 还有未软删的设备绑在本区域 → 拒绝
    bound = Device.query.filter(
        Device.area_id == area_id,
        Device.deleted_at.is_(None),
    ).first()
    if bound:
        return jsonify({'error': f'仍有设备「{bound.name}」绑定在本区域，无法删除'}), 400

    now = datetime.now(timezone.utc)
    area.deleted_at = now
    # 级联软删未删的 floor，同时物理删除图纸文件
    for floor in area.floors:
        if floor.deleted_at is None:
            delete_floor_image(floor)
            floor.deleted_at = now
    db.session.commit()
    return jsonify({'ok': True})


# ── Floors ───────────────────────────────────────────────────────────

@bp.route('/api/areas/<int:area_id>/floors', methods=['POST'])
@login_required
def create_floor(area_id):
    area = _get_active_area_or_404(area_id)

    # Support both JSON and multipart
    if request.content_type and 'multipart' in request.content_type:
        name = request.form.get('name', 'New Floor')
        scale = request.form.get('scale')
        ruler_data = request.form.get('ruler_data')
        sort_order = request.form.get('sort_order', 0)
        floor_num = request.form.get('floor_num')
        align_anchor = request.form.get('align_anchor')
        align_offset = request.form.get('align_offset')
        image = request.files.get('image')
    else:
        data = request.get_json()
        name = data.get('name', 'New Floor')
        scale = data.get('scale')
        ruler_data = data.get('rulerData')
        sort_order = data.get('sort_order', 0)
        floor_num = data.get('floor_num')
        align_anchor = data.get('align_anchor')
        align_offset = data.get('align_offset')
        image = None

    # 比例尺 fallback: 楼层未填时取 area.scale (Issue 1 根治: 区域级比例尺下发)
    floor_scale = float(scale) if scale else (area.scale if area.scale is not None else None)

    floor = Floor(
        area_id=area_id,
        project_id=area.project_id,  # inherit from parent area
        name=name,
        sort_order=int(sort_order),
        floor_num=int(floor_num) if floor_num not in (None, '') else None,
        scale=floor_scale,
        ruler_data=json.loads(ruler_data) if isinstance(ruler_data, str) else ruler_data,
        align_anchor=json.loads(align_anchor) if isinstance(align_anchor, str) else align_anchor,
        align_offset=json.loads(align_offset) if isinstance(align_offset, str) else align_offset,
    )
    db.session.add(floor)
    db.session.flush()  # get floor.id

    if image:
        try:
            save_floor_image(floor, image)
        except PdfConversionError as e:
            db.session.rollback()
            return jsonify({'error': str(e), 'reason': 'pdf_conversion_failed'}), 400

    db.session.commit()
    return jsonify(floor.to_dict()), 201


@bp.route('/api/floors/<int:floor_id>', methods=['PUT'])
@login_required
def update_floor(floor_id):
    floor = _get_active_floor_or_404(floor_id)
    data = request.get_json()

    if 'name' in data:
        floor.name = data['name']
    if 'scale' in data:
        floor.scale = data['scale']
    if 'rulerData' in data:
        floor.ruler_data = data['rulerData']
    if 'sort_order' in data:
        floor.sort_order = data['sort_order']
    if 'floor_num' in data:
        v = data['floor_num']
        floor.floor_num = int(v) if v not in (None, '') else None
    if 'align_anchor' in data:
        floor.align_anchor = data['align_anchor']
    if 'align_offset' in data:
        floor.align_offset = data['align_offset']
    if 'crop_polygon' in data:
        floor.crop_polygon = data['crop_polygon']
    # 缺失字段补全 (2026-05-07 修): 业态 + Step 3 完整对齐数据
    if 'use_type' in data:
        floor.use_type = data['use_type'] or None
    if 'pivot_anchor' in data:
        floor.pivot_anchor = data['pivot_anchor']
    if 'align_offset_abs' in data:
        floor.align_offset_abs = data['align_offset_abs']
    if 'align_ref_floor_id' in data:
        v = data['align_ref_floor_id']
        floor.align_ref_floor_id = int(v) if v not in (None, '') else None
    if 'alignment_locked' in data:
        floor.alignment_locked = bool(data['alignment_locked'])
    if 'is_basis' in data:
        new_v = bool(data['is_basis'])
        if new_v:
            # 同 area 内仅允许一个基准, 清除其它
            Floor.query.filter(
                Floor.area_id == floor.area_id,
                Floor.id != floor.id,
                Floor.is_basis == True
            ).update({Floor.is_basis: False}, synchronize_session=False)
        floor.is_basis = new_v

    db.session.commit()
    return jsonify(floor.to_dict())


@bp.route('/api/floors/<int:floor_id>/image', methods=['PUT'])
@login_required
def replace_floor_image(floor_id):
    floor = _get_active_floor_or_404(floor_id)
    image = request.files.get('image')
    if not image:
        return jsonify({'error': 'No image provided'}), 400

    delete_floor_image(floor)
    try:
        save_floor_image(floor, image)
    except PdfConversionError as e:
        db.session.rollback()
        return jsonify({'error': str(e), 'reason': 'pdf_conversion_failed'}), 400
    db.session.commit()
    return jsonify(floor.to_dict())


@bp.route('/api/floors/<int:floor_id>/image', methods=['GET'])
def get_floor_image(floor_id):
    """展示用文件: SVG 或 PNG (前端按 floor.image_type 决定怎么用)."""
    floor = _get_active_floor_or_404(floor_id)
    if not floor.image_path:
        abort(404)
    full_path = os.path.join(current_app.config['UPLOAD_FOLDER'], floor.image_path)
    if not os.path.isfile(full_path):
        abort(404)
    return send_file(full_path)


@bp.route('/api/floors/<int:floor_id>/preview', methods=['GET'])
def get_floor_preview(floor_id):
    """PNG 预览图 (Step 1 Eye 预览 / 业务场景大图位图模式).
    fallback 到 image_path (image_type=png 时一致).
    """
    floor = _get_active_floor_or_404(floor_id)
    target = floor.preview_path or floor.image_path
    if not target:
        abort(404)
    full_path = os.path.join(current_app.config['UPLOAD_FOLDER'], target)
    if not os.path.isfile(full_path):
        abort(404)
    return send_file(full_path)


@bp.route('/api/floors/<int:floor_id>/source', methods=['GET'])
def get_floor_source(floor_id):
    """原始上传文件 (PDF/PNG/JPG). 后期重新调整图纸时下载用."""
    floor = _get_active_floor_or_404(floor_id)
    if not floor.source_path:
        abort(404)
    full_path = os.path.join(current_app.config['UPLOAD_FOLDER'], floor.source_path)
    if not os.path.isfile(full_path):
        abort(404)
    return send_file(full_path, as_attachment=True,
                     download_name=os.path.basename(floor.source_path))


@bp.route('/api/floors/<int:floor_id>', methods=['DELETE'])
@login_required
def delete_floor(floor_id):
    """软删除楼层，同时物理删除图纸文件。"""
    floor = _get_active_floor_or_404(floor_id)
    # 还有未软删的设备绑在这层 → 拒绝
    bound = Device.query.filter(
        Device.floor_id == floor_id,
        Device.deleted_at.is_(None),
    ).first()
    if bound:
        return jsonify({'error': f'仍有设备「{bound.name}」绑定在本楼层，无法删除'}), 400
    delete_floor_image(floor)
    floor.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


@bp.route('/api/floors/<int:floor_id>/cross-floor-devices', methods=['GET'])
@login_required
def get_cross_floor_devices(floor_id):
    """S6.B (plan §8.5) — 当前楼层上"跨层关联"设备列表.

    定义: 本楼层的设备 D, 通过 devices.parent_id 关系链, 与其他楼层的设备相连.
      - D 的子设备 (反查 parent_id=D.id) 在其他楼层 → 角标 ↑/↓
      - D 的父设备 (D.parent_id) 在其他楼层 → 角标 ↑/↓
    direction: 'up' if other_floor.floor_num > current.floor_num else 'down'

    返回: { floor_id, items: [{device_id, device_name, indoor_pos_x, indoor_pos_y,
            cross_count, related: [{device_id, device_name, floor_id, floor_num,
            floor_label, direction, relation: 'parent'|'child'}]}] }
    cross_count = 0 的本层设备不返回 (仅给前端做 ↕N 角标用).
    """
    floor = Floor.query.filter_by(id=floor_id).filter(Floor.deleted_at.is_(None)).first()
    if not floor:
        return jsonify({'error': 'floor not found'}), 404

    # 1) 本楼层所有有 indoor_pos 的设备 (没坐标的不画 marker, 也无角标)
    on_floor = (Device.query
                .filter(Device.floor_id == floor_id, Device.deleted_at.is_(None),
                        Device.indoor_pos_x.isnot(None), Device.indoor_pos_y.isnot(None))
                .all())
    if not on_floor:
        return jsonify({'floor_id': floor_id, 'items': []})

    # 2) 一次性把可能涉及的"父" / "子"设备全部预拉, 减少 N+1
    on_floor_ids = [d.id for d in on_floor]
    # 子设备: parent_id IN on_floor_ids
    children = (Device.query
                .filter(Device.parent_id.in_(on_floor_ids), Device.deleted_at.is_(None))
                .all())
    # 父设备: id IN { d.parent_id for d in on_floor if d.parent_id }
    parent_ids = {d.parent_id for d in on_floor if d.parent_id}
    parents = []
    if parent_ids:
        parents = (Device.query
                   .filter(Device.id.in_(parent_ids), Device.deleted_at.is_(None))
                   .all())
    parent_by_id = {d.id: d for d in parents}

    # 3) 涉及到的 floor_id 集合, 一次性查 floor 信息 (label / floor_num)
    other_floor_ids = set()
    for d in children + parents:
        if d.floor_id and d.floor_id != floor_id:
            other_floor_ids.add(d.floor_id)
    other_floors = {}
    if other_floor_ids:
        for f in Floor.query.filter(Floor.id.in_(other_floor_ids), Floor.deleted_at.is_(None)).all():
            other_floors[f.id] = f
    cur_num = floor.floor_num

    def _floor_brief(f):
        return {
            'floor_id': f.id,
            'floor_num': f.floor_num,
            'floor_label': f.name or (f'F{f.floor_num}' if f.floor_num is not None else f'#{f.id}'),
            'direction': 'up' if (cur_num is not None and f.floor_num is not None and f.floor_num > cur_num)
                          else 'down' if (cur_num is not None and f.floor_num is not None and f.floor_num < cur_num)
                          else 'same',
        }

    # 4) 按本层设备聚合
    children_by_parent = {}
    for c in children:
        children_by_parent.setdefault(c.parent_id, []).append(c)

    items = []
    for d in on_floor:
        related = []
        # 子设备 (跨层的)
        for c in children_by_parent.get(d.id, []):
            if c.floor_id and c.floor_id != floor_id and c.floor_id in other_floors:
                fb = _floor_brief(other_floors[c.floor_id])
                related.append({
                    'device_id': c.id,
                    'device_name': c.name,
                    'relation': 'child',
                    **fb,
                })
        # 父设备 (跨层的)
        if d.parent_id and d.parent_id in parent_by_id:
            p = parent_by_id[d.parent_id]
            if p.floor_id and p.floor_id != floor_id and p.floor_id in other_floors:
                fb = _floor_brief(other_floors[p.floor_id])
                related.append({
                    'device_id': p.id,
                    'device_name': p.name,
                    'relation': 'parent',
                    **fb,
                })
        if related:
            items.append({
                'device_id': d.id,
                'device_name': d.name,
                'indoor_pos_x': d.indoor_pos_x,
                'indoor_pos_y': d.indoor_pos_y,
                'cross_count': len(related),
                'related': related,
            })

    return jsonify({'floor_id': floor_id, 'items': items})


@bp.route('/api/floors/reorder', methods=['PUT'])
@login_required
def reorder_floors():
    """Batch update floor sort_order. Body: {orders: [{id, sort_order}, ...]}"""
    data = request.get_json()
    for item in data.get('orders', []):
        floor = Floor.query.filter_by(id=item['id']).filter(
            Floor.deleted_at.is_(None)
        ).first()
        if floor:
            floor.sort_order = item['sort_order']
    if 'align_ref_floor_id' in data:
        floor.align_ref_floor_id = data['align_ref_floor_id'] or None
    if 'align_offset_abs' in data:
        floor.align_offset_abs = data['align_offset_abs']
    if 'use_type' in data:
        floor.use_type = data['use_type'] or None
    if 'pivot_anchor' in data:
        floor.pivot_anchor = data['pivot_anchor']  # None 也直接赋值, 用于取消转换层
    db.session.commit()
    return jsonify({'ok': True})
