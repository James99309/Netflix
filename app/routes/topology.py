"""Sprint 4 拓扑模式 endpoints.

T1 GET /api/topology/canvas/<project_id>?level=1
T2 POST /api/topology/canvas/<project_id>/auto-layout
"""
from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.topology import TopologyCanvas, TopologyNode, TopologyLink
from app.models.device import Device, ProductType
from app.models.org import System
from app.utils.auth import login_required


bp = Blueprint('topology', __name__)


# 2026-05-26: scope 独立化 - 限定可选值, 避免任意字符串污染
ALLOWED_SCOPES = ('big-screen', 'device-center')
DEFAULT_SCOPE = 'big-screen'


def _resolve_scope(value):
    """从 query/body 取 scope, 缺省/非法 → DEFAULT_SCOPE."""
    s = (value or '').strip().lower()
    return s if s in ALLOWED_SCOPES else DEFAULT_SCOPE


# T2 自动布局列定义 (信道机 → 同频合路器 → 分路器 → 双工器 → 近端机)
LAYOUT_COLS = [
    {'col_type': '信道机', 'sub_type': None},
    {'col_type': '合路器', 'sub_type': 'same_band'},
    {'col_type': '分路器', 'sub_type': None},
    {'col_type': '双工器', 'sub_type': None},
    {'col_type': '近端机', 'sub_type': None},
]
LANE_HEIGHT = 200    # 系统间垂直间距 (px)
COL_WIDTH = 220      # 列间水平间距
ROW_SPACING = 80     # 同列同系统内多设备的垂直间距
START_X = 80         # 第一列左边距
START_Y = 80         # 第一行顶部边距


def _resolve_col_idx(dev_pt):
    """根据 ProductType 推算它在 LAYOUT_COLS 里的列索引, 推不出返 None."""
    if dev_pt is None:
        return None
    for i, col_def in enumerate(LAYOUT_COLS):
        if col_def['col_type'] == dev_pt.product_type:
            sub = col_def.get('sub_type')
            if sub is None or sub == dev_pt.sub_type:
                return i
            # 合路器兜底: sub_type=same_band 时也接 NULL sub_type 设备
            if col_def['col_type'] == '合路器' and dev_pt.sub_type is None and sub == 'same_band':
                return i
    return None


def _reconcile_canvas(canvas):
    """打开拓扑时 lazy 同步白名单到画布:
      1B 已删: 单设备节点 device_id 不在 live → 删 (含其相关 link)
              聚合 aggregate_device_ids 里筛掉非 live, 全员死 → 删整聚合
      2B 新增: live 设备未在任何节点出现 → 追加到对应 LAYOUT_COLS 列尾
      手动位置: 已存在节点的 grid_x/grid_y 不动
      不处理 system_id 变化 (决策 3 暂不做, 节点位置不变)
      空画布不补 (避免首次进入意外铺满, 用户应主动点 自动布局)
    """
    if canvas is None or canvas.level != 1:
        return  # 二级画布单独逻辑, 不在此处理

    nodes = list(canvas.nodes)
    if not nodes:
        return  # 空画布不动

    project_id = canvas.project_id

    # 1) 拉当前活设备 (含 product_type 用于推列)
    live_rows = (db.session.query(Device, ProductType)
                 .outerjoin(ProductType, Device.device_type_id == ProductType.id)
                 .filter(Device.project_id == project_id,
                         Device.deleted_at.is_(None))
                 .all())
    live_devs = {d.id: d for d, _pt in live_rows}
    live_pt = {d.id: pt for d, pt in live_rows}
    live_ids = set(live_devs.keys())

    changed = False

    # 2) 1B: 单设备节点 / 聚合节点死 ID 清理
    for n in nodes:
        if not n.is_aggregate and n.device_id and n.device_id not in live_ids:
            # 显式删 link, FK CASCADE 应生效但 SQLAlchemy 默认会先 update FK 到 NULL,
            # 这里直接物理删除 link 行更安全
            TopologyLink.query.filter(
                db.or_(TopologyLink.from_node_id == n.id,
                       TopologyLink.to_node_id == n.id)
            ).delete(synchronize_session=False)
            db.session.delete(n)
            changed = True
        elif n.is_aggregate and n.aggregate_device_ids:
            new_ids = [i for i in n.aggregate_device_ids if i in live_ids]
            if not new_ids:
                TopologyLink.query.filter(
                    db.or_(TopologyLink.from_node_id == n.id,
                           TopologyLink.to_node_id == n.id)
                ).delete(synchronize_session=False)
                db.session.delete(n)
                changed = True
            elif new_ids != n.aggregate_device_ids:
                n.aggregate_device_ids = new_ids
                changed = True

    if changed:
        db.session.flush()

    # 3) 2B: 新增 live 设备追加 (重新拉一次 canvas.nodes, 上面可能删了)
    nodes_after = list(canvas.nodes)
    covered = set()
    for n in nodes_after:
        if n.is_aggregate:
            covered.update(n.aggregate_device_ids or [])
        elif n.device_id:
            covered.add(n.device_id)
    new_ids = [i for i in live_ids if i not in covered]

    if new_ids:
        # 按列分桶, 找该列已存在节点的 max grid_y, 在下面 +ROW_SPACING
        max_y_by_col = {}
        for n in nodes_after:
            max_y_by_col[n.grid_x] = max(max_y_by_col.get(n.grid_x, START_Y - ROW_SPACING),
                                          n.grid_y)
        for dev_id in new_ids:
            pt = live_pt.get(dev_id)
            col_idx = _resolve_col_idx(pt)
            if col_idx is None:
                # 类型不在 5 列定义内 (如对讲机/天线/信标) — 跳过追加
                continue
            col_x = START_X + col_idx * COL_WIDTH
            y = max_y_by_col.get(col_x, START_Y - ROW_SPACING) + ROW_SPACING
            db.session.add(TopologyNode(
                canvas_id=canvas.id,
                device_id=dev_id,
                grid_x=col_x, grid_y=y,
                is_aggregate=False, collapsed=False,
            ))
            max_y_by_col[col_x] = y
            changed = True

    if changed:
        db.session.commit()


