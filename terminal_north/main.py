"""terminal_north FastAPI 入口."""
from contextlib import asynccontextmanager
from fastapi import FastAPI

from terminal_north.routers import health


@asynccontextmanager
async def lifespan(app: FastAPI):
    # WSManager / InternalClient 在后续 Task 接入
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="netflex-terminal-north", lifespan=lifespan)
    app.include_router(health.router)
    return app


app = create_app()
