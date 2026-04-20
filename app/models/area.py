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
    scale = db.Column(db.Float)
    ruler_data = db.Column(db.JSON)
    image_path = db.Column(db.String(500))
    image_width = db.Column(db.Integer)
    image_height = db.Column(db.Integer)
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
            'hasFloorPlan': bool(self.image_path),
            'scale': self.scale,
            'rulerData': self.ruler_data,
            'image_width': self.image_width,
            'image_height': self.image_height,
        }