@bp.route('/api/topology/canvas/<int:project_id>', methods=['GET'])
@login_required
def get_canvas(project_id):
    """获取项目某层级的拓扑画布 (含节点 + 连线).

    Query params:
      - level: int, 1 或 2, 默认 1
      - parent_node_id: 二级画布的归属一级节点 id (level=2 时必填)
    返: { canvas: {...}, nodes: [...], links: [...] }
    """
    try:
        level = int(request.args.get('level', 1))
    except (TypeError, ValueError):
        level = 1
    parent_node_id = request.args.get('parent_node_id', type=int)
    scope = _resolve_scope(request.args.get('scope'))

    if level not in (1, 2):
        return jsonify({'error': 'level must be 1 or 2'}), 400

    q = TopologyCanvas.query.filter_by(project_id=project_id, scope=scope, level=level)
    if level == 2:
        if not parent_node_id:
            return jsonify({'error': 'parent_node_id required for level=2'}), 400
        q = q.filter_by(parent_node_id=parent_node_id)

    canvas = q.first()
    if not canvas:
        if level == 1:
            # 一级画布: 不存在自动创建空画布 (项目首次进入拓扑模式时)
            canvas = TopologyCanvas(project_id=project_id, scope=scope, level=1, version=1)
            db.session.add(canvas)
            db.session.commit()
        else:
            return jsonify({'error': 'canvas not found'}), 404

    # 决策 1B+2B: 打开时 lazy 同步白名单 (死设备清理 + 新增追加)
    try:
        _reconcile_canvas(canvas)
    except Exception as e:
        # 同步失败不阻断 GET, 仍返回旧数据让前端先有显示
        db.session.rollback()
        import logging
        logging.getLogger(__name__).warning('topology reconcile failed: %s', e)

    nodes = canvas.nodes.all()
    links = canvas.links.all()

    return jsonify({
        'canvas': canvas.to_dict(),
        'nodes': [n.to_dict() for n in nodes],
        'links': [l.to_dict() for l in links],
    })


