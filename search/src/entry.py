"""Search Worker entry point.

Routes (reached from the Astro site through a service binding):
    GET  /api/health      liveness check
    GET  /api/locations   cities, districts and sub-districts for the filter UI
    POST /api/search      run a search; body = filters (see models.Filters.from_request)
"""

from urllib.parse import urlparse

from workers import Response, WorkerEntrypoint, fetch

import locations
import service
from models import FilterError, Filters

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)


class SourceHTTPError(Exception):
    pass


async def fetch_text(url: str) -> str:
    resp = await fetch(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "en"})
    if resp.status != 200:
        raise SourceHTTPError(f"{url} returned HTTP {resp.status}")
    return await resp.text()


class KVCache:
    """service.Cache on top of a Workers KV binding."""

    def __init__(self, kv):
        self.kv = kv

    async def get(self, key):
        value = await self.kv.get(key)
        return None if value is None else str(value)

    async def put(self, key, value, ttl):
        await self.kv.put(key, value, expirationTtl=ttl)


def _error(status, message):
    return Response.json({"error": message}, status=status)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        path = urlparse(request.url).path.rstrip("/")
        method = request.method

        if path == "/api/health" and method == "GET":
            return Response.json({"ok": True})

        if path == "/api/locations" and method == "GET":
            return Response.json(locations.load())

        if path == "/api/search":
            if method != "POST":
                return _error(405, "use POST")
            try:
                body = await request.json()
            except Exception:
                return _error(400, "request body must be JSON")
            try:
                filters = Filters.from_request(body)
                cache = KVCache(self.env.CACHE) if hasattr(self.env, "CACHE") else service.NoCache()
                result = await service.search(filters, fetch_text, cache)
            except FilterError as e:
                return _error(400, str(e))
            return Response.json(result)

        return _error(404, "not found")
