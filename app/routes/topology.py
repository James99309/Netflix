"""Sprint 4 拓扑模式 endpoints.

T1 范围 (本提交):
  - GET /api/topology/canvas/<project_id>?level=1[&parent_node_id=X]
    画布不存在时 (level=1) 自动创建空画布; level=2 必须传 parent_node_id

后续 T2/T3 加:
  - POST /api/topology/canvas/<project_id>/auto-layout
  - POST/PUT/DELETE /api/topology/nodes
  - POST/PUT/DELETE /api/topology/links
  - 编辑锁 (lock / unlock / heartbeat)
"""
from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.topology import TopologyCanvas
from app.utils.auth import login_required


bp = Blueprint('topology', __name__)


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
