from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.beacon import Beacon
from app.models.area import Floor

bp = Blueprint('beacons', __name__)


@bp.route('/api/beacons', methods=['GET'])
def list_beacons():
    floor_id = request.args.get('floor_id')
    if not floor_id:
        return jsonify({'error': 'floor_id is required'}), 400
    try:
        floor_id = int(floor_id)
    except ValueError:
        return jsonify({'error': 'floor_id must be an integer'}), 400

    beacons = Beacon.query.filter_by(floor_id=floor_id).order_by(Beacon.id).all()
    return jsonify([b.to_dict() for b in beacons])


@bp.route('/api/beacons/<int:beacon_id>', methods=['GET'])
def get_beacon(beacon_id):
    beacon = Beacon.query.get_or_404(beacon_id)
    return jsonify(beacon.to_dict())


@bp.route('/api/beacons', methods=['POST'])
def create_beacon():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body is required'}), 400

    # Validate required fields
    for field in ('floor_id', 'anchor_x', 'anchor_y', 'major', 'minor'):
        if data.get(field) is None:
            return jsonify({'error': f'{field} is required'}), 400

    floor_id = data['floor_id']
    major = data['major']
    minor = data['minor']

    # Validate floor exists
    floor = Floor.query.filter_by(id=floor_id).filter(Floor.deleted_at.is_(None)).first()
    if not floor:
        return jsonify({'error': f'Floor {floor_id} not found'}), 404

    # Validate scale is set (Phase 6 enforcement: floor must be calibrated)
    if floor.scale is None:
        return jsonify({'error': 'Floor has no scale calibration. Please calibrate the floor before adding beacons.'}), 400

    # Validate major/minor range
    for field, val in (('major', major), ('minor', minor)):
        if not isinstance(val, int) or not (0 <= val <= 65535):
            return jsonify({'error': f'{field} must be an integer in [0, 65535]'}), 400

    beacon = Beacon(
        floor_id=floor_id,
        anchor_x=float(data['anchor_x']),
        anchor_y=float(data['anchor_y']),
        major=major,
        minor=minor,
        tx_power=data.get('tx_power', -59),
        name=data.get('name'),
        mac_address=data.get('mac_address'),
    )
    db.session.add(beacon)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': f'Beacon with major={major} minor={minor} already exists on this floor'}), 409
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

    return jsonify(beacon.to_dict()), 201


@bp.route('/api/beacons/<int:beacon_id>', methods=['PUT'])
def update_beacon(beacon_id):
    beacon = Beacon.query.get_or_404(beacon_id)
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body is required'}), 400

    if 'anchor_x' in data:
        beacon.anchor_x = float(data['anchor_x'])
    if 'anchor_y' in data:
        beacon.anchor_y = float(data['anchor_y'])
    if 'major' in data:
        val = data['major']
        if not isinstance(val, int) or not (0 <= val <= 65535):
            return jsonify({'error': 'major must be an integer in [0, 65535]'}), 400
        beacon.major = val
    if 'minor' in data:
        val = data['minor']
        if not isinstance(val, int) or not (0 <= val <= 65535):
            return jsonify({'error': 'minor must be an integer in [0, 65535]'}), 400
        beacon.minor = val
    if 'tx_power' in data:
        beacon.tx_power = data['tx_power']
    if 'name' in data:
        beacon.name = data['name']
    if 'mac_address' in data:
        beacon.mac_address = data['mac_address']

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'Beacon with this major/minor already exists on this floor'}), 409
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

    return jsonify(beacon.to_dict())


@bp.route('/api/beacons/<int:beacon_id>', methods=['DELETE'])
def delete_beacon(beacon_id):
    beacon = Beacon.query.get_or_404(beacon_id)
    db.session.delete(beacon)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

    return jsonify({'message': 'Beacon deleted', 'id': beacon_id})
