"""reports — north_api/02 §7. gps/bluetooth/cell/basic → 内部 observe."""
from fastapi import APIRouter, Depends, Header, HTTPException
from terminal_north.auth import require_north_token
from terminal_north.envelope import NorthRequest, ok, biz_err
from terminal_north.internal_client import get_internal_client

router = APIRouter(prefix="/v1/terminal", tags=["terminal-report"])


async def _observe(sn: str, kind: str, extra: dict) -> dict:
    r = await get_internal_client().post("/internal/positioning/observe",
                                         json={"sn": sn, "kind": kind, **extra})
    data = r.json() if r.status_code == 200 else {}
    return {"next_second": (data.get("data") or {}).get("next_second", 10)}


@router.post("/report/bluetooth")
async def report_bluetooth(req: NorthRequest, _t: str = Depends(require_north_token),
                           x_terminal_sn: str | None = Header(default=None)):
    if not x_terminal_sn:
        raise HTTPException(400, biz_err(400, "missing_terminal_sn"))
    beacons = req.body.get("beacons") or []
    if not isinstance(beacons, list) or len(beacons) < 3:   # 协议 §5.1 至少 3 个
        raise HTTPException(400, biz_err(400, "beacons_too_few"))
    return ok(await _observe(x_terminal_sn, "bluetooth", {"beacons": beacons}))


@router.post("/report/gps")
async def report_gps(req: NorthRequest, _t: str = Depends(require_north_token),
                     x_terminal_sn: str | None = Header(default=None)):
    if not x_terminal_sn:
        raise HTTPException(400, biz_err(400, "missing_terminal_sn"))
    return ok(await _observe(x_terminal_sn, "gps", {"points": req.body.get("points") or []}))


@router.post("/report/cell")
async def report_cell(req: NorthRequest, _t: str = Depends(require_north_token),
                      x_terminal_sn: str | None = Header(default=None)):
    # 电池遥测 (非定位); 本期仅回 next_second, 落库后续接 device telemetry
    return ok({"next_second": 300})


@router.get("/report/basic")
async def report_basic(_t: str = Depends(require_north_token)):
    return ok({"next_second": 10})


@router.post("/feature/state/report")
async def feature_state_report(req: NorthRequest, _t: str = Depends(require_north_token),
                               x_terminal_sn: str | None = Header(default=None)):
    await get_internal_client().post("/internal/terminal/feature-state", json={
        "sn": x_terminal_sn, "features": req.body.get("features") or {},
        "trigger": req.body.get("trigger")})
    return ok({})


@router.post("/feature/set/result")
async def feature_set_result(req: NorthRequest, _t: str = Depends(require_north_token),
                             x_terminal_sn: str | None = Header(default=None)):
    return ok({"set_id": req.body.get("set_id", 0)})
