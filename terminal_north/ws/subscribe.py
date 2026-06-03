"""WS /v1/gateway/subscribe — 平台 WS 服务端 (north_api/03)."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Header
from terminal_north.config import config
from terminal_north.ws.manager import get_ws_manager

router = APIRouter()


@router.websocket("/v1/gateway/subscribe")
async def subscribe(ws: WebSocket, authorization: str | None = Header(default=None),
                    x_gateway_id: str | None = Header(default=None)):
    token = authorization[7:] if authorization and authorization.startswith("Bearer ") else None
    if token not in config.NORTH_TOKENS:
        await ws.close(code=4401)
        return
    await ws.accept()
    mgr = get_ws_manager()
    await mgr.attach(ws, x_gateway_id or "gw-?")
    try:
        while True:
            msg = await ws.receive_json()
            if msg.get("kind") == "ping":
                await ws.send_json({"kind": "pong", "ts": msg.get("ts")})
            # kind == "ack": 本期仅消费 (push_ack 由 session 路由处理)
    except WebSocketDisconnect:
        mgr.detach(ws)
