from datetime import datetime, timezone

from app.extensions import db


class Area(db.Model):
    __tablename__ = 'areas'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    name = db.Column(db.String(100), nullable=False)
    center_lng = db.Column(db.Float, nullable=False)
    center_lat = db.Column(db.Float, nullable=False)
    bounds_sw_lng = db.Column(db.Float, nullable=False)
    bounds_sw_lat = db.Column(db.Float, nullable=False)
    bounds_ne_lng = db.Column(db.Float, nullable=False)
    bounds_ne_lat = db.Column(db.Float, nullable=False)
    layer_transform = db.Column(db.JSON, default=lambda: {
        'opacity': 100, 'scale': 100, 'x': 0, 'y': 0, 'rotate': 0
    })
    boundary_polygon = db.Column(db.JSON, nullable=True)  # [[lng,lat], ...] geo polygon for areas without floor plans
    scale = db.Column(db.Float, nullable=True)  # 区域级比例尺 (px/m), 楼层创建未填时 fallback 此值
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)   # 软删除

    floors = db.relationship('Floor', backref='area', cascade='all, delete-orphan',
                             order_by='Floor.sort_order')

    def to_dict(self, include_floors=True):
        d = {
            'id': self.id,
            'project_id': self.project_id,
            'name': self.name,
            'center': [self.center_lng, self.center_lat],
            'bounds': {
                'sw': [self.bounds_sw_lng, self.bounds_sw_lat],
                'ne': [self.bounds_ne_lng, self.bounds_ne_lat],
            },
            'layerTransform': self.layer_transform or {
                'opacity': 100, 'scale': 100, 'x': 0, 'y': 0, 'rotate': 0
            },
            'sort_order': self.sort_order,
            'boundaryPolygon': self.boundary_polygon,
            'scale': self.scale,
        }
        if include_floors:
            d['floors'] = [f.to_dict() for f in self.floors]
        return d


class Floor(db.Model):
    __tablename__ = 'floors'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    sort_order = db.Column(db.Integer, default=0)
    floor_num = db.Column(db.Integer, nullable=True)         # 1, 2, -1 (B1), 0 (G), NULL=未识别
    scale = db.Column(db.Float)                              # 比例尺: 像素/米 (px/m) [契约 v1]. 渲染换算唯一系数. Phase 6 起 indoor_pos 写入要求该字段非空
    ruler_data = db.Column(db.JSON)
    image_path = db.Column(db.String(500))                   # 展示用 (SVG / PNG)
    image_width = db.Column(db.Integer)
    image_height = db.Column(db.Integer)
    image_type = db.Column(db.String(10), default='png')     # 'svg' / 'png' (前端按此分路渲染)
    preview_path = db.Column(db.String(500))                 # 预览 PNG (B+A+A+C: 长边 2400px); image_type='png' 时同 image_path
    image_strategy = db.Column(db.String(10), default='svg') # 'svg'/'png'/'tiles' (tiles 占坑, 后期瓦片化)
    svg_size = db.Column(db.BigInteger)                      # SVG 字节数 (前端按此决定默认底图模式)
    source_path = db.Column(db.String(500))                  # 原始上传文件 (PDF/PNG/JPG)
    source_type = db.Column(db.String(10))                   # 'pdf' / 'png' / 'jpg'
    align_anchor = db.Column(db.JSON)                        # {x, y} 上下层对齐参考点 (图纸像素)
    align_offset = db.Column(db.JSON)                        # {x, y} 用户对齐微调; NULL = {0,0}
    align_ref_floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'), nullable=True)  # 对齐参考楼层, NULL=基准层
    align_offset_abs = db.Column(db.JSON)                     # {x, y} 相对基准层绝对偏移 [契约 v1] 单位=米 (前端 resolveAbsoluteOffset 用各层 scale 换算后累加)
    use_type = db.Column(db.String(50), nullable=True)        # 业态: 商业/办公/停车场/机房/公寓/大堂/餐饮 等
    pivot_anchor = db.Column(db.JSON)                        # {x, y} 第二对齐点(对齐转换层标记); NULL=普通楼层
    alignment_locked = db.Column(db.Boolean, default=False, nullable=False)  # Step 3 用户主动"锁定本层对齐" 状态
    crop_polygon = db.Column(db.JSON)                        # [{x,y},...] 选框 (NULL=全图)
    is_basis = db.Column(db.Boolean, default=False, nullable=False)  # 是否为该 area 的基准楼层 (一 area 至多一个 True)
    original_filename = db.Column(db.String(255))            # 用户上传时的原始文件名
    file_size = db.Column(db.BigInteger)                     # 原始文件字节数
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)   # 软删除

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'area_id': self.area_id,
            'name': self.name,
            'sort_order': self.sort_order,
            'floor_num': self.floor_num,
            'hasFloorPlan': bool(self.image_path),
            'scale': self.scale,
            'rulerData': self.ruler_data,
            'image_width': self.image_width,
            'image_height': self.image_height,
            'image_type': self.image_type or 'png',
            'has_preview': bool(self.preview_path),
            'image_strategy': self.image_strategy or 'svg',
            'svg_size': self.svg_size,
            'has_source': bool(self.source_path),
            'source_type': self.source_type,
            'align_anchor': self.align_anchor,
            'align_offset': self.align_offset or {'x': 0, 'y': 0},
            'align_ref_floor_id': self.align_ref_floor_id,
            'align_offset_abs': self.align_offset_abs or {'x': 0, 'y': 0},
            'use_type': self.use_type,
            'pivot_anchor': self.pivot_anchor,
            'alignment_locked': bool(self.alignment_locked),
            'crop_polygon': self.crop_polygon,
            'is_basis': bool(self.is_basis),
            'original_filename': self.original_filename,
            'file_size': self.file_size,
        }
