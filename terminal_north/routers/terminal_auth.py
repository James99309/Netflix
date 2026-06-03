"""登录链 — north_api/02 §3/§4. 密码登录走内部 API; 扫码 stub (S6 未启用)."""
from fastapi import APIRouter, Depends, Header, HTTPException
from terminal_north.auth import require_north_token
from terminal_north.envelope import NorthRequest, ok, biz_err
from terminal_north.internal_client import get_internal_client
from terminal_north.session_registry import registry

router = APIRouter(prefix="/v1/terminal", tags=["terminal-auth"])


@router.post("/init")
async def terminal_init(req: NorthRequest, _t: str = Depends(require_north_token),
                        x_terminal_sn: str | None = Header(default=None)):
    return ok({"next_second": 2, "features": {
        "voice_4g": True, "patrol": True, "order": True,
        "bluetooth_report": True, "gps_report": True}})


@router.post("/login")
async def terminal_login(req: NorthRequest, _t: str = Depends(require_north_token),
                         x_terminal_sn: str | None = Header(default=None)):
    sn = x_terminal_sn or req.body.get("sn")
    if not sn:
        raise HTTPException(400, biz_err(400, "missing_sn"))
    r = await get_internal_client().post("/internal/terminal/login", json={
        "sn": sn, "username": req.body.get("username"), "password": req.body.get("password")})
    data = r.json()
    if r.status_code != 200 or data.get("code") != 0:
        raise HTTPException(r.status_code if r.status_code >= 400 else 401,
                            biz_err(data.get("code", 401), data.get("message", "login_failed")))
    token = data["data"]["token"]
    registry.set(sn, token=token, user_info=data["data"].get("user_info"))
    return ok({"token": token, "expires_at": None})


@router.post("/logout")
async def terminal_logout(req: NorthRequest, _t: str = Depends(require_north_token),
                          x_terminal_sn: str | None = Header(default=None)):
    sn = x_terminal_sn or req.body.get("sn")
    await get_internal_client().post("/internal/terminal/logout", json={"sn": sn})
    registry.drop(sn)
    return ok({})


@router.get("/user/info")
async def terminal_user_info(_t: str = Depends(require_north_token),
                             x_terminal_sn: str | None = Header(default=None)):
    r = await get_internal_client().get("/internal/terminal/user-info", params={"sn": x_terminal_sn})
    if r.status_code != 200:
        raise HTTPException(404, biz_err(404, "no_user"))
    return ok(r.json()["data"])


@router.post("/login/qrcode")
async def login_qrcode(req: NorthRequest, _t: str = Depends(require_north_token),
                       x_terminal_sn: str | None = Header(default=None)):
    # S6: 扫码登录未启用 (stub). 终端会回退密码登录.
    return ok({"qr_content": "", "qrid": "", "expires_in": 0})


@router.post("/login/qr_poll")
async def login_qr_poll(req: NorthRequest, _t: str = Depends(require_north_token)):
    # status=2 已过期/未启用 → 终端停止轮询
    return ok({"status": 2})