@bp.route('/api/topology/canvas/<int:project_id>/auto-layout', methods=['POST'])
@login_required
def auto_layout(project_id):
    """自动布局向导.

    body: { level: 1|2, parent_node_id: int (level=2 必填) }
      - level=1: 一级拓扑 (5 列泳道 + 跨频合路器右下角)
      - level=2: 二级拓扑 (单近端机下挂远端机)

    先清空对应画布的 nodes + links 再重建.
    返: { canvas, nodes, links, summary }
    """
    body = request.get_json(silent=True) or {}
    try:
        level = int(body.get('level', 1))
    except (TypeError, ValueError):
        level = 1
    parent_node_id = body.get('parent_node_id')
    compact = bool(body.get('compact', True))  # T5: 默认紧凑 (同列多设备聚合)
    scope = _resolve_scope(body.get('scope'))

    if level == 2:
        return _auto_layout_level2(project_id, parent_node_id, scope)

    # === level=1 ===
    canvas = (TopologyCanvas.query
              .filter_by(project_id=project_id, scope=scope, level=1)
              .first())
    if not canvas:
        canvas = TopologyCanvas(project_id=project_id, scope=scope, level=1, version=1)
        db.session.add(canvas)
        db.session.flush()

    # 清空旧节点 / 连线 (cascade 自动删 links)
    for old_node in canvas.nodes.all():
        db.session.delete(old_node)
    db.session.flush()
    canvas.version = (canvas.version or 1) + 1

    systems = (System.query
               .filter(System.project_id == project_id, System.deleted_at.is_(None))
               .order_by(System.sort_order, System.id)
               .all())
    # T3 修正: 末尾追加 '未分配系统' 虚拟泳道 (system_id IS NULL 的设备走这里)
    # None 代表无 system 归属, 让历史/测试设备也能上画布
    system_lanes = list(systems) + [None]

    sys_count = 0
    summary = {'systems': 0, 'nodes': 0, 'links': 0, 'cross_band': 0}

    # 5.13 设计变更 (用户确认): 跨频合路器从一级移到二级 (作为远端机的子节点, 走 devices.parent_id)
    #   原 plan §6.1 决策 16 "固定一级右下角 + 各系统末端汇入" 弃用
    #   理由: 跨频合路器的实际上级是某个远端机, 应在二级拓扑显示为远端机子节点
    # 一级缩略图的"⚡跨频"统计桶仍保留 (项目级总数视觉提示, 不影响布局)
    for sys_idx, system in enumerate(system_lanes):
        lane_y_base = START_Y + sys_idx * LANE_HEIGHT
        prev_col_first_node = None

        for col_idx, col_def in enumerate(LAYOUT_COLS):
            col_type = col_def['col_type']
            sub_type = col_def['sub_type']

            q = (db.session.query(Device)
                 .join(ProductType, ProductType.id == Device.device_type_id)
                 .filter(
                     Device.project_id == project_id,
                     Device.deleted_at.is_(None),
                     ProductType.product_type == col_type,
                 ))
            if system is None:
                q = q.filter(Device.system_id.is_(None))
            else:
                q = q.filter(Device.system_id == system.id)
            if sub_type:
                q = q.filter(ProductType.sub_type == sub_type)
            elif col_type == '合路器':
                # 兜底: 无 sub_type 也归类到同频
                q = q.filter((ProductType.sub_type == 'same_band') | (ProductType.sub_type.is_(None)))

            devices = q.order_by(Device.sort_order, Device.id).all()
            if not devices:
                continue

            col_x = START_X + col_idx * COL_WIDTH
            first_node = None
            # T5.1: 所有列都参与聚合 (近端机也聚合, 长按 2s 展开后双击单节点进二级)
            do_aggregate = compact and len(devices) > 1

            if do_aggregate:
                agg = TopologyNode(
                    canvas_id=canvas.id,
                    device_id=None,
                    grid_x=col_x,
                    grid_y=lane_y_base,
                    is_aggregate=True,
                    aggregate_device_ids=[d.id for d in devices],
                    collapsed=True,
                )
                db.session.add(agg)
                first_node = agg
                summary['nodes'] += 1
            else:
                for d_idx, dev in enumerate(devices):
                    node = TopologyNode(
                        canvas_id=canvas.id,
                        device_id=dev.id,
                        grid_x=col_x,
                        grid_y=lane_y_base + d_idx * ROW_SPACING,
                        is_aggregate=False,
                        collapsed=False,
                    )
                    db.session.add(node)
                    if d_idx == 0:
                        first_node = node
                    summary['nodes'] += 1

            db.session.flush()  # 拿 node id

            if prev_col_first_node and first_node:
                link = TopologyLink(
                    canvas_id=canvas.id,
                    from_node_id=prev_col_first_node.id,
                    to_node_id=first_node.id,
                    link_kind='fiber',
                    bidirectional=True,
                )
                db.session.add(link)
                summary['links'] += 1

            if first_node:
                prev_col_first_node = first_node

        summary['systems'] += 1
        sys_count = sys_idx + 1

    # 跨频合路器: 不在一级显示, 移到二级 (走 parent_id 关联远端机)
    # 仅统计计数给 summary 用 (前端缩略图可参考)
    summary['cross_band'] = (db.session.query(Device)
                             .join(ProductType, ProductType.id == Device.device_type_id)
                             .filter(
                                 Device.project_id == project_id,
                                 Device.deleted_at.is_(None),
                                 Device.is_cross_system.is_(True),
                                 ProductType.product_type == '合路器',
                                 ProductType.sub_type == 'cross_band',
                             ).count())

    db.session.commit()

    nodes = canvas.nodes.all()
    links = canvas.links.all()
    return jsonify({
        'canvas': canvas.to_dict(),
        'nodes': [n.to_dict() for n in nodes],
        'links': [l.to_dict() for l in links],
        'summary': summary,
    })


