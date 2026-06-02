"""LocationRule CRUD (配置中心). 全量 PUT 走 AlarmRules 套路."""
from datetime import datetime, timezone
from app.extensions import db


def _invalidate():
    from app.positioning.engine.rules.rules_cache import get_rules_cache
    get_rules_cache().invalidate()


def get_all() -> dict:
    return {
        'global': _get_singleton('global'),
        'scenes': _list_by_scope('scene'),
        'walls': _list_by_scope('wall'),
        'beacon_defaults': _list_by_scope('beacon_default'),
        'coverage_thresholds': _get_singleton('coverage'),
        'kpi': _get_singleton('kpi'),
        'floor_mappings': _list_by_scope('floor_mapping'),
    }


def get_by_scope(scope: str):
    if scope in ('global', 'coverage', 'kpi'):
        return _get_singleton(scope)
    return _list_by_scope(scope)


# === 全量 PUT (7 scope 一次写) ===
_SCOPE_MAP = {
    'global': 'global', 'scenes': 'scene', 'walls': 'wall',
    'beacon_defaults': 'beacon_default', 'coverage_thresholds': 'coverage',
    'kpi': 'kpi', 'floor_mappings': 'floor_mapping',
}
_SINGLETON_KEYS = {'global', 'coverage_thresholds', 'kpi'}


def put_all(payload: dict, user_id: int) -> None:
    try:
        for key, items in payload.items():
            scope = _SCOPE_MAP.get(key)
            if not scope:
                continue
            if key in _SINGLETON_KEYS:
                _put_singleton(scope, items, user_id)
            else:
                _put_list(scope, items, user_id)
        db.session.commit()
        _invalidate()
    except Exception:
        db.session.rollback()
        raise


# === 单条 CRUD ===
def create_one(scope: str, item: dict, user_id: int) -> int:
    from app.models import LocationRule
    key = item.get('key')
    r = LocationRule(scope=scope, key=str(key) if key is not None else None,
                     name=item.get('name'), parameters=item.get('parameters', {}),
                     updated_by=user_id, is_active=True)
    db.session.add(r)
    db.session.commit()
    _invalidate()
    return r.id


def update_one(rid: int, item: dict, user_id: int) -> bool:
    from app.models import LocationRule
    r = LocationRule.query.get(rid)
    if r is None:
        return False
    if 'name' in item:
        r.name = item['name']
    if 'parameters' in item:
        r.parameters = item['parameters']
    if 'key' in item and item['key'] is not None:
        r.key = str(item['key'])
    if 'is_active' in item:
        r.is_active = bool(item['is_active'])
    r.updated_by = user_id
    r.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    _invalidate()
    return True


def delete_one(rid: int) -> bool:
    from app.models import LocationRule
    r = LocationRule.query.get(rid)
    if r is None:
        return False
    if r.key == 'singleton':
        raise ValueError('singleton rule cannot be deleted')
    db.session.delete(r)
    db.session.commit()
    _invalidate()
    return True


def restore_defaults(scope: str, user_id: int) -> None:
    from app.models import LocationRule
    from app.positioning.engine.rules.defaults import (
        GLOBAL_PARAMS_DEFAULTS, SCENE_DEFAULTS, WALL_DEFAULTS,
        BEACON_DEFAULTS, COVERAGE_THRESHOLDS_DEFAULT, KPI_PARAMS_DEFAULTS,
    )
    targets = (['global', 'scene', 'wall', 'beacon_default', 'coverage', 'kpi']
               if scope == 'all' else [scope])
    for sc in targets:
        LocationRule.query.filter_by(scope=sc).delete()
        if sc == 'global':
            db.session.add(LocationRule(scope='global', key='singleton', name='全局参数',
                parameters=GLOBAL_PARAMS_DEFAULTS, updated_by=user_id, is_active=True))
        elif sc == 'scene':
            for s in SCENE_DEFAULTS:
                db.session.add(LocationRule(scope='scene', key=s['key'], name=s['name'],
                    parameters={'name': s['name'], 'n': s['n'], 'description': s['description']},
                    updated_by=user_id, is_active=True))
        elif sc == 'wall':
            for w in WALL_DEFAULTS:
                db.session.add(LocationRule(scope='wall', key=w['key'], name=w['name'],
                    parameters={'name': w['name'], 'extra_db': w['extra_db'], 'color': w['color']},
                    updated_by=user_id, is_active=True))
        elif sc == 'beacon_default':
            for b in BEACON_DEFAULTS:
                db.session.add(LocationRule(scope='beacon_default', key=b['key'], name=b['name'],
                    parameters=b['parameters'], updated_by=user_id, is_active=True))
        elif sc == 'coverage':
            db.session.add(LocationRule(scope='coverage', key='singleton', name='覆盖判定阈值',
                parameters=COVERAGE_THRESHOLDS_DEFAULT, updated_by=user_id, is_active=True))
        elif sc == 'kpi':
            db.session.add(LocationRule(scope='kpi', key='singleton', name='业务 KPI',
                parameters=KPI_PARAMS_DEFAULTS, updated_by=user_id, is_active=True))
    db.session.commit()
    _invalidate()


# === helpers ===
def _get_singleton(scope: str):
    from app.models import LocationRule
    r = LocationRule.query.filter_by(scope=scope, key='singleton', is_active=True).first()
    return r.parameters if r else None


def _list_by_scope(scope: str) -> list:
    from app.models import LocationRule
    rows = LocationRule.query.filter_by(scope=scope, is_active=True).all()
    return [{'id': r.id, 'key': r.key, 'name': r.name, 'parameters': r.parameters} for r in rows]


def _put_singleton(scope: str, params, user_id: int):
    from app.models import LocationRule
    r = LocationRule.query.filter_by(scope=scope, key='singleton').first()
    if r is None:
        db.session.add(LocationRule(scope=scope, key='singleton', parameters=params,
                                    updated_by=user_id, is_active=True))
    else:
        r.parameters = params
        r.updated_by = user_id
        r.updated_at = datetime.now(timezone.utc)
        r.is_active = True


def _put_list(scope: str, items: list, user_id: int):
    """全量替换: 软删旧 active (is_active=false) + 新写入 (部分唯一索引允许历史行)."""
    from app.models import LocationRule
    LocationRule.query.filter_by(scope=scope, is_active=True).update({'is_active': False})
    for item in items or []:
        key = item.get('key')
        if not key:
            continue
        db.session.add(LocationRule(scope=scope, key=str(key), name=item.get('name'),
            parameters=item.get('parameters', {}), updated_by=user_id, is_active=True))
