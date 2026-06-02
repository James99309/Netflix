def list_by_floor(floor_id: int) -> list:
    from app.models import LocationCalibration
    return [{
        'id': c.id, 'floor_id': c.floor_id, 'x_m': c.x_m, 'y_m': c.y_m,
        'rssi_vector': c.rssi_vector,
        'sampled_at': c.sampled_at.isoformat() if c.sampled_at else None,
        'status': c.status, 'notes': c.notes,
    } for c in LocationCalibration.query.filter_by(floor_id=floor_id, status='active').all()]
