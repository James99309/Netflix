"""部门 (组织架构) CRUD + 树形查询.

本地单项目场景, 部门挂在 projects 下 (project_id), 支持 parent_id 自关联形成树。
"""
from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.org import Department, Project
from app.models.personnel import Personnel
from app.utils.auth import login_required, role_required

bp = Blueprint('departments', __name__)


def _require_active(dep_id: int) -> Department | None:
    return Department.query.filter_by(id=dep_id).filter(Department.deleted_at.is_(None)).first()


def _default_project_id() -> int | None:
    p = Project.query.filter(Project.deleted_at.is_(None)).order_by(Project.id.asc()).first()
    return p.id if p else None


@bp.route('/api/departments', methods=['GET'])
@login_required
def list_departments():
    """扁平列表。可选 project_id 过滤 (本地单项目通常不需要指定)."""
    q = Department.query.filter(Department.deleted_at.is_(None))
    pid = request.args.get('project_id', type=int)
    if pid:
        q = q.filter_by(project_id=pid)
    items = q.order_by(Department.sort_order.asc(), Department.id.asc()).all()
    # 附加人员数 (一次聚合查询避免 N+1)
    rows = db.session.query(Personnel.department_id, db.func.count(Personnel.id)) \
        .filter(Personnel.deleted_at.is_(None)) \
        .filter(Personnel.department_id.isnot(None)) \
        .group_by(Personnel.department_id).all()
    count_map = {d: c for d, c in rows}
    out = []
    for d in items:
        row = d.to_dict()
        row['personnel_count'] = count_map.get(d.id, 0)
        out.append(row)
    return jsonify(out)


@bp.route('/api/departments/tree', methods=['GET'])
@login_required
def tree_departments():
    """树结构: [{...dep, children: [...]}]. 无父节点的挂到根。"""
    pid = request.args.get('project_id', type=int) or _default_project_id()
    if not pid:
        return jsonify([])
    q = Department.query.filter(
        Department.deleted_at.is_(None), Department.project_id == pid,
    ).order_by(Department.sort_order.asc(), Department.id.asc())
    items = q.all()

    # 人员数
    rows = db.session.query(Personnel.department_id, db.func.count(Personnel.id)) \
        .filter(Personnel.deleted_at.is_(None)) \
        .filter(Personnel.department_id.isnot(None)) \
        .group_by(Personnel.department_id).all()
    count_map = {d: c for d, c in rows}

    node_map = {}
    roots = []
    for d in items:
        n = d.to_dict()
        n['personnel_count'] = count_map.get(d.id, 0)
        n['children'] = []
        node_map[d.id] = n
    for d in items:
        n = node_map[d.id]
        if d.parent_id and d.parent_id in node_map:
            node_map[d.parent_id]['children'].append(n)
        else:
            roots.append(n)
    return jsonify(roots)


@bp.route('/api/departments', methods=['POST'])
@role_required('admin')
def create_department():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': '部门名称不能为空'}), 400

    pid = data.get('project_id') or _default_project_id()
    if not pid:
        return jsonify({'error': '系统尚未初始化项目, 无法创建部门'}), 400

    parent_id = data.get('parent_id')
    if parent_id:
        parent = _require_active(int(parent_id))
        if not parent:
            return jsonify({'error': '父部门不存在或已删除'}), 400
        if parent.project_id != pid:
            return jsonify({'error': '父部门不属于当前项目'}), 400

    dep = Department(
        project_id=pid,
        parent_id=int(parent_id) if parent_id else None,
        name=name,
        sort_order=int(data.get('sort_order') or 50),
        status=int(data.get('status') or 1),
        tag=data.get('tag') or '',
    )
    db.session.add(dep)
    db.session.commit()
    return jsonify(dep.to_dict()), 201


@bp.route('/api/departments/<int:did>', methods=['PATCH'])
@role_required('admin')
def update_department(did):
    dep = _require_active(did)
    if not dep:
        return jsonify({'error': '部门不存在'}), 404
    data = request.get_json() or {}

    if 'name' in data:
        new_name = (data.get('name') or '').strip()
        if not new_name:
            return jsonify({'error': '部门名称不能为空'}), 400
        dep.name = new_name

    if 'parent_id' in data:
        new_parent_id = data.get('parent_id')
        if new_parent_id in (None, 0, ''):
            dep.parent_id = None
        else:
            new_pid = int(new_parent_id)
            if new_pid == dep.id:
                return jsonify({'error': '不能把自己设为父部门'}), 400
            parent = _require_active(new_pid)
            if not parent:
                return jsonify({'error': '父部门不存在或已删除'}), 400
            if parent.project_id != dep.project_id:
                return jsonify({'error': '父部门不属于当前项目'}), 400
            # 防止循环: 新父不能是当前节点的后代
            cur = parent
            while cur and cur.parent_id:
                if cur.parent_id == dep.id:
                    return jsonify({'error': '不能形成循环引用'}), 400
                cur = Department.query.get(cur.parent_id)
            dep.parent_id = new_pid

    if 'sort_order' in data:
        dep.sort_order = int(data.get('sort_order') or 50)
    if 'status' in data:
        dep.status = int(data.get('status') or 1)
    if 'tag' in data:
        dep.tag = data.get('tag') or ''

    db.session.commit()
    return jsonify(dep.to_dict())


@bp.route('/api/departments/<int:did>', methods=['DELETE'])
@role_required('admin')
def delete_department(did):
    """删除部门。
    - 存在子部门 → 拒绝 (需先处理子部门)
    - 存在人员 → 拒绝 + 返回人员数量 + 建议的两个选项 (前端展示选择)
    - 支持 query ?on_personnel=detach → 先把人员 department_id 置空再删
    """
    dep = _require_active(did)
    if not dep:
        return jsonify({'error': '部门不存在'}), 404

    # 子部门检查
    child_cnt = Department.query.filter_by(parent_id=did).filter(
        Department.deleted_at.is_(None)).count()
    if child_cnt > 0:
        return jsonify({
            'error': f'部门下仍有 {child_cnt} 个子部门, 请先删除或迁移子部门',
            'reason': 'has_children',
            'children_count': child_cnt,
        }), 409

    # 人员检查
    p_cnt = Personnel.query.filter_by(department_id=did).filter(
        Personnel.deleted_at.is_(None)).count()
    if p_cnt > 0:
        action = (request.args.get('on_personnel') or '').lower()
        if action == 'detach':
            # 人员 department_id 置空 (移到"未分配")
            Personnel.query.filter_by(department_id=did).update({'department_id': None})
        else:
            return jsonify({
                'error': f'部门下有 {p_cnt} 名人员, 无法直接删除',
                'reason': 'has_personnel',
                'personnel_count': p_cnt,
                'options': [
                    {'action': 'detach',
                     'label': f'将 {p_cnt} 名人员解绑为"未分配"状态, 然后删除部门',
                     'url': f'/api/departments/{did}?on_personnel=detach'},
                    {'action': 'manual',
                     'label': '取消, 手动把人员迁移到其它部门后再删除'},
                ],
            }), 409

    dep.deleted_at = db.func.now()
    db.session.commit()
    return jsonify({'ok': True, 'detached_personnel': p_cnt if p_cnt > 0 else 0})
