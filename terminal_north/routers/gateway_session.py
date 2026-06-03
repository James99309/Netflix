"""会话事件 — north_api/02 §10. session online/offline/superseded/push_ack."""
from fastapi import APIRouter, Depends
from terminal_north.auth import require_north_token
from terminal_north.envelope import ok
from terminal_north.internal_client import get_internal_client
from terminal_north.session_registry import registry
from terminal_north.ws import get_ws_manager

router = APIRouter(prefix="/v1/gateway/session", tags=["session"])


async def _sess(sn: str, kind: str):
    await get_internal_client().post("/internal/terminal/session", json={"sn": sn, "kind": kind})


@router.post("/online")
async def online(payload: dict, _t: str = Depends(require_north_token)):
    sn = payload.get("sn")
    get_ws_manager().mark_online(sn)
    await get_ws_manager().replay(sn)
    await _sess(sn, "online")
    return ok({})


@router.post("/offline")
async def offline(payload: dict, _t: str = Depends(require_north_token)):
    sn = payload.get("sn")
    get_ws_manager().mark_offline(sn)
    await _sess(sn, "offline")
    return ok({})


@router.post("/superseded")
async def superseded(payload: dict, _t: str = Depends(require_north_token)):
    await _sess(payload.get("sn"), "superseded")
    return ok({})


@router.post("/push_ack")
async def push_ack(payload: dict, _t: str = Depends(require_north_token)):
    eid = payload.get("event_id")
    if eid:
        registry.seen("ack:" + eid)   # 幂等记录 (重复 ack 也返回 ok)
    return ok({})
