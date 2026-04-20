"""同步码：Redis 缓存 4 位大写字母，TTL 7200s，项目级别。

对齐老 NetFlex `ProjectController@getSyncCode`：
- key = sync_code:<project_id>
- value = 4 位大写字母（A-Z）
- TTL = 7200 秒
- 有缓存返回缓存+剩余TTL，无则生成并写入
"""
import secrets
import string
from flask import current_app

try:
    import redis
except ImportError:
    redis = None

_SYNC_CODE_TTL = 7200
_SYNC_CODE_LENGTH = 4
_redis_client = None


def _get_client():
    global _redis_client
    if redis is None:
        return None
    if _redis_client is None:
        url = current_app.config.get('REDIS_URL', 'redis://localhost:6379/0')
        try:
            _redis_client = redis.Redis.from_url(
                url, decode_responses=True,
                socket_connect_timeout=2, socket_timeout=2,
            )
            _redis_client.ping()
        except Exception:
            _redis_client = None
    return _redis_client


def get_or_create_sync_code(project_id: int):
    """返回 (code, ttl_seconds) 或抛 RuntimeError 若 Redis 不可用。"""
    global _redis_client
    client = _get_client()
    if client is None:
        raise RuntimeError('Redis 服务不可用')
    key = f'sync_code:{project_id}'
    try:
        code = client.get(key)
        if code:
            ttl = client.ttl(key)
            return code, max(ttl, 0)
        code = ''.join(secrets.choice(string.ascii_uppercase) for _ in range(_SYNC_CODE_LENGTH))
        client.set(key, code, ex=_SYNC_CODE_TTL)
        return code, _SYNC_CODE_TTL
    except redis.RedisError as e:
        _redis_client = None  # force reconnect next call
        raise RuntimeError(f'Redis 服务不可用: {e}')
