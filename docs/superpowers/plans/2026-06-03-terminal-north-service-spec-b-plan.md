# 终端北向接入服务 (PNR2100/P2) 定位切片 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 平台侧落地一个独立 FastAPI 服务 `netflex-terminal-north`，终结 tcp2tcp 中间件的北向契约（定位必需子集），把 PNR2100 的 GPS/蓝牙/电量数据经内部 API 喂入 netflex-app 复用 Spec A 定位流水线，落到"当前登录的人"，与 P1 终端在实时定位页统一呈现。

**Architecture:** 独立 FastAPI（协议边：契约终结 + Bearer + 会话/幂等/WS/离线队列 + 归一映射）→ 内部 HTTP（`X-Internal-Token`）→ netflex-app Flask（大脑：鉴权、`terminal_sessions` 归属、P2 adapter → `pipeline.process` → `device_position_current` + `sse_hub`）。定位必须回 app 进程跑（`sse_hub` 在 app 进程内存）。

**Tech Stack:** FastAPI + uvicorn + httpx + pydantic + websockets（新服务）；Flask + SQLAlchemy + Timescale PG（既有平台）；pytest。参考实现 = `D:\ETC_project\Netflex_tcp2tcp\mock_platform`（FastAPI，逐端点同构，测试向量可复用）。

**部署纪律（关键）：** 服务器 `/root/Netflex_claude/Netflex`，分支 `feat/location-service-platform`，**本地不同步**，全程 SSH。dev 模式：netflex-app 改 `*.py` Flask 自动 reload；terminal_north 用 `uvicorn --reload` 热挂。每 Sprint 末 `make deploy`（prod 镜像 baked 源码，见 memory `feedback_make_deploy_not_build_fe`）。**不主动 commit**——每 Task 末给出 commit 命令但由执行者/用户确认节奏。

**北向契约权威来源：** `D:\ETC_project\Netflex_tcp2tcp\docs\north_api\02_HTTP_ENDPOINTS.md`（HTTP）、`03_WS_PROTOCOL.md`（WS）、`04_AUTH.md`（Bearer）。Spec：服务器 `docs/superpowers/specs/2026-06-03-terminal-north-service-spec-b.md`。

---

## 文件结构

### 新服务 `terminal_north/`（Netflex_claude/Netflex/terminal_north/，与 app/ 同仓，运行时不 import app）
```
terminal_north/
  __init__.py
  main.py                  # FastAPI app + 挂载路由 + lifespan(启停 WSManager/InternalClient)
  config.py                # 读 env: NETFLEX_NORTH_TOKEN / INTERNAL_API_URL / INTERNAL_API_TOKEN / NORTH_BIND
  auth.py                  # require_north_token (Bearer 依赖)
  envelope.py              # NorthRequest 模型 + ok()/biz_err() 助手
  internal_client.py       # InternalClient: httpx → netflex-app /internal/*
  session_registry.py      # SessionRegistry: SN→{token,device_id,personnel_id,...} 内存 + ack 幂等去重
  routers/
    __init__.py
    health.py              # /v1/health /v1/version
    terminal_auth.py       # init/login/login.qrcode/qr_poll/logout/user.info
    terminal_report.py     # report/{gps,bluetooth,cell,basic} + feature/{set.result,state.report}
    gateway_session.py     # session/{online,offline,superseded,push_ack}
    stubs.py               # patrol/* orders/* remote_action/result upload/image (契约最小响应)
  ws/
    __init__.py            # get_ws_manager() 单例
    manager.py             # WSManager: 连接注册/心跳/离线队列/ack/push
    subscribe.py           # WS /v1/gateway/subscribe
  Dockerfile
  requirements.txt
  tests/                   # pytest (TestClient)
    conftest.py
    test_health.py test_auth_bearer.py test_report.py
    test_session.py test_ws.py test_stubs.py
```

### netflex-app 改动
```
app/models/terminal_session.py                              # 新: TerminalSession 模型
app/services/terminal_identity.py                           # 新: 登录会话 + resolve_personnel_for_device()
app/routes/internal_terminal.py                             # 新: /internal/* 蓝图
app/positioning/adapters/pnr2100.py                         # 新: P2 adapter
app/positioning/engine/observation.py                       # 改: BeaconObservation 加 major/minor
app/positioning/engine/strategies/nearest_beacon_v1.py      # 改: 取最强 RSSI + (major,minor) 解析
app/services/presence_calculator.py                         # 改: 归属走 resolver
app/routes/personnel.py                                     # 改: _attach_live_pos 归属走 resolver
app/__init__.py                                             # 改: _auto_migrate 建表 + 注册蓝图
app/routes/__init__.py                                      # 改: register internal_terminal_bp
```

### 部署
```
docker-compose.bundle.yml   # 改: 加 netflex-terminal-north 服务
docker-compose.dev.yml      # 改: terminal_north 热挂 + uvicorn --reload
Makefile                    # 改: terminal-north build/up/logs + smoke 扩展
```

---

# Sprint S6.1 — 服务骨架 + Bearer + health + 部署

## Task 1: terminal_north FastAPI 骨架（app / config / envelope / auth）

**Files:**
- Create: `terminal_north/__init__.py`, `terminal_north/config.py`, `terminal_north/envelope.py`, `terminal_north/auth.py`, `terminal_north/main.py`, `terminal_north/requirements.txt`
- Test: `terminal_north/tests/conftest.py`

- [ ] **Step 1: requirements + 空包**

`terminal_north/requirements.txt`:
```
fastapi==0.115.6
uvicorn[standard]==0.34.0
httpx==0.28.1
pydantic==2.10.4
websockets==14.1
pytest==8.3.4
```
`terminal_north/__init__.py`: 空文件。

- [ ] **Step 2: config.py（读 env）**

`terminal_north/config.py`:
```python
"""terminal_north 配置 — 全部走 env, 无默认 secret."""
import os


class Config:
    # 与 tcp2tcp 中间件共享的北向 Bearer token(逗号分隔支持轮换)
    NORTH_TOKENS = frozenset(
        t.strip() for t in os.environ.get("NETFLEX_NORTH_TOKEN", "").split(",") if t.strip()
    )
    # netflex-app 内部 API
    INTERNAL_API_URL = os.environ.get("INTERNAL_API_URL", "http://app:5001").rstrip("/")
    INTERNAL_API_TOKEN = os.environ.get("INTERNAL_API_TOKEN", "")
    # 平台版本协商
    PLATFORM_VERSION = os.environ.get("PLATFORM_VERSION", "spec-b-0.1")
    NORTH_API_VERSIONS = ["1.0"]
    SUPPORTED_TERMINAL_PROTOCOL = ["v1.2"]


config = Config()
```

- [ ] **Step 3: envelope.py（请求/响应契约）**

`terminal_north/envelope.py`:
```python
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
```

- [ ] **Step 4: auth.py（Bearer 依赖）**

`terminal_north/auth.py`:
```python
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
```

- [ ] **Step 5: main.py（app + lifespan）**

`terminal_north/main.py`:
```python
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
```

- [ ] **Step 6: conftest.py（TestClient fixture + token）**

`terminal_north/tests/conftest.py`:
```python
import os
os.environ.setdefault("NETFLEX_NORTH_TOKEN", "gw_v1_testtoken")
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from terminal_north.main import create_app
    return TestClient(create_app())


@pytest.fixture
def auth_headers():
    return {"Authorization": "Bearer gw_v1_testtoken"}
```

- [ ] **Step 7: Commit**
```bash
git add terminal_north/__init__.py terminal_north/config.py terminal_north/envelope.py \
        terminal_north/auth.py terminal_north/main.py terminal_north/requirements.txt \
        terminal_north/tests/conftest.py
git commit -m "feat(terminal-north): S6.1 FastAPI 骨架 + config/envelope/auth"
```

---

## Task 2: health/version 端点 + Bearer 测试

**Files:**
- Create: `terminal_north/routers/__init__.py`, `terminal_north/routers/health.py`
- Test: `terminal_north/tests/test_health.py`, `terminal_north/tests/test_auth_bearer.py`

- [ ] **Step 1: 写失败测试**

`terminal_north/tests/test_health.py`:
```python
def test_health_ok(client):
    r = client.get("/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == 0
    assert body["data"]["status"] == "healthy"


def test_version(client):
    r = client.get("/v1/version")
    assert r.status_code == 200
    assert "1.0" in r.json()["data"]["north_api_versions"]
```
`terminal_north/tests/test_auth_bearer.py`:
```python
def test_missing_bearer_401(client):
    r = client.post("/v1/terminal/report/basic", json={"trace_id": "t", "ts": 0, "body": {}})
    assert r.status_code == 401
    assert r.json()["message"] in ("missing_bearer", "invalid_token")


def test_bad_token_401(client):
    r = client.post("/v1/terminal/report/basic",
                    headers={"Authorization": "Bearer wrong"},
                    json={"trace_id": "t", "ts": 0, "body": {}})
    assert r.status_code == 401
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_health.py -v`
Expected: FAIL（404 / 路由不存在）

- [ ] **Step 3: health 路由**

