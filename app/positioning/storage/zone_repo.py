def list_by_floor(floor_id: int) -> list:
    from app.models import FloorZone
    return [{
        'id': z.id, 'floor_id': z.floor_id, 'name': z.name,
        'polygon': z.polygon, 'scene_key': z.scene_key, 'override_n': z.override_n,
    } for z in FloorZone.query.filter_by(floor_id=floor_id).all()]
