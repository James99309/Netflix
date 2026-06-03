"""北向 Bearer 鉴权 — 契约见 north_api/04_AUTH.md (gw_v1_<token>)."""
from fastapi import Header, HTTPException
from terminal_north.config import config


async def require_north_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, {"code": 401, "message": "missing_bearer", "data": None})
    token = authorization[7:]
    if token not in config.NORTH_TOKENS:
        raise HTTPException(401, {"code": 401, "message": "invalid_token", "data": None})
    return token
