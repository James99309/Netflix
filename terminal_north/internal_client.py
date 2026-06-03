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


_client = None


def get_internal_client() -> InternalClient:
    global _client
    if _client is None:
        _client = InternalClient()
    return _client
