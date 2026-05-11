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

    if level not in (1, 2):
        return jsonify({'error': 'level must be 1 or 2'}), 400

    q = TopologyCanvas.query.filter_by(project_id=project_id, level=level)
    if level == 2:
        if not parent_node_id:
            return jsonify({'error': 'parent_node_id required for level=2'}), 400
        q = q.filter_by(parent_node_id=parent_node_id)

    canvas = q.first()
    if not canvas:
        if level == 1:
            # 一级画布: 不存在自动创建空画布 (项目首次进入拓扑模式时)
            canvas = TopologyCanvas(project_id=project_id, level=1, version=1)
            db.session.add(canvas)
            db.session.commit()
        else:
            return jsonify({'error': 'canvas not found'}), 404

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
    """自动布局向导: 按 系统/产品类型 生成一级拓扑.

    算法 (T2 简化版):
      - 每个 system 一个水平泳道
      - 5 列: 信道机 → 同频合路器 → 分路器 → 双工器 → 近端机
      - 同系统内同列设备纵向并排
      - 连线: 同系统相邻列的代表节点 (第一个设备) 之间各连一根 (避免 N×M 视觉混乱)
      - 跨频合路器 (sub_type='cross_band'): 项目级单独放右下角

    先清空当前一级画布的 nodes + links 再重建.
    返: { canvas, nodes, links }
    """
    canvas = (TopologyCanvas.query
              .filter_by(project_id=project_id, level=1)
              .first())
    if not canvas:
        canvas = TopologyCanvas(project_id=project_id, level=1, version=1)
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

    sys_count = 0  # 用于跨频合路器 y 基线
    summary = {'systems': 0, 'nodes': 0, 'links': 0, 'cross_band': 0}

    for sys_idx, system in enumerate(systems):
        lane_y_base = START_Y + sys_idx * LANE_HEIGHT
        prev_col_first_node = None

        for col_idx, col_def in enumerate(LAYOUT_COLS):
            col_type = col_def['col_type']
            sub_type = col_def['sub_type']

            q = (db.session.query(Device)
                 .join(ProductType, ProductType.id == Device.device_type_id)
                 .filter(
                     Device.project_id == project_id,
                     Device.system_id == system.id,
                     Device.deleted_at.is_(None),
                     ProductType.product_type == col_type,
                 ))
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

    # 跨频合路器 (项目级, 右下角)
    cross_band_devices = (db.session.query(Device)
                          .join(ProductType, ProductType.id == Device.device_type_id)
                          .filter(
                              Device.project_id == project_id,
                              Device.deleted_at.is_(None),
                              ProductType.product_type == '合路器',
                              ProductType.sub_type == 'cross_band',
                          )
                          .order_by(Device.sort_order, Device.id)
                          .all())
    if cross_band_devices:
        cb_x = START_X + len(LAYOUT_COLS) * COL_WIDTH + 80
        cb_y_base = START_Y + max(sys_count, 1) * LANE_HEIGHT
        for d_idx, dev in enumerate(cross_band_devices):
            node = TopologyNode(
                canvas_id=canvas.id,
                device_id=dev.id,
                grid_x=cb_x,
                grid_y=cb_y_base + d_idx * ROW_SPACING,
                is_aggregate=False,
                collapsed=False,
            )
            db.session.add(node)
            summary['nodes'] += 1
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
