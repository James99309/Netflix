"""北向 HTTP 信封 — 契约见 north_api/02_HTTP_ENDPOINTS.md.
请求: {trace_id, ts, body}. 响应: {code, message, data}."""
from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field


class NorthRequest(BaseModel):
    trace_id: str = ""
    ts: int = 0
    body: dict[str, Any] = Field(default_factory=dict)
    model_config = {"extra": "ignore"}


def ok(data: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"code": 0, "message": "ok", "data": data or {}}


def biz_err(code: int, message: str) -> dict[str, Any]:
    return {"code": code, "message": message, "data": None}
