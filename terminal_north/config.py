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
