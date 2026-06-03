"""未接入业务的北向端点 — 契约合法最小响应 (Spec B 范围外, 后续 sprint 接).
patrol/orders → 空列表; stat → 全 0; 写类 → code:0. /stat 必须声明在 /{id} 之前."""
from fastapi import APIRouter, Depends
from terminal_north.auth import require_north_token
from terminal_north.envelope import NorthRequest, ok

router = APIRouter(prefix="/v1/terminal", tags=["stubs"])


@router.get("/patrol/tasks")
async def patrol_tasks(_t: str = Depends(require_north_token)):
    return ok({"list": [], "total": 0})


@router.get("/patrol/tasks/stat")
async def patrol_stat(_t: str = Depends(require_north_token)):
    return ok({"counts": {"0": 0, "1": 0, "2": 0, "3": 0, "4": 0}, "total": 0})


@router.get("/patrol/tasks/{task_id}")
async def patrol_task_info(task_id: int, _t: str = Depends(require_north_token)):
    return ok({"id": task_id})


@router.post("/patrol/exception")
async def patrol_exception(req: NorthRequest, _t: str = Depends(require_north_token)):
    return ok({"exception_id": 0, "audit_status": 0})


@router.get("/patrol/test_point")
async def patrol_test_point(_t: str = Depends(require_north_token)):
    return ok({})


@router.get("/orders")
async def orders(_t: str = Depends(require_north_token)):
    return ok({"list": [], "total": 0})


@router.get("/orders/stat")
async def orders_stat(_t: str = Depends(require_north_token)):
    return ok({"counts": {"0": 0, "1": 0, "2": 0, "3": 0}, "total": 0})


@router.get("/orders/{order_id}")
async def order_info(order_id: int, _t: str = Depends(require_north_token)):
    return ok({"id": order_id})


@router.post("/orders/{order_id}/complete")
async def order_complete(order_id: int, _t: str = Depends(require_north_token)):
    return ok({"id": order_id, "status": 2})


@router.post("/remote_action/result")
async def remote_action_result(req: NorthRequest, _t: str = Depends(require_north_token)):
    return ok({"action_id": req.body.get("action_id", 0)})


@router.post("/upload/image")
async def upload_image(_t: str = Depends(require_north_token)):
    return ok({"url": "", "expires_at": None})
