"""health/version — north_api/02 §2. 无需 Bearer. 含一个受 Bearer 保护的探针 /v1/_authping."""
import time
from fastapi import APIRouter, Depends
from terminal_north.config import config
from terminal_north.envelope import ok
from terminal_north.auth import require_north_token

router = APIRouter(prefix="/v1", tags=["health"])
_START = time.time()


@router.get("/health")
async def health():
    return ok({"status": "healthy", "uptime_seconds": int(time.time() - _START)})


@router.get("/version")
async def version():
    return ok({
        "platform_version": config.PLATFORM_VERSION,
        "north_api_versions": config.NORTH_API_VERSIONS,
        "supported_terminal_protocol": config.SUPPORTED_TERMINAL_PROTOCOL,
    })


@router.post("/_authping")
async def auth_ping(_tok: str = Depends(require_north_token)):
    return ok({})