# T3 二级拓扑: 中央近端机 + 下方远端机网格
NEAR_NODE_X = 480     # 中央近端机 x
NEAR_NODE_Y = 80      # 中央近端机 y
REMOTE_COLS_PER_ROW = 6
REMOTE_X_START = 80
REMOTE_X_STEP = 144   # 节点宽 96 + 间距 48
REMOTE_Y_START = 280
REMOTE_Y_STEP = 128


def _auto_layout_level2(project_id, parent_node_id, scope=DEFAULT_SCOPE):
    """二级拓扑 (近端机 → 下挂远端机).

    parent_node_id: 一级画布上的近端机节点 id
    远端机筛选: 同 system_id + product_type='远端机'
    scope: 'big-screen' | 'device-center', 与一级画布同 scope (2026-05-26 独立化)
    """
    if not parent_node_id:
        return jsonify({'error': 'parent_node_id required for level=2'}), 400
    try:
        parent_node_id = int(parent_node_id)
    except (TypeError, ValueError):
        return jsonify({'error': 'parent_node_id must be int'}), 400

    # AGG_MEMBER_DEVICE_FALLBACK: parent_node_id < 0 类型是“聚合成员”, 值是 -device_id
    if parent_node_id < 0:
        parent_node = None
        parent_device = Device.query.get(-parent_node_id)
        if not parent_device:
            return jsonify({'error': 'parent device not found'}), 404
    else:
        parent_node = TopologyNode.query.get(parent_node_id)
        if not parent_node:
            return jsonify({'error': 'parent_node not found'}), 404
        parent_device = Device.query.get(parent_node.device_id) if parent_node.device_id else None
        if not parent_device:
            return jsonify({'error': 'parent device removed'}), 400

    # 二级 canvas: 找 or 建
    canvas = (TopologyCanvas.query
              .filter_by(project_id=project_id, scope=scope, level=2, parent_node_id=parent_node_id)
              .first())
    if not canvas:
        canvas = TopologyCanvas(
            project_id=project_id, scope=scope, level=2,
            parent_node_id=parent_node_id, version=1,
        )
        db.session.add(canvas)
        db.session.flush()
    else:
        for old_node in canvas.nodes.all():
            db.session.delete(old_node)
        db.session.flush()
        canvas.version = (canvas.version or 1) + 1

    summary = {'level': 2, 'parent_device_id': parent_device.id, 'nodes': 0, 'links': 0}

    # 1) 中央近端机节点 (镜像)
    near_node = TopologyNode(
        canvas_id=canvas.id,
        device_id=parent_device.id,
        grid_x=NEAR_NODE_X,
        grid_y=NEAR_NODE_Y,
        is_aggregate=False,
        collapsed=False,
    )
    db.session.add(near_node)
    db.session.flush()
    summary['nodes'] += 1

    # 2) 同 system 远端机 (system_id IS NULL 时也走 NULL 配对)
    q = (db.session.query(Device)
         .join(ProductType, ProductType.id == Device.device_type_id)
         .filter(
             Device.project_id == project_id,
             Device.deleted_at.is_(None),
             ProductType.product_type == '远端机',
         ))
    if parent_device.system_id is None:
        q = q.filter(Device.system_id.is_(None))
    else:
        q = q.filter(Device.system_id == parent_device.system_id)
    far_ends = q.order_by(Device.sort_order, Device.id).all()

    remote_pairs = []  # 收集 (rnode, dev) 给跨频处理用
    for i, dev in enumerate(far_ends):
        row = i // REMOTE_COLS_PER_ROW
        col = i % REMOTE_COLS_PER_ROW
        x = REMOTE_X_START + col * REMOTE_X_STEP
        y = REMOTE_Y_START + row * REMOTE_Y_STEP
        rnode = TopologyNode(
            canvas_id=canvas.id,
            device_id=dev.id,
            grid_x=x, grid_y=y,
            is_aggregate=False, collapsed=False,
        )
        db.session.add(rnode)
        db.session.flush()
        link = TopologyLink(
            canvas_id=canvas.id,
            from_node_id=near_node.id,
            to_node_id=rnode.id,
            link_kind='fiber',
            bidirectional=True,
        )
        db.session.add(link)
        summary['nodes'] += 1
        summary['links'] += 1
        remote_pairs.append((rnode, dev))

    # 5.13 设计变更: 跨频合路器作为远端机的子节点 (devices.parent_id 关联)
    # 每个远端机查 parent_id == r.id 的 cross_band 设备, 放在远端机正下方 + 连线
    CB_Y_OFFSET = 96  # 远端机下方 96px
    CB_Y_STEP = 64    # 多个跨频合路器纵向间距
    summary['cross_band'] = 0
    for rnode, rdev in remote_pairs:
        cross_devs = (db.session.query(Device)
                      .join(ProductType, ProductType.id == Device.device_type_id)
                      .filter(
                          Device.parent_id == rdev.id,
                          Device.deleted_at.is_(None),
                          Device.is_cross_system.is_(True),
                          ProductType.product_type == '合路器',
                          ProductType.sub_type == 'cross_band',
                      )
                      .order_by(Device.sort_order, Device.id)
                      .all())
        for cb_idx, cb_dev in enumerate(cross_devs):
            cb_node = TopologyNode(
                canvas_id=canvas.id,
                device_id=cb_dev.id,
                grid_x=rnode.grid_x,
                grid_y=rnode.grid_y + CB_Y_OFFSET + cb_idx * CB_Y_STEP,
                is_aggregate=False, collapsed=False,
            )
            db.session.add(cb_node)
            db.session.flush()
            db.session.add(TopologyLink(
                canvas_id=canvas.id,
                from_node_id=rnode.id,
                to_node_id=cb_node.id,
                link_kind='fiber',
                bidirectional=True,
            ))
            summary['nodes'] += 1
            summary['links'] += 1
            summary['cross_band'] += 1

    db.session.commit()

    nodes = canvas.nodes.all()
    links = canvas.links.all()
    return jsonify({
        'canvas': canvas.to_dict(),
        'nodes': [n.to_dict() for n in nodes],
        'links': [l.to_dict() for l in links],
        'summary': summary,
    })


