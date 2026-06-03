"""terminal_north FastAPI 入口."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from terminal_north.routers import health
from terminal_north.routers import terminal_auth
from terminal_north.routers import terminal_report
from terminal_north.routers import gateway_session
from terminal_north.routers import stubs
from terminal_north.ws import subscribe as ws_subscribe


@asynccontextmanager
async def lifespan(app: FastAPI):
    # WSManager / InternalClient 在后续 Task 接入
    yield
    try:
        from terminal_north.internal_client import get_internal_client
        await get_internal_client().aclose()
    except Exception:
        pass


def create_app() -> FastAPI:
    app = FastAPI(title="netflex-terminal-north", lifespan=lifespan)

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        # If detail is already a dict with our envelope keys, return it flat.
        if isinstance(exc.detail, dict) and "message" in exc.detail:
            return JSONResponse(status_code=exc.status_code, content=exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.status_code, "message": str(exc.detail), "data": None},
        )

    app.include_router(health.router)
    app.include_router(terminal_auth.router)
    app.include_router(terminal_report.router)
    app.include_router(gateway_session.router)
    app.include_router(stubs.router)
    app.include_router(ws_subscribe.router)
    return app


app = create_app()
