"""Sprint 4: 拓扑画布 / 节点 / 连线 (plan §3 schema).

3 个 model:
  - TopologyCanvas: 一项目可有多张 (level=1 一级, level=2 二级 + parent_node_id)
  - TopologyNode:   画布上节点, 引用 device (软删后 device_id 置 NULL 但节点保留)
                    is_aggregate=True 时代表聚合节点 (aggregate_device_ids 存成员)
  - TopologyLink:   节点之间连线, 双向标志 + 连线类型 (cable/fiber/wireless)
"""
from datetime import datetime, timezone

from app.extensions import db


class TopologyCanvas(db.Model):
    __tablename__ = 'topology_canvases'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    # 2026-05-26: scope 独立化 - 大屏 / 设备中心 各自一份画布, 互不影响
    #   历史 canvas 默认 'big-screen', 设备中心首次进入时 GET 自动建空白 'device-center' canvas
    scope = db.Column(db.String(32), nullable=False, default='big-screen', server_default='big-screen')
    level = db.Column(db.Integer, nullable=False)  # 1 (一级) | 2 (二级)
    parent_node_id = db.Column(db.Integer)  # 二级时指向一级近端机节点
    layout_data = db.Column(db.JSON)  # 全画布 dump (导入导出预留, 一期不用)
    edited_by = db.Column(db.Integer, db.ForeignKey('users.id'))  # 当前编辑锁占用者
    edited_at = db.Column(db.DateTime)  # 心跳时间, 60s 内有效
    version = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    nodes = db.relationship(
        'TopologyNode',
        backref='canvas',
        cascade='all, delete-orphan',
        lazy='dynamic',
    )
    links = db.relationship(
        'TopologyLink',
        backref='canvas',
        cascade='all, delete-orphan',
        lazy='dynamic',
    )

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'scope': self.scope,
            'level': self.level,
            'parent_node_id': self.parent_node_id,
            'edited_by': self.edited_by,
            'edited_at': self.edited_at.isoformat() if self.edited_at else None,
            'version': self.version,
        }


class TopologyNode(db.Model):
    __tablename__ = 'topology_nodes'

    id = db.Column(db.Integer, primary_key=True)
    canvas_id = db.Column(
        db.Integer,
        db.ForeignKey('topology_canvases.id', ondelete='CASCADE'),
        nullable=False,
    )
    device_id = db.Column(
        db.Integer,
        db.ForeignKey('devices.id', ondelete='SET NULL'),
    )  # 软删后置 NULL, 节点保留
    grid_x = db.Column(db.Integer, nullable=False)
    grid_y = db.Column(db.Integer, nullable=False)
    is_aggregate = db.Column(db.Boolean, default=False)
    aggregate_device_ids = db.Column(db.JSON)  # 聚合时成员 device id 数组
    collapsed = db.Column(db.Boolean, default=True)
    # 5.13: 聚合展开后 member 自定义偏移列表 [{m_idx, dx, dy}, ...]; 缺时前端 fallback 网格排列
    member_layout = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'canvas_id': self.canvas_id,
            'device_id': self.device_id,
            'grid_x': self.grid_x,
            'grid_y': self.grid_y,
            'is_aggregate': self.is_aggregate,
            'aggregate_device_ids': self.aggregate_device_ids,
            'collapsed': self.collapsed,
            'member_layout': self.member_layout,
        }


class TopologyLink(db.Model):
    __tablename__ = 'topology_links'

    id = db.Column(db.Integer, primary_key=True)
    canvas_id = db.Column(
        db.Integer,
        db.ForeignKey('topology_canvases.id', ondelete='CASCADE'),
        nullable=False,
    )
    from_node_id = db.Column(
        db.Integer,
        db.ForeignKey('topology_nodes.id', ondelete='CASCADE'),
        nullable=False,
    )
    to_node_id = db.Column(
        db.Integer,
        db.ForeignKey('topology_nodes.id', ondelete='CASCADE'),
        nullable=False,
    )
    link_kind = db.Column(db.String(32))  # 'cable' | 'fiber' | 'wireless'
    bidirectional = db.Column(db.Boolean, default=True)
    link_metrics = db.Column(db.JSON)  # 预留: 实时 RSSI / 光衰
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'canvas_id': self.canvas_id,
            'from_node_id': self.from_node_id,
            'to_node_id': self.to_node_id,
            'link_kind': self.link_kind,
            'bidirectional': self.bidirectional,
            'link_metrics': self.link_metrics,
        }