@bp.route("/api/topology/canvas/<int:canvas_id>/save-positions", methods=["POST"])
@login_required
def save_node_positions(canvas_id):
    """5.13: 编辑模式保存节点 grid_x/grid_y. body: { nodes: [{id, grid_x, grid_y}] }"""
    body = request.get_json(silent=True) or {}
    items = body.get("nodes") or []
    if not isinstance(items, list):
        return jsonify({"error": "nodes must be array"}), 400

    canvas = TopologyCanvas.query.get(canvas_id)
    if not canvas:
        return jsonify({"error": "canvas not found"}), 404

    by_id = {n.id: n for n in canvas.nodes.all()}
    updated = 0
    for it in items:
        try:
            nid = int(it.get("id"))
            gx = int(it.get("grid_x"))
            gy = int(it.get("grid_y"))
        except (TypeError, ValueError):
            continue
        node = by_id.get(nid)
        if node is None:
            continue
        if node.grid_x != gx or node.grid_y != gy:
            node.grid_x = gx
            node.grid_y = gy
            updated += 1
        # 5.13 member_layout (聚合 member 偏移持久化); 接受 list 或 None
        if "member_layout" in it:
            ml = it.get("member_layout")
            if ml is None or isinstance(ml, list):
                if node.member_layout != ml:
                    node.member_layout = ml
                    updated += 1

    if updated:
        canvas.version = (canvas.version or 1) + 1
    db.session.commit()
    return jsonify({"updated": updated, "version": canvas.version})