`terminal_north/routers/__init__.py`: 空。
`terminal_north/routers/health.py`:
```python
"""health/version — north_api/02 §2. 无需 Bearer."""
import time
from fastapi import APIRouter
from terminal_north.config import config
from terminal_north.envelope import ok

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
```
（test_auth_bearer 依赖 report/basic 路由，本 Task 仅验 health/version + 401；report 路由在 Task 12，故 test_auth_bearer 暂以任意受 Bearer 保护端点验证——若此刻无该路由则 404，调整为对 health 之外、Task 1 已可加的占位受保护端点。为避免悬挂引用，本 Task 在 main.py 注册一个最小受保护探针：）

`terminal_north/routers/health.py` 追加:
```python
from fastapi import Depends
from terminal_north.auth import require_north_token

@router.post("/_authping")
async def auth_ping(_tok: str = Depends(require_north_token)):
    return ok({})
```
并把 `test_auth_bearer.py` 的目标路径改为 `/v1/_authping`。

- [ ] **Step 4: 跑测试确认通过**

Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_health.py terminal_north/tests/test_auth_bearer.py -v`
Expected: PASS（4 passed）

- [ ] **Step 5: Commit**
```bash
git add terminal_north/routers/__init__.py terminal_north/routers/health.py \
        terminal_north/tests/test_health.py terminal_north/tests/test_auth_bearer.py
git commit -m "feat(terminal-north): S6.1 health/version + Bearer 鉴权探针"
```

---

## Task 3: 容器化 + compose(dev/prod) + Makefile + smoke

**Files:**
- Create: `terminal_north/Dockerfile`
- Modify: `docker-compose.bundle.yml`, `docker-compose.dev.yml`, `Makefile`

- [ ] **Step 1: Dockerfile**

`terminal_north/Dockerfile`:
```dockerfile
FROM python:3.11-slim
WORKDIR /svc
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . /svc/terminal_north
ENV PYTHONPATH=/svc
EXPOSE 18080
CMD ["uvicorn", "terminal_north.main:app", "--host", "0.0.0.0", "--port", "18080"]
```
> 注: build context = `terminal_north/`，故 COPY 把包放到 `/svc/terminal_north`，`PYTHONPATH=/svc` 让 `import terminal_north.*` 生效。

- [ ] **Step 2: prod compose 服务**

`docker-compose.bundle.yml` 追加服务（与 `app`/`db` 同一 `services:` 下；端口 18080，依赖 app）:
```yaml
  terminal-north:
    build:
      context: ./terminal_north
    container_name: netflex-terminal-north
    restart: unless-stopped
    ports:
      - "18080:18080"
    environment:
      NETFLEX_NORTH_TOKEN: ${NETFLEX_NORTH_TOKEN:-gw_v1_changeme}
      INTERNAL_API_URL: http://app:5001
      INTERNAL_API_TOKEN: ${INTERNAL_API_TOKEN:-internal_changeme}
    depends_on:
      - app
```

- [ ] **Step 3: dev override（热挂 + reload）**

`docker-compose.dev.yml` 追加:
```yaml
  terminal-north:
    volumes:
      - ./terminal_north:/svc/terminal_north
    command: ["uvicorn", "terminal_north.main:app", "--host", "0.0.0.0", "--port", "18080", "--reload"]
```

- [ ] **Step 4: Makefile 目标**

`Makefile` 追加:
```makefile
terminal-north-build:
	$(COMPOSE) build terminal-north

terminal-north-up:
	$(COMPOSE_DEV) up -d terminal-north

terminal-north-logs:
	docker logs -f netflex-terminal-north
```
并在 `smoke:` 末尾追加一行探活:
```makefile
	@printf "  terminal-north:    "; curl -fsS -o /dev/null -w 'HTTP %{http_code}\n' http://localhost:18080/v1/health || echo 'FAIL'
```

- [ ] **Step 5: 起服务验证（dev）**

Run:
```bash
cd /root/Netflex_claude/Netflex && make terminal-north-build && make terminal-north-up && sleep 4 && \
curl -fsS http://localhost:18080/v1/health
```
Expected: `{"code":0,"message":"ok","data":{"status":"healthy",...}}`

- [ ] **Step 6: Commit**
```bash
git add terminal_north/Dockerfile docker-compose.bundle.yml docker-compose.dev.yml Makefile
git commit -m "feat(terminal-north): S6.1 容器化 + compose(dev/prod) + Makefile + smoke"
```

---

# Sprint S6.2 — 身份与会话（terminal_sessions + 归属解析器 + 登录链）

## Task 4: netflex-app TerminalSession 模型 + 建表迁移

**Files:**
- Create: `app/models/terminal_session.py`
- Modify: `app/models/__init__.py`, `app/__init__.py`（_auto_migrate）
- Test: `tests/test_terminal_session_model.py`（若无 tests 框架则用一次性脚本，见 Step 2）

- [ ] **Step 1: 模型**

`app/models/terminal_session.py`:
```python
"""PNR2100 终端登录会话 — 登录驱动的 person↔SN设备 活动绑定 (Spec B §5).
归属优先级: 活动 terminal_session > device_bindings 预设."""
from datetime import datetime
from app.extensions import db


class TerminalSession(db.Model):
    __tablename__ = 'terminal_sessions'

    id = db.Column(db.Integer, primary_key=True)
    sn = db.Column(db.String(64), nullable=False, index=True)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id'), nullable=False, index=True)
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id'), nullable=True)
    token = db.Column(db.String(128))
    login_at = db.Column(db.DateTime, default=datetime.utcnow)
    logout_at = db.Column(db.DateTime, nullable=True)      # NULL = 活动会话
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(16), default='active')    # active/closed/superseded

    def to_dict(self):
        return {
            'id': self.id, 'sn': self.sn, 'device_id': self.device_id,
            'personnel_id': self.personnel_id, 'status': self.status,
            'login_at': self.login_at.isoformat() + 'Z' if self.login_at else None,
            'logout_at': self.logout_at.isoformat() + 'Z' if self.logout_at else None,
        }
```

- [ ] **Step 2: 注册到 models 包**

`app/models/__init__.py` 加入 `from app.models.terminal_session import TerminalSession`（并加入 `__all__` 若有）。

- [ ] **Step 3: _auto_migrate 建表（幂等，排在种子之前——见 memory `migration-ordering-trap`）**

`app/__init__.py` 的 `_auto_migrate()` 内，找到 positioning 的 LOC-A 块区域，追加一块（`db.session.execute(text(...))`，含部分唯一索引保证"每设备至多 1 个活动会话"）:
```python
    # LOC-B (Spec B): terminal_sessions — PNR2100 登录会话归属
    db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS terminal_sessions (
            id SERIAL PRIMARY KEY,
            sn VARCHAR(64) NOT NULL,
            device_id INTEGER NOT NULL REFERENCES devices(id),
            personnel_id INTEGER REFERENCES personnel(id),
            token VARCHAR(128),
            login_at TIMESTAMP DEFAULT now(),
            logout_at TIMESTAMP,
            last_seen_at TIMESTAMP DEFAULT now(),
            status VARCHAR(16) DEFAULT 'active'
        )"""))
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_terminal_sessions_sn ON terminal_sessions(sn)"))
    db.session.execute(text(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_terminal_sessions_active_device "
        "ON terminal_sessions(device_id) WHERE logout_at IS NULL"))
    db.session.commit()
```

- [ ] **Step 4: 验证建表 + 模型可查**

Run:
```bash
cd /root/Netflex_claude/Netflex && docker exec netflex-app python -c \
"from app import create_app; from app.models import TerminalSession; \
a=create_app(); \
import app.extensions as e; \
print('table ok' if True else '')" 2>&1 | tail -2
docker exec netflex-db psql -U netflex -d netflex -c "\d terminal_sessions" | head
```
Expected: 表存在、含 `uq_terminal_sessions_active_device` 部分唯一索引。

- [ ] **Step 5: Commit**
```bash
git add app/models/terminal_session.py app/models/__init__.py app/__init__.py
git commit -m "feat(positioning): S6.2 terminal_sessions 模型 + 建表迁移(部分唯一索引)"
```

---

## Task 5: terminal_identity 服务（登录会话 + 归属解析器）

**Files:**
- Create: `app/services/terminal_identity.py`
- Test: `tests/test_terminal_identity.py`（无框架则一次性脚本）

- [ ] **Step 1: 写失败测试（脚本）**

`tests/test_terminal_identity.py`:
```python
def test_resolve_prefers_active_session(app_ctx, make_device, make_person, make_binding):
    # device 有预设 binding=人A; 但有活动 terminal_session=人B → 解析到 B
    from app.services import terminal_identity as ti
    dev = make_device(sn="SNX1")
    a = make_person(); b = make_person()
    make_binding(dev.id, a.id)                       # 预设绑定 A
    ti.open_session(sn="SNX1", device_id=dev.id, personnel_id=b.id, token="tk")
    assert ti.resolve_personnel_for_device(dev.id) == b.id

def test_resolve_falls_back_to_binding(app_ctx, make_device, make_person, make_binding):
    from app.services import terminal_identity as ti
    dev = make_device(sn="SNX2")
    a = make_person()
    make_binding(dev.id, a.id)
    assert ti.resolve_personnel_for_device(dev.id) == a.id   # 无活动 session → 预设

def test_close_session_reverts(app_ctx, make_device, make_person, make_binding):
    from app.services import terminal_identity as ti
    dev = make_device(sn="SNX3"); a = make_person(); b = make_person()
    make_binding(dev.id, a.id)
    ti.open_session(sn="SNX3", device_id=dev.id, personnel_id=b.id, token="tk")
    ti.close_session(sn="SNX3")
    assert ti.resolve_personnel_for_device(dev.id) == a.id
```
> 注: `app_ctx`/`make_*` fixtures — 平台现有测试若无，则在 `tests/conftest.py` 提供（push app context + 建临时 Device/Personnel/DeviceBinding，事务回滚）。若平台无 pytest 基建，本 Task 改为可运行的 `docker exec netflex-app python /tmp/t.py` 脚本，断言用 assert + print。

- [ ] **Step 2: 跑测试确认失败**

Run: `docker exec netflex-app python -m pytest tests/test_terminal_identity.py -v`
Expected: FAIL（module 不存在）

- [ ] **Step 3: 实现服务**

`app/services/terminal_identity.py`:
```python
"""PNR2100 终端身份/会话 — 登录驱动绑定 + 归属解析 (Spec B §5)."""
from datetime import datetime
from typing import Optional

from app.extensions import db
from app.models import Device, DeviceBinding
from app.models.terminal_session import TerminalSession


def device_id_by_sn(sn: str) -> Optional[int]:
    if not sn:
        return None
    d = Device.query.filter_by(sn=sn).filter(Device.deleted_at.is_(None)).first()
    return d.id if d else None


def open_session(sn: str, device_id: int, personnel_id: Optional[int], token: str) -> TerminalSession:
    """建/刷新活动会话: 先关该设备其它活动会话(部分唯一索引保证至多 1), 再开新会话."""
    _close_active(device_id, reason='superseded')
    s = TerminalSession(sn=sn, device_id=device_id, personnel_id=personnel_id,
                        token=token, login_at=datetime.utcnow(),
                        last_seen_at=datetime.utcnow(), status='active')
    db.session.add(s)
    db.session.commit()
    return s


def close_session(sn: str = None, device_id: int = None, reason: str = 'closed') -> int:
    q = TerminalSession.query.filter(TerminalSession.logout_at.is_(None))
    if device_id is not None:
        q = q.filter(TerminalSession.device_id == device_id)
    if sn is not None:
        q = q.filter(TerminalSession.sn == sn)
    n = 0
    for s in q.all():
        s.logout_at = datetime.utcnow()
        s.status = reason
        n += 1
    db.session.commit()
    return n


def _close_active(device_id: int, reason: str) -> None:
    for s in TerminalSession.query.filter(
            TerminalSession.device_id == device_id,
            TerminalSession.logout_at.is_(None)).all():
        s.logout_at = datetime.utcnow()
        s.status = reason


def touch(sn: str) -> None:
    s = TerminalSession.query.filter_by(sn=sn).filter(
        TerminalSession.logout_at.is_(None)).first()
    if s:
        s.last_seen_at = datetime.utcnow()
        db.session.commit()


def resolve_personnel_for_device(device_id: int) -> Optional[int]:
    """归属解析: 活动 terminal_session 优先, 否则回退 device_bindings 预设."""
    s = TerminalSession.query.filter_by(device_id=device_id).filter(
        TerminalSession.logout_at.is_(None)).first()
    if s and s.personnel_id is not None:
        return s.personnel_id
    b = DeviceBinding.query.filter_by(device_id=device_id, unbound_at=None).first()
    return b.personnel_id if b else None
```

- [ ] **Step 4: 跑测试确认通过**

Run: `docker exec netflex-app python -m pytest tests/test_terminal_identity.py -v`
Expected: PASS（3 passed）

- [ ] **Step 5: Commit**
```bash
git add app/services/terminal_identity.py tests/test_terminal_identity.py tests/conftest.py
git commit -m "feat(positioning): S6.2 terminal_identity 登录会话 + 归属解析器"
```

---

## Task 6: 内部 API 蓝图（login/logout/session/user-info）

**Files:**
- Create: `app/routes/internal_terminal.py`
- Modify: `app/routes/__init__.py`（注册）
- Test: `tests/test_internal_terminal.py`

- [ ] **Step 1: 写失败测试**

`tests/test_internal_terminal.py`:
```python
INT = {"X-Internal-Token": "internal_test"}

def test_login_requires_internal_token(client_flask):
    r = client_flask.post("/internal/terminal/login", json={"sn": "S", "username": "u", "password": "p"})
    assert r.status_code == 401

def test_login_unknown_sn_404(client_flask):
    r = client_flask.post("/internal/terminal/login", headers=INT,
                          json={"sn": "NOPE", "username": "u", "password": "p"})
    assert r.status_code == 404
    assert r.get_json()["message"] == "device_not_registered"

def test_login_creates_session_and_returns_token(client_flask, make_device, make_user_person):
    make_device(sn="SNLOGIN")
    person, creds = make_user_person(username="guard1", password="pw")  # 关联可登录用户
    r = client_flask.post("/internal/terminal/login", headers=INT,
                          json={"sn": "SNLOGIN", "username": "guard1", "password": "pw"})
    assert r.status_code == 200
    d = r.get_json()["data"]
    assert d["token"]
    assert d["user_info"]["real_name"]
```

- [ ] **Step 2: 跑测试确认失败**

Run: `docker exec netflex-app python -m pytest tests/test_internal_terminal.py -v`
Expected: FAIL（路由不存在）

- [ ] **Step 3: 实现蓝图**

`app/routes/internal_terminal.py`:
```python
"""terminal-north 专用内部 API (Spec B §7). X-Internal-Token 保护, 仅 terminal-north 调用."""
import os
import secrets
from datetime import datetime, timezone
from functools import wraps

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models import Device, Personnel, User
from app.services import terminal_identity as ti

bp = Blueprint('internal_terminal', __name__)

_INTERNAL_TOKEN = os.environ.get('INTERNAL_API_TOKEN', 'internal_test')


def _internal_only(fn):
    @wraps(fn)
    def w(*a, **k):
        if request.headers.get('X-Internal-Token') != _INTERNAL_TOKEN:
            return jsonify({'code': 401, 'message': 'internal_unauthorized', 'data': None}), 401
        return fn(*a, **k)
    return w


def _user_info_for_person(p: Personnel) -> dict:
    return {
        'user_id': p.id, 'real_name': p.name, 'job_number': getattr(p, 'employee_id', '') or '',
        'role': getattr(p, 'role', None),
        'project': {'id': p.project_id}, 'department': {'id': p.department_id},
    }


@bp.route('/internal/terminal/login', methods=['POST'])
@_internal_only
def terminal_login():
    data = request.get_json(silent=True) or {}
    sn = data.get('sn')
    device_id = ti.device_id_by_sn(sn)
    if device_id is None:
        return jsonify({'code': 404, 'message': 'device_not_registered', 'data': None}), 404
    # 鉴权: 校验登录用户(密码) → 对应 Personnel. 复用平台 User/Personnel.
    person = _authenticate(data)
    if person is None:
        return jsonify({'code': 401, 'message': 'invalid_credentials', 'data': None}), 401
    token = 'tk-' + secrets.token_urlsafe(18)
    ti.open_session(sn=sn, device_id=device_id, personnel_id=person.id, token=token)
    return jsonify({'code': 0, 'message': 'ok',
                    'data': {'token': token, 'user_info': _user_info_for_person(person)}})


@bp.route('/internal/terminal/logout', methods=['POST'])
@_internal_only
def terminal_logout():
    data = request.get_json(silent=True) or {}
    ti.close_session(sn=data.get('sn'), reason='closed')
    return jsonify({'code': 0, 'message': 'ok', 'data': {}})


@bp.route('/internal/terminal/session', methods=['POST'])
@_internal_only
def terminal_session():
    data = request.get_json(silent=True) or {}
    sn = data.get('sn'); kind = data.get('kind')
    device_id = ti.device_id_by_sn(sn)
    if device_id is not None:
        dev = Device.query.get(device_id)
        if dev is not None:
            dev.status = 'online' if kind == 'online' else 'offline'
        if kind in ('offline', 'superseded'):
            ti.close_session(sn=sn, reason=kind)
        elif kind == 'online':
            ti.touch(sn)
        db.session.commit()
    return jsonify({'code': 0, 'message': 'ok', 'data': {}})


@bp.route('/internal/terminal/user-info', methods=['GET'])
@_internal_only
def terminal_user_info():
    sn = request.args.get('sn')
    device_id = ti.device_id_by_sn(sn)
    pid = ti.resolve_personnel_for_device(device_id) if device_id else None
    p = Personnel.query.get(pid) if pid else None
    if p is None:
        return jsonify({'code': 404, 'message': 'no_user', 'data': None}), 404
    return jsonify({'code': 0, 'message': 'ok', 'data': _user_info_for_person(p)})


def _authenticate(data: dict):
    """密码登录 → Personnel. 复用平台 User 表(若终端用户=平台用户), 映射到其 Personnel.
    最小实现: 按 username 查 User, 校验密码, 取其关联 personnel. 找不到 → None.
    后续 sprint 接二维码/工号登录."""
    username = data.get('username'); password = data.get('password')
    if not username:
        return None
    u = User.query.filter_by(username=username).first()
    if u is None or not u.check_password(password):
        return None
    # User → Personnel: 约定 username/employee_id 对应; 取同项目同工号 Personnel
    return Personnel.query.filter_by(employee_id=getattr(u, 'username', None)).first()
```
> **集成核实点（执行时务必 grep 确认，见 memory `feedback-plan-field-name-trust`）**: `User` 模型是否有 `check_password`、`username`；`Personnel` 是否有 `employee_id`/`role`/`name`/`project_id`/`department_id`。字段名以实际为准，`_authenticate`/`_user_info_for_person` 按实际调整。User↔Personnel 映射规则若平台已有(如 `personnel.user_id`)优先用之。

- [ ] **Step 4: 注册蓝图**

`app/routes/__init__.py`：在 `register_blueprints` 内 import + `app.register_blueprint(internal_terminal_bp)`:
```python
    from app.routes.internal_terminal import bp as internal_terminal_bp
    ...
    app.register_blueprint(internal_terminal_bp)
```

- [ ] **Step 5: 跑测试确认通过**

Run: `docker exec netflex-app python -m pytest tests/test_internal_terminal.py -v`
Expected: PASS

- [ ] **Step 6: Commit**
```bash
git add app/routes/internal_terminal.py app/routes/__init__.py tests/test_internal_terminal.py
git commit -m "feat(positioning): S6.2 内部 API login/logout/session/user-info"
```

---

## Task 7: terminal_north 内部客户端 + 会话注册表 + 登录链路由

**Files:**
- Create: `terminal_north/internal_client.py`, `terminal_north/session_registry.py`, `terminal_north/routers/terminal_auth.py`
- Modify: `terminal_north/main.py`（注册 router）
- Test: `terminal_north/tests/test_auth_flow.py`

- [ ] **Step 1: 写失败测试（mock 内部 API）**

`terminal_north/tests/test_auth_flow.py`:
```python
import respx, httpx

@respx.mock
def test_login_proxies_to_internal(client, auth_headers):
    respx.post("http://app:5001/internal/terminal/login").mock(
        return_value=httpx.Response(200, json={"code": 0, "message": "ok",
            "data": {"token": "tk-x", "user_info": {"real_name": "张三"}}}))
    r = client.post("/v1/terminal/login", headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"username": "u", "password": "p", "sn": "SN1"}})
    assert r.status_code == 200
    assert r.json()["data"]["token"] == "tk-x"
```
（`respx` 加入 requirements 测试依赖。）

- [ ] **Step 2: 跑测试确认失败**

Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_auth_flow.py -v`
Expected: FAIL

- [ ] **Step 3: internal_client.py**

`terminal_north/internal_client.py`:
```python
"""terminal-north → netflex-app 内部 API 客户端 (httpx)."""
import httpx
from terminal_north.config import config


class InternalClient:
    def __init__(self):
        self._c = httpx.AsyncClient(
            base_url=config.INTERNAL_API_URL, timeout=10.0,
            headers={"X-Internal-Token": config.INTERNAL_API_TOKEN})

    async def post(self, path: str, json: dict) -> httpx.Response:
        return await self._c.post(path, json=json)

    async def get(self, path: str, params: dict) -> httpx.Response:
        return await self._c.get(path, params=params)

    async def aclose(self):
        await self._c.aclose()


_client: InternalClient | None = None

def get_internal_client() -> InternalClient:
    global _client
    if _client is None:
        _client = InternalClient()
    return _client
```

- [ ] **Step 4: session_registry.py**

`terminal_north/session_registry.py`:
```python
"""内存会话注册表 — SN→{token,device_id,personnel_id} + ack 幂等去重 (单实例)."""
import threading


class SessionRegistry:
    def __init__(self):
        self._sessions: dict[str, dict] = {}
        self._seen_ids: set[str] = set()      # ack 幂等 (event_id/set_id/action_id)
        self._lock = threading.Lock()

    def set(self, sn: str, **fields):
        with self._lock:
            self._sessions.setdefault(sn, {}).update(fields)

    def get(self, sn: str) -> dict:
        with self._lock:
            return dict(self._sessions.get(sn, {}))

    def drop(self, sn: str):
        with self._lock:
            self._sessions.pop(sn, None)

    def seen(self, dedup_id: str) -> bool:
        """True=已处理过(应忽略); False=首次(记录)."""
        with self._lock:
            if dedup_id in self._seen_ids:
                return True
            self._seen_ids.add(dedup_id)
            return False


registry = SessionRegistry()
```

- [ ] **Step 5: terminal_auth 路由**

`terminal_north/routers/terminal_auth.py`:
```python
"""登录链 — north_api/02 §3/§4. init/login/qrcode/qr_poll/logout/user.info."""
from fastapi import APIRouter, Depends, Header, HTTPException
from terminal_north.auth import require_north_token
from terminal_north.envelope import NorthRequest, ok, biz_err
from terminal_north.internal_client import get_internal_client
from terminal_north.session_registry import registry

router = APIRouter(prefix="/v1/terminal", tags=["terminal-auth"])


@router.post("/init")
async def terminal_init(req: NorthRequest, _t: str = Depends(require_north_token),
                        x_terminal_sn: str | None = Header(default=None)):
    # capability 校准: 让定位设备启用 gps/bluetooth 上报 (其余按需)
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
    # 最小实现: 返回占位二维码内容; 完整扫码绑定后续 sprint
    return ok({"qr_content": "https://example.invalid/bind?sn=" + (x_terminal_sn or ""),
               "qrid": "qr-0", "expires_in": 300})


@router.post("/login/qr_poll")
async def login_qr_poll(req: NorthRequest, _t: str = Depends(require_north_token)):
    return ok({"status": 0})   # 0=pending (最小实现)
```

- [ ] **Step 6: 注册 router**

`terminal_north/main.py` 的 `create_app` 内加 `from terminal_north.routers import terminal_auth` + `app.include_router(terminal_auth.router)`；lifespan 关闭时 `await get_internal_client().aclose()`。

- [ ] **Step 7: 跑测试确认通过**

Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_auth_flow.py -v`
Expected: PASS（`respx`、`pytest-asyncio` 若需则加入 requirements）

- [ ] **Step 8: Commit**
```bash
git add terminal_north/internal_client.py terminal_north/session_registry.py \
        terminal_north/routers/terminal_auth.py terminal_north/main.py \
        terminal_north/tests/test_auth_flow.py terminal_north/requirements.txt
git commit -m "feat(terminal-north): S6.2 内部客户端 + 会话注册表 + 登录链路由"
```

---

## Task 8: 归属解析器接入 presence + live_pos

**Files:**
- Modify: `app/services/presence_calculator.py`, `app/routes/personnel.py`（`_attach_live_pos`）
- Test: `tests/test_attribution_resolver.py`

- [ ] **Step 1: 写失败测试**

`tests/test_attribution_resolver.py`:
```python
def test_live_pos_follows_terminal_session(app_ctx, make_device, make_person, make_binding, set_position):
    """device 预设绑定 A; 登录会话=B; 实时位置应归到 B 的 live_pos."""
    from app.services import terminal_identity as ti
    from app.routes.personnel import _attach_live_pos
    dev = make_device(sn="SNP"); a = make_person(); b = make_person()
    make_binding(dev.id, a.id)
    set_position(dev.id, floor_id=18, x=1.0, y=2.0)
    ti.open_session(sn="SNP", device_id=dev.id, personnel_id=b.id, token="tk")
    rows = [{"id": a.id}, {"id": b.id}]
    _attach_live_pos(rows)
    a_row = next(r for r in rows if r["id"] == a.id)
    b_row = next(r for r in rows if r["id"] == b.id)
    assert b_row.get("live_pos") and b_row["live_pos"]["floor_id"] == 18
    assert not a_row.get("live_pos")     # A 不再获得该设备位置(被登录会话夺走)
```

- [ ] **Step 2: 跑测试确认失败**

Run: `docker exec netflex-app python -m pytest tests/test_attribution_resolver.py -v`
Expected: FAIL（当前 `_attach_live_pos` 走 device_bindings → A 拿到位置）

- [ ] **Step 3: 改 `_attach_live_pos`（personnel.py）**

把 `_attach_live_pos` 里"按 device_bindings 把 device 位置挂到人"的反查改为：对每个 device，用 `terminal_identity.resolve_personnel_for_device(device_id)` 决定归属人（登录会话优先）。即：构造 `device_id → personnel_id` 映射时，对出现在 `device_position_current` 的设备，优先用 resolver 的结果覆盖预设 binding 的归属。
```python
    from app.services.terminal_identity import resolve_personnel_for_device
    # ... 取到 dev_ids 与 DevicePositionCurrent 行后, 归属用 resolver:
    owner_of = {}
    for did in dev_ids:
        pid = resolve_personnel_for_device(did)
        if pid is not None:
            owner_of[did] = pid
    # 然后按 owner_of[device_id] 把该设备的 live_pos 挂到对应 personnel row
```
> 执行时读现有 `_attach_live_pos` 全文，最小改动替换归属来源；保持批量查询不退化为 N+1（resolver 内部已是按 device_id 单查，dev_ids 量小可接受；量大可加批量版）。

- [ ] **Step 4: 改 presence_calculator（归属一致）**

`app/services/presence_calculator.py` 的 `assign_personnel_area` / `_primary_device_id`：人员的"主设备"选取在有登录会话时应反映当前会话设备。最小改动：`compute_area_online_counts` 里对每个在线人员，区域归属仍按其主设备位置；但"在线"判定与归属保持与 resolver 一致——即把 `_positionable_personnel` 之外，新增"有活动 terminal_session 的人也算可定位人员"。
```python
    # _positionable_personnel: 并入有活动 terminal_session 的 personnel_id
    from app.models.terminal_session import TerminalSession
    session_pids = {s.personnel_id for s in TerminalSession.query.filter(
        TerminalSession.logout_at.is_(None), TerminalSession.personnel_id.isnot(None)).all()}
    # 合并进返回集合(去重)
```
> 目标：登录了 PNR2100 的人即使没有 device_bindings 预设绑定，也计入 presence 在线/区域统计。执行时读 `_positionable_personnel` 全文做并集。

- [ ] **Step 5: 跑测试确认通过**

Run: `docker exec netflex-app python -m pytest tests/test_attribution_resolver.py -v`
Expected: PASS

- [ ] **Step 6: Commit**
```bash
git add app/routes/personnel.py app/services/presence_calculator.py tests/test_attribution_resolver.py
git commit -m "feat(positioning): S6.2 归属解析器接入 live_pos + presence(登录会话优先)"
```

---

# Sprint S6.3 — 定位入链（observation 扩展 + P2 adapter + observe 内部端点 + report 路由）

## Task 9: BeaconObservation 加 major/minor + NearestBeaconV1 取最强 RSSI + (major,minor) 解析

**Files:**
- Modify: `app/positioning/engine/observation.py`, `app/positioning/engine/strategies/nearest_beacon_v1.py`
- Test: `tests/test_nearest_beacon_major_minor.py`

- [ ] **Step 1: 写失败测试**

`tests/test_nearest_beacon_major_minor.py`:
```python
def test_strongest_rssi_by_major_minor(app_ctx, make_beacon_device):
    """多信标: 取 RSSI 最强的; 按 (major,minor) 解析到信标 Device 的室内坐标."""
    from app.positioning.engine.observation import PositionObservation, BeaconObservation, GpsObservation
    from app.positioning.engine.strategies.nearest_beacon_v1 import NearestBeaconV1
    from datetime import datetime, timezone
    # 强信标 major=0x2A31 minor=0x028D 在 floor 18 (1,2)m
    strong = make_beacon_device(major=0x2A31, minor=0x028D, floor_id=18, area_id=8, x=1.0, y=2.0)
    weak = make_beacon_device(major=0x2A31, minor=0x028E, floor_id=18, area_id=8, x=9.0, y=9.0)
    obs = PositionObservation(
        device_id=999, device_code="T", ts=datetime.now(timezone.utc),
        beacons=[BeaconObservation(beacon_code=None, major=0x2A31, minor=0x028E, rssi=-85),
                 BeaconObservation(beacon_code=None, major=0x2A31, minor=0x028D, rssi=-60)])
    pos = NearestBeaconV1().locate(obs)
    assert pos.mode == "indoor"
    assert pos.indoor.nearest_beacon_id == strong.id   # 取了 -60 的那个
    assert (pos.indoor.x, pos.indoor.y) == (1.0, 2.0)
```

- [ ] **Step 2: 跑测试确认失败**

Run: `docker exec netflex-app python -m pytest tests/test_nearest_beacon_major_minor.py -v`
Expected: FAIL（BeaconObservation 无 major/minor；strategy 不按 major/minor 解析、不取最强）

- [ ] **Step 3: 扩展 BeaconObservation**

`app/positioning/engine/observation.py` 的 `BeaconObservation`:
```python
@dataclass
class BeaconObservation:
    beacon_code: str | None = None
    rssi: Optional[int] = None              # dBm, None=单点信标不知强度
    major: Optional[int] = None             # iBeacon major (PNR2100 多信标)
    minor: Optional[int] = None             # iBeacon minor
```
> 注: `beacon_code` 改为可选(默认 None) 以兼容 P2。P1(talkie_p1) 仍传 beacon_code，行为不变。

- [ ] **Step 4: NearestBeaconV1 取最强 + major/minor 解析**

`app/positioning/engine/strategies/nearest_beacon_v1.py` 的 `locate` 头部改为先选最强、再按 code 或 (major,minor) 解析 beacon Device：
```python
    def locate(self, obs: PositionObservation) -> DevicePosition:
        # 取 RSSI 最强信标(无 rssi 视为最弱); 全无 rssi 时退化为第一个
        b = max(obs.beacons, key=lambda x: (x.rssi if x.rssi is not None else -9999))
        beacon = None
        if b.beacon_code:
            beacon = Device.query.filter(
                or_(Device.device_code == b.beacon_code, Device.ble_uuid == b.beacon_code)
            ).filter(Device.deleted_at.is_(None)).first()
        elif b.major is not None and b.minor is not None:
            beacon = Device.query.filter_by(major=b.major, minor=b.minor).filter(
                Device.deleted_at.is_(None)).first()
        if beacon is None:
            ref = b.beacon_code or f"{b.major}:{b.minor}"
            logger.warning('NearestBeaconV1: beacon %s not found', ref)
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='unknown', source=self.SOURCE,
                is_stale=False, algo_metadata={'reason': 'beacon_not_found', 'beacon_ref': ref})
        # ... 下方 has_indoor / has_outdoor 逻辑不变, algo_metadata 的 beacon_code 换成 ref
```
保留其余 has_indoor/has_outdoor 分支不变（把 `algo_metadata={'beacon_code': beacon_code}` 改为 `{'beacon_ref': b.beacon_code or f"{b.major}:{b.minor}", 'beacon_id': beacon.id}`）。

- [ ] **Step 5: 跑测试确认通过 + P1 回归**

Run: `docker exec netflex-app python -m pytest tests/test_nearest_beacon_major_minor.py -v`
Expected: PASS
（若有 P1 既有测试，一并跑确认不回归。）

- [ ] **Step 6: Commit**
```bash
git add app/positioning/engine/observation.py \
        app/positioning/engine/strategies/nearest_beacon_v1.py \
        tests/test_nearest_beacon_major_minor.py
git commit -m "feat(positioning): S6.3 BeaconObservation major/minor + 最强RSSI解析"
```

---

## Task 10: P2 adapter（pnr2100）

**Files:**
- Create: `app/positioning/adapters/pnr2100.py`
- Test: `tests/test_pnr2100_adapter.py`

- [ ] **Step 1: 写失败测试**

`tests/test_pnr2100_adapter.py`:
```python
def test_adapter_bluetooth(app_ctx, make_device):
    from app.positioning.adapters.pnr2100 import PNR2100Adapter
    dev = make_device(sn="SNAD")
    obs = PNR2100Adapter().to_observation({
        "sn": "SNAD", "kind": "bluetooth",
        "beacons": [{"major": 10801, "minor": 631, "rssi": -60},
                    {"major": 10801, "minor": 632, "rssi": -75}]})
    assert obs is not None
    assert obs.device_id == dev.id
    assert len(obs.beacons) == 2 and obs.beacons[0].major == 10801

def test_adapter_gps(app_ctx, make_device):
    from app.positioning.adapters.pnr2100 import PNR2100Adapter
    dev = make_device(sn="SNGP")
    obs = PNR2100Adapter().to_observation({
        "sn": "SNGP", "kind": "gps",
        "points": [{"lng": 114.49, "lat": 38.04, "valid": True, "captured_at": 1768462295019}]})
    assert obs.gps is not None and abs(obs.gps.lng - 114.49) < 1e-6

def test_adapter_unknown_sn(app_ctx):
    from app.positioning.adapters.pnr2100 import PNR2100Adapter
    assert PNR2100Adapter().to_observation({"sn": "NOPE", "kind": "gps", "points": []}) is None
```

- [ ] **Step 2: 跑测试确认失败**

Run: `docker exec netflex-app python -m pytest tests/test_pnr2100_adapter.py -v`
Expected: FAIL

- [ ] **Step 3: 实现 adapter**

`app/positioning/adapters/pnr2100.py`:
```python
"""PNR2100 (P2) Adapter — 内部 observe payload → PositionObservation.
北向已归一类型(major/minor/rssi int, captured_at ms, valid bool)."""
import uuid
from datetime import datetime, timezone

from app.models.device import Device
from app.positioning.engine.observation import (
    PositionObservation, BeaconObservation, GpsObservation, ObservationMeta)
from app.positioning.adapters.base import BaseAdapter


def _ms_to_dt(ms):
    if not ms:
        return datetime.now(timezone.utc)
    return datetime.fromtimestamp(float(ms) / 1000.0, tz=timezone.utc)


class PNR2100Adapter(BaseAdapter):
    SOURCE_ADAPTER = 'terminal_p2'
    SOURCE_ENDPOINT = '/internal/positioning/observe'

    def to_observation(self, payload: dict) -> 'PositionObservation | None':
        sn = payload.get('sn')
        device = Device.query.filter_by(sn=sn).filter(Device.deleted_at.is_(None)).first() if sn else None
        if device is None:
            return None

        kind = payload.get('kind')
        beacons, gps = [], None

        if kind == 'bluetooth':
            for b in (payload.get('beacons') or []):
                beacons.append(BeaconObservation(
                    beacon_code=None, major=b.get('major'), minor=b.get('minor'), rssi=b.get('rssi')))
            ts = datetime.now(timezone.utc)
        elif kind == 'gps':
            pts = payload.get('points') or []
            # 取最后一个 valid 点(或最后一个)
            valid = [p for p in pts if p.get('valid')]
            p = (valid or pts or [None])[-1]
            if p:
                gps = GpsObservation(lng=p.get('lng'), lat=p.get('lat'), accuracy_m=p.get('accuracy'))
            ts = _ms_to_dt((p or {}).get('captured_at'))
        else:
            ts = datetime.now(timezone.utc)

        return PositionObservation(
            device_id=device.id, device_code=device.device_code or sn, ts=ts,
            beacons=beacons, gps=gps, battery=None,
            meta=ObservationMeta(
                source_adapter=self.SOURCE_ADAPTER, source_endpoint=self.SOURCE_ENDPOINT,
                source_message_id=str(uuid.uuid4()), received_at=datetime.now(timezone.utc)),
            raw=payload)
```

- [ ] **Step 4: 跑测试确认通过**

Run: `docker exec netflex-app python -m pytest tests/test_pnr2100_adapter.py -v`
Expected: PASS（3 passed）

- [ ] **Step 5: Commit**
```bash
git add app/positioning/adapters/pnr2100.py tests/test_pnr2100_adapter.py
git commit -m "feat(positioning): S6.3 PNR2100 P2 adapter"
```

---

## Task 11: 内部 observe 端点（adapter → pipeline.process）

**Files:**
- Modify: `app/routes/internal_terminal.py`
- Test: `tests/test_internal_observe.py`

- [ ] **Step 1: 写失败测试**

`tests/test_internal_observe.py`:
```python
INT = {"X-Internal-Token": "internal_test"}

def test_observe_bluetooth_writes_position(client_flask, make_device, make_beacon_device):
    dev = make_device(sn="SNOB")
    make_beacon_device(major=10801, minor=631, floor_id=18, area_id=8, x=3.0, y=4.0)
    r = client_flask.post("/internal/positioning/observe", headers=INT, json={
        "sn": "SNOB", "kind": "bluetooth",
        "beacons": [{"major": 10801, "minor": 631, "rssi": -55}]})
    assert r.status_code == 200
    from app.models.position import DevicePositionCurrent
    cur = DevicePositionCurrent.query.filter_by(device_id=dev.id).first()
    assert cur is not None and cur.mode == "indoor" and cur.floor_id == 18
```

- [ ] **Step 2: 跑测试确认失败**

Run: `docker exec netflex-app python -m pytest tests/test_internal_observe.py -v`
Expected: FAIL

- [ ] **Step 3: 加 observe 端点**

`app/routes/internal_terminal.py` 追加:
```python
@bp.route('/internal/positioning/observe', methods=['POST'])
@_internal_only
def positioning_observe():
    from app.positioning import pipeline
    from app.positioning.adapters.pnr2100 import PNR2100Adapter
    payload = request.get_json(silent=True) or {}
    obs = PNR2100Adapter().to_observation(payload)
    if obs is None:
        return jsonify({'code': 404, 'message': 'device_not_registered', 'data': None}), 404
    try:
        pipeline.process(obs)
    except Exception as e:                       # 定位尽力而为, 不阻断上报确认
        import logging
        logging.getLogger(__name__).warning('observe pipeline error: %s', e)
    # next_second: 采集频率建议(本期固定; Spec C 动态调)
    return jsonify({'code': 0, 'message': 'ok', 'data': {'next_second': 10}})
```

- [ ] **Step 4: 跑测试确认通过**

Run: `docker exec netflex-app python -m pytest tests/test_internal_observe.py -v`
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add app/routes/internal_terminal.py tests/test_internal_observe.py
git commit -m "feat(positioning): S6.3 内部 observe → P2 adapter → pipeline"
```

---

## Task 12: terminal_north report 路由（gps/bluetooth/cell/basic）

**Files:**
- Create: `terminal_north/routers/terminal_report.py`
- Modify: `terminal_north/main.py`
- Test: `terminal_north/tests/test_report.py`

- [ ] **Step 1: 写失败测试**

`terminal_north/tests/test_report.py`:
```python
import respx, httpx

@respx.mock
def test_bluetooth_forwards_observe(client, auth_headers):
    route = respx.post("http://app:5001/internal/positioning/observe").mock(
        return_value=httpx.Response(200, json={"code": 0, "message": "ok", "data": {"next_second": 10}}))
    body = {"beacons": [{"major": 1, "minor": 2, "rssi": -60},
                        {"major": 1, "minor": 3, "rssi": -70},
                        {"major": 1, "minor": 4, "rssi": -80}]}
    r = client.post("/v1/terminal/report/bluetooth",
                    headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": body})
    assert r.status_code == 200
    assert r.json()["data"]["next_second"] == 10
    assert route.called

def test_bluetooth_too_few_400(client, auth_headers):
    r = client.post("/v1/terminal/report/bluetooth",
                    headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"beacons": [{"major":1,"minor":2,"rssi":-60}]}})
    assert r.status_code == 400
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_report.py -v`
Expected: FAIL

- [ ] **Step 3: report 路由**

`terminal_north/routers/terminal_report.py`:
```python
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
```

- [ ] **Step 4: 注册 router**

`terminal_north/main.py`: `from terminal_north.routers import terminal_report` + `app.include_router(terminal_report.router)`。

- [ ] **Step 5: 跑测试确认通过**

Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_report.py -v`
Expected: PASS

- [ ] **Step 6: Commit**
```bash
git add terminal_north/routers/terminal_report.py terminal_north/main.py terminal_north/tests/test_report.py
git commit -m "feat(terminal-north): S6.3 report 路由(gps/bluetooth/cell/basic)→observe"
```

---

# Sprint S6.4 — WS 下行 + feature

## Task 13: WS 管理器 + subscribe 端点（心跳/ack/离线队列/push）

**Files:**
- Create: `terminal_north/ws/__init__.py`, `terminal_north/ws/manager.py`, `terminal_north/ws/subscribe.py`
- Modify: `terminal_north/main.py`
- Test: `terminal_north/tests/test_ws.py`

- [ ] **Step 1: 写失败测试（WS 连接 + push 投递 + ack）**

`terminal_north/tests/test_ws.py`:
```python
def test_ws_subscribe_and_push(client, monkeypatch):
    # 用 TestClient websocket; 校验 Bearer + 投递 push + 收 ack
    with client.websocket_connect(
            "/v1/gateway/subscribe",
            headers={"Authorization": "Bearer gw_v1_testtoken", "X-Gateway-Id": "gw-001"}) as ws:
        from terminal_north.ws import get_ws_manager
        mgr = get_ws_manager()
        # 模拟平台侧 push (SN 在线时直接投递)
        import anyio
        # 终端在线: 先标记 SN online
        mgr.mark_online("SN1")
        # enqueue push
        anyio.from_thread.run(mgr.push, "SN1", {"type": "feature.set", "body": {"set_id": 1, "features": {"gps_report": True}}})
        evt = ws.receive_json()
        assert evt["kind"] == "event" and evt["type"] == "feature.set"
        ws.send_json({"kind": "ack", "id": evt["id"], "delivered": True})

def test_ws_rejects_bad_token(client):
    import pytest
    from starlette.websockets import WebSocketDisconnect
    with pytest.raises(Exception):
        with client.websocket_connect("/v1/gateway/subscribe",
                                      headers={"Authorization": "Bearer wrong", "X-Gateway-Id": "g"}):
            pass
```
> WS 并发/异步测试在 TestClient 下较繁琐；若 anyio 跨线程调度不稳定，本 Task 接受"连接+鉴权+单条 push 收到"的最小断言，复杂离线重放在 Task 16 e2e 对真实中间件验证。

- [ ] **Step 2: 跑测试确认失败**

Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_ws.py -v`
Expected: FAIL

- [ ] **Step 3: WSManager**

`terminal_north/ws/manager.py`:
```python
"""WS 下行管理 — north_api/03. 单 gateway 连接 + 离线队列 + ack. 单实例内存."""
import asyncio
import time
from collections import defaultdict


class WSManager:
    def __init__(self):
        self._ws = None                      # 当前 gateway WebSocket
        self._gateway_id = None
        self._online: set[str] = set()       # 在线 SN
        self._offline_q: dict[str, list] = defaultdict(list)   # SN→[event,...] 离线缓存
        self._seq = 0

    def _next_id(self) -> str:
        self._seq += 1
        return f"evt-{self._seq:08d}"

    async def attach(self, ws, gateway_id: str):
        self._ws = ws
        self._gateway_id = gateway_id

    def detach(self, ws):
        if self._ws is ws:
            self._ws = None
            self._gateway_id = None

    def mark_online(self, sn: str):
        self._online.add(sn)

    def mark_offline(self, sn: str):
        self._online.discard(sn)

    async def replay(self, sn: str):
        """SN 上线 → 重放离线缓存(feature.set 折叠为最新)."""
        pending = self._offline_q.pop(sn, [])
        latest_feature = None
        others = []
        for evt in pending:
            if evt["type"] == "feature.set":
                latest_feature = evt
            else:
                others.append(evt)
        for evt in ([latest_feature] if latest_feature else []) + others:
            await self._send(evt)

    async def push(self, sn: str, event: dict) -> bool:
        """投递 push. SN 在线且 WS 在 → 直接发; 否则离线缓存."""
        evt = {"kind": "event", "id": self._next_id(), "type": event["type"],
               "target_sn": sn, "ts": int(time.time() * 1000), "body": event.get("body", {})}
        if self._ws is not None and sn in self._online:
            await self._send(evt)
            return True
        self._offline_q[sn].append(evt)
        return False

    async def _send(self, evt: dict):
        if self._ws is not None:
            await self._ws.send_json(evt)


_mgr: WSManager | None = None

def get_ws_manager() -> WSManager:
    global _mgr
    if _mgr is None:
        _mgr = WSManager()
    return _mgr
```
`terminal_north/ws/__init__.py`:
```python
from terminal_north.ws.manager import get_ws_manager
__all__ = ["get_ws_manager"]
```

- [ ] **Step 4: subscribe 端点（Bearer + 心跳 + ack 回收）**

`terminal_north/ws/subscribe.py`:
```python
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
            kind = msg.get("kind")
            if kind == "ping":
                await ws.send_json({"kind": "pong", "ts": msg.get("ts")})
            # ack: 幂等记录(本期仅消费, push_ack 由 session 路由处理)
    except WebSocketDisconnect:
        mgr.detach(ws)
```

- [ ] **Step 5: 注册 + 跑测试通过**

`terminal_north/main.py`: `from terminal_north.ws import subscribe as ws_subscribe` + `app.include_router(ws_subscribe.router)`。
Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_ws.py -v`
Expected: PASS（至少 reject_bad_token + 单条 push）

- [ ] **Step 6: Commit**
```bash
git add terminal_north/ws/ terminal_north/main.py terminal_north/tests/test_ws.py
git commit -m "feat(terminal-north): S6.4 WS 管理器 + subscribe(心跳/离线队列/push)"
```

---

## Task 14: feature 端点 + session 路由 + 反向 push

**Files:**
- Create: `terminal_north/routers/gateway_session.py`
- Modify: `terminal_north/routers/terminal_report.py`（feature 端点）, `terminal_north/main.py`, `app/routes/internal_terminal.py`（feature-state + /internal/push 触发）
- Test: `terminal_north/tests/test_session.py`

- [ ] **Step 1: 写失败测试**

`terminal_north/tests/test_session.py`:
```python
import respx, httpx

@respx.mock
def test_session_online_forwards(client, auth_headers):
    route = respx.post("http://app:5001/internal/terminal/session").mock(
        return_value=httpx.Response(200, json={"code": 0, "message": "ok", "data": {}}))
    r = client.post("/v1/gateway/session/online", headers=auth_headers,
                    json={"sn": "SN1", "connected_at": 1, "peer_addr": "1.2.3.4:5"})
    assert r.status_code == 200 and route.called

def test_push_ack_idempotent(client, auth_headers):
    p = {"event_id": "evt-1", "sn": "SN1", "ack_code": 0}
    r1 = client.post("/v1/gateway/session/push_ack", headers=auth_headers, json=p)
    r2 = client.post("/v1/gateway/session/push_ack", headers=auth_headers, json=p)
    assert r1.status_code == 200 and r2.status_code == 200   # 幂等不报错

def test_feature_state_report(client, auth_headers):
    r = client.post("/v1/terminal/feature/state/report", headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"features": {"gps_report": True}, "trigger": "boot"}})
    assert r.status_code == 200
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_session.py -v`
Expected: FAIL

- [ ] **Step 3: gateway_session 路由**

`terminal_north/routers/gateway_session.py`:
```python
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
    if eid and registry.seen("ack:" + eid):     # 幂等
        return ok({})
    return ok({})
```

- [ ] **Step 4: feature 端点（terminal_report.py 追加）**

`terminal_north/routers/terminal_report.py` 追加:
```python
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
    return ok({"set_id": req.body.get("set_id", 0)})    # 幂等回执
```

- [ ] **Step 5: 内部 feature-state + push 端点（internal_terminal.py 追加）**

`app/routes/internal_terminal.py` 追加:
```python
@bp.route('/internal/terminal/feature-state', methods=['POST'])
@_internal_only
def terminal_feature_state():
    # 本期: 仅记录(日志/可落表); 不匹配触发 feature.set 由后续 sprint 接
    return jsonify({'code': 0, 'message': 'ok', 'data': {}})
```
> 反向 `/internal/push`（app→north-svc 入队）本期非定位关键路径（下行 feature.set 已在 init 校准时带），列为占位：若后续需要，由 app 调 north-svc 的一个 `POST /internal/push` HTTP（north-svc 侧新增），再经 WS 投递。本 Task 不强制实现，避免 YAGNI。

- [ ] **Step 6: 注册 + 跑测试通过**

`terminal_north/main.py`: `from terminal_north.routers import gateway_session` + include。
Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_session.py -v`
Expected: PASS

- [ ] **Step 7: Commit**
```bash
git add terminal_north/routers/gateway_session.py terminal_north/routers/terminal_report.py \
        terminal_north/main.py app/routes/internal_terminal.py terminal_north/tests/test_session.py
git commit -m "feat(terminal-north): S6.4 session 事件 + feature 端点 + 离线重放"
```

---

# Sprint S6.5 — stub + 端到端联调

## Task 15: stub 路由（patrol/orders/remote_action/upload 契约最小响应）

**Files:**
- Create: `terminal_north/routers/stubs.py`
- Modify: `terminal_north/main.py`
- Test: `terminal_north/tests/test_stubs.py`

- [ ] **Step 1: 写失败测试**

`terminal_north/tests/test_stubs.py`:
```python
def test_patrol_tasks_stub_empty_list(client, auth_headers):
    r = client.get("/v1/terminal/patrol/tasks?status=-1&page=1&size=10",
                   headers={**auth_headers, "X-Terminal-Sn": "SN1"})
    assert r.status_code == 200
    assert r.json()["data"]["list"] == [] and r.json()["data"]["total"] == 0

def test_orders_stub(client, auth_headers):
    r = client.get("/v1/terminal/orders?status=-1&page=1&size=10",
                   headers={**auth_headers, "X-Terminal-Sn": "SN1"})
    assert r.status_code == 200 and r.json()["data"]["list"] == []

def test_remote_action_result_stub(client, auth_headers):
    r = client.post("/v1/terminal/remote_action/result", headers=auth_headers,
                    json={"trace_id": "t", "ts": 0, "body": {"action_id": 1, "success": True}})
    assert r.status_code == 200
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/test_stubs.py -v`
Expected: FAIL

- [ ] **Step 3: stub 路由（契约形状最小响应）**

`terminal_north/routers/stubs.py`:
```python
"""未接入业务的北向端点 — 契约合法最小响应, 保证终端/中间件不崩 (Spec B 范围外, 后续 sprint 接).
patrol/orders → 空列表; stat → 全 0; 写类端点 → code:0."""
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
```
> 路由顺序注意：`/patrol/tasks/stat` 与 `/orders/stat` 必须注册在 `/{id}` 动态路由之前(FastAPI 按声明顺序匹配；上面已先 stat 后 {id})。

- [ ] **Step 4: 注册 + 跑测试通过**

`terminal_north/main.py`: include `stubs.router`。
Run: `cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/ -v`
Expected: 全 PASS。

- [ ] **Step 5: Commit**
```bash
git add terminal_north/routers/stubs.py terminal_north/main.py terminal_north/tests/test_stubs.py
git commit -m "feat(terminal-north): S6.5 patrol/orders/remote/upload stub"
```

---

## Task 16: 端到端联调 + 部署 + presence P1/P2 统一验证

**Files:**
- Modify: `Makefile`（smoke 扩展，已在 Task 3）
- 无新代码；本 Task 为集成验证 + 部署。

- [ ] **Step 1: 全量单测**

Run:
```bash
cd /root/Netflex_claude/Netflex && PYTHONPATH=. python -m pytest terminal_north/tests/ -v && \
docker exec netflex-app python -m pytest tests/test_terminal_identity.py tests/test_internal_terminal.py \
  tests/test_internal_observe.py tests/test_pnr2100_adapter.py tests/test_nearest_beacon_major_minor.py \
  tests/test_attribution_resolver.py -v
```
Expected: 全 PASS。

- [ ] **Step 2: 部署 prod 镜像（两个服务）**

Run:
```bash
cd /root/Netflex_claude/Netflex && make deploy && make terminal-north-build && \
docker compose -f docker-compose.bundle.yml up -d terminal-north && sleep 4 && make smoke
```
Expected: smoke 全绿，含 `terminal-north: HTTP 200`。

- [ ] **Step 3: 端到端手测（curl 模拟中间件北向调用）**

> 需先在设备管理建一个 SN=测试值的 PNR2100 Device，并配一组信标 Device(major/minor/室内坐标)。
```bash
TOKEN="gw_v1_changeme"   # 与容器 env 一致
# 登录(需平台已有对应用户)
curl -s -X POST localhost:18080/v1/terminal/login -H "Authorization: Bearer $TOKEN" \
  -H "X-Terminal-Sn: <SN>" -H "Content-Type: application/json" \
  -d '{"trace_id":"t","ts":0,"body":{"username":"<u>","password":"<p>","sn":"<SN>"}}'
# 会话上线
curl -s -X POST localhost:18080/v1/gateway/session/online -H "Authorization: Bearer $TOKEN" \
  -d '{"sn":"<SN>","connected_at":0}'
# 蓝牙上报(≥3 信标, 含已配置的 major/minor)
curl -s -X POST localhost:18080/v1/terminal/report/bluetooth -H "Authorization: Bearer $TOKEN" \
  -H "X-Terminal-Sn: <SN>" -H "Content-Type: application/json" \
  -d '{"trace_id":"t","ts":0,"body":{"beacons":[{"major":<M>,"minor":<m>,"rssi":-55},{"major":<M>,"minor":<m2>,"rssi":-75},{"major":<M>,"minor":<m3>,"rssi":-85}]}}'
```
- [ ] **Step 4: 验证落库 + presence + 实时页**

Run:
```bash
docker exec netflex-db psql -U netflex -d netflex -c \
  "SELECT device_id, mode, floor_id, indoor_x, indoor_y FROM device_position_current ORDER BY ts DESC LIMIT 5;"
curl -s localhost:5003/api/projects/1/positions/presence | python3 -c "import sys,json;print(json.load(sys.stdin)['overview'])"
```
Expected: 该 PNR2100 device 有 indoor 位置；presence 在线计入登录的人。
**前端视觉一律用户截图验证**（memory `feedback-no-playwright-global-audit`）：实时定位页该人随蓝牙上报出现/移动，与 P1 终端统一呈现。

- [ ] **Step 5: 联调真实中间件（可选，若中间件可达）**

把 tcp2tcp 中间件北向 URL 指向 `http://<server>:18080` + WS `ws://<server>:18080/v1/gateway/subscribe`，用中间件 scenario runner 回放 PNR2100 登录→蓝牙/GPS 上报，确认整链。

- [ ] **Step 6: Commit（如有 smoke/doc 微调）**
```bash
git add Makefile
git commit -m "chore(terminal-north): S6.5 端到端联调 + smoke 扩展"
```

---

## 依赖 / 执行注意（汇总）

- **信标 major/minor 配置**（R6）：蓝牙定位关键路径。执行 Task 16 前，设备管理里 PNR2100 + 信标 Device 必须配齐 major/minor 与室内坐标，否则蓝牙落不了点（会回退 unknown/gps）。解码：`2A31028D46`=major `0x2A31`/minor `0x028D`/RSSI 字节取负。
- **字段名核实**（memory `feedback-plan-field-name-trust`）：Task 6 的 `User.check_password`/`username`、`Personnel.employee_id`/`role`/`user_id`、Task 8 的 `_attach_live_pos` 内部结构、`_positionable_personnel` 实现——执行时 grep 实际代码再下笔，勿盲信本 plan 的字段名。
- **pytest 基建**：若 netflex-app 无 pytest fixtures(`app_ctx`/`make_*`)，Task 4-11 的 `tests/conftest.py` 需先补（push app_context + 建临时实体 + 事务回滚）；或退化为 `docker exec ... python /tmp/x.py` 断言脚本。terminal_north 用 FastAPI TestClient + respx/pytest-asyncio（加入 requirements）。
- **迁移顺序**（memory `migration-ordering-trap`）：terminal_sessions 建表 ALTER 排在依赖它的 SELECT/种子之前。
- **不主动 commit / changelog**（memory `feedback-no-auto-commit` / `feedback-changelog-local-on-request`）：每 Task 给了 commit 命令，但提交节奏由用户/执行流程把控；不写 changelog。
- **并行分支**：本 plan 多为新文件；冲突热点仅 `app/__init__.py`(_auto_migrate)、`app/routes/__init__.py`(蓝图注册)、`presence_calculator.py`、`personnel.py`——合并前在分支内先 merge master 解热点。
- **范围红线**：巡更/工单/远控真实对接、融合定位(Spec C)、多平台分发 = 不做。

---

# 执行期变更 (2026-06-03): 登录鉴权模型 (S6.2 修订)

**背景**: 执行 T6 前发现平台无法直接支持 PNR2100 的 username/password 登录 —— Personnel 无密码字段; User 是后台账号(account/password_hash, role operator/admin)与 Personnel(保安/工程)概念不同; 平台已有 `patrol_applet` 的"设备登录→绑定人员"模式。

**用户决策**:
- 终端登录用**人员专属的"终端业务登录"凭证**(与平台 User 后台账号分开)。在 **系统管理-项目信息-组织构建-新建人员/人员编辑** (前端 `views/OrgTreeTab.vue` 的 personnelForm 抽屉) 增加"终端登录账号/密码"设定, 并用这些信息做登录。
- **S6 只做密码登录**; 扫码登录(qrcode/qr_poll) 本期 **stub** (后续 sprint 接小程序扫码全链)。

**归属仍按已定**: 登录成功 → `open_session(sn, device, personnel)` → `resolve_personnel_for_device` 活动会话优先→回退 device_bindings。

**已核实代码触点**:
- `User.set_password/check_password` (werkzeug generate/check_password_hash) — 镜像到 Personnel。
- `Personnel` 模型 `app/models/personnel.py`; 已有 employee_id/phone/role 等, **无密码**。
- 人员 CRUD: `app/routes/personnel.py` `create_personnel` (POST /api/personnel) / `update_personnel` (PUT /api/personnel/<pid>)。
- 前端表单: `frontend/src/views/OrgTreeTab.vue` `personnelForm` 抽屉 (~419-480), 字段 name/gender/department/title/phone/email + save payload。

## 修订后 S6.2 任务序列 (取代原 T6/T7 的 login 部分)

### Task 5b (新): Personnel 终端凭证列 + 方法 + 迁移
- `app/models/personnel.py` 加列: `terminal_username = db.Column(db.String(64))`、`terminal_password_hash = db.Column(db.String(256))`; 方法 `set_terminal_password(pw)`/`check_terminal_password(pw)` (werkzeug, 镜像 User)。`to_dict()` 暴露 `terminal_username` + `terminal_login_enabled`(=bool(terminal_username and terminal_password_hash)), **不暴露 hash**。
- `app/__init__.py` `_auto_migrate` LOC-C: `ALTER TABLE personnel ADD COLUMN IF NOT EXISTS terminal_username VARCHAR(64)` / `... terminal_password_hash VARCHAR(256)` + `CREATE UNIQUE INDEX IF NOT EXISTS uq_personnel_terminal_username ON personnel(terminal_username) WHERE terminal_username IS NOT NULL AND deleted_at IS NULL`。
- 测试 `tests/test_personnel_terminal_cred.py`: 加列后 set/check_terminal_password 往返; 唯一索引存在。

### Task 6 (修订): 内部 API login/logout/session/user-info
- `_authenticate(data)` 改为: 按 `terminal_username` 查 active Personnel + `check_terminal_password(password)`; 命中返回该 Personnel, 否则 None。**不再查 User**。
- 其余 (login→open_session+token、logout→close_session、session→Device.status+生命周期、user-info→resolve 当前人) 同原 T6。
- `_user_info_for_person`: 用 Personnel 实际字段 (name→real_name, employee_id→job_number, role, project_id, department_id)。

### Task 6b (新): 人员 CRUD 后端接入终端凭证
- `create_personnel`/`update_personnel` 接受 `terminal_username` (写入, 去空白; 空→NULL) 与 `terminal_password` (非空时 `p.set_terminal_password(...)`; 编辑时空密码=不改)。唯一冲突 → 400 `terminal_username_taken`。
- `Personnel.to_dict` 暴露 `terminal_username` + `terminal_login_enabled` (上面已加)。

### Task 6c (新): 人员管理前端表单 (OrgTreeTab.vue)
- `personnelForm` 加 `terminal_username`、`terminal_password` 两字段; 抽屉模板加两个 input ("终端登录账号"/"终端登录密码", 密码 placeholder 编辑时提示"留空不修改"); 新建/编辑 save payload 带上; 回填 `terminal_username` (不回填密码)。
- 改完 `make build-fe`; **视觉由用户截图验证** (memory feedback-no-playwright-global-audit)。

### Task 7 (修订): terminal_north 登录链
- `/v1/terminal/login` (password) → internal login (同原)。
- `/v1/terminal/login/qrcode` → **stub**: 返回 `{qr_content: "", qrid: "", expires_in: 0}` + 日志"QR 登录未启用 (S6)"。
- `/v1/terminal/login/qr_poll` → **stub**: 返回 `{status: 2}` (已过期/未启用, 终端停止轮询)。
- `/logout`、`/user/info` 同原。
