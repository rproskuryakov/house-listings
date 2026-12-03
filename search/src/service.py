"""One search: fetch the source pages (through the cache), parse, filter, and shape the response.

Runtime-independent: the Worker passes in an async `fetch_text` and a `cache`,
so this module runs unchanged under pytest.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Awaitable, Callable, Protocol

import locations
import ssge
from models import FilterError, Filters, Listing

PAGES_PER_REQUEST = 3  # source pages fetched in parallel for one page of ours
CACHE_TTL_SECONDS = 600
CACHE_VERSION = "v1"  # bump when the parsed listing shape changes
MAX_RENT_USD = 30_000  # anything above this is a sale mislabelled as a rental
FETCH_ATTEMPTS = 2

FetchText = Callable[[str], Awaitable[str]]


class Cache(Protocol):
    async def get(self, key: str) -> str | None: ...
    async def put(self, key: str, value: str, ttl: int) -> None: ...


class NoCache:
    async def get(self, key: str) -> str | None:
        return None

    async def put(self, key: str, value: str, ttl: int) -> None:
        return None


async def _load_page(url: str, fetch_text: FetchText, cache: Cache) -> list[Listing]:
    key = f"ssge:{CACHE_VERSION}:{url}"
    cached = await cache.get(key)
    if cached is not None:
        return [Listing.from_dict(d) for d in json.loads(cached)]
    # ss.ge now and then serves a page without its listing data; a second try usually works.
    for attempt in range(FETCH_ATTEMPTS):
        try:
            listings = ssge.parse_search_page(await fetch_text(url))
            break
        except Exception:
            if attempt == FETCH_ATTEMPTS - 1:
                raise
    await cache.put(key, json.dumps([l.to_dict() for l in listings]), CACHE_TTL_SECONDS)
    return listings


def _keep(listing: Listing, f: Filters) -> bool:
    if listing.price_usd is not None and listing.price_usd > MAX_RENT_USD:
        return False
    floor = listing.floor
    if f.floor_min is not None and (floor is None or floor < f.floor_min):
        return False
    if f.floor_max is not None and (floor is None or floor > f.floor_max):
        return False
    if f.not_first_floor and (floor is None or floor <= 1):
        return False
    if f.not_last_floor and (floor is None or listing.floors_total is None or floor >= listing.floors_total):
        return False
    if f.furnished is not None and listing.furnished is not f.furnished:
        return False
    return True


async def search(filters: Filters, fetch_text: FetchText, cache: Cache) -> dict[str, Any]:
    try:
        city = locations.city(filters.city)
    except locations.UnknownCity as e:
        raise FilterError(str(e)) from None
    subdistricts = locations.subdistricts_for(filters.city, filters.districts, filters.subdistricts)

    first = (filters.page - 1) * PAGES_PER_REQUEST + 1
    urls = [
        ssge.build_search_url(filters, city["ssgeId"], subdistricts, n)
        for n in range(first, first + PAGES_PER_REQUEST)
    ]
    pages = await asyncio.gather(*(_load_page(u, fetch_text, cache) for u in urls), return_exceptions=True)

    errors = [repr(p) for p in pages if isinstance(p, BaseException)]
    ok_pages = [p for p in pages if not isinstance(p, BaseException)]
    status = "ok" if not errors else ("partial" if ok_pages else "error")

    seen: set[str] = set()
    clusters = []
    for page in ok_pages:
        for listing in page:
            if listing.source_id in seen or not _keep(listing, filters):
                continue
            seen.add(listing.source_id)
            # M1 has no duplicate grouping yet: every listing is its own cluster.
            clusters.append({"primary": listing.to_dict(), "copies": []})

    last = pages[-1]
    has_more = not isinstance(last, BaseException) and len(last) > 0
    return {
        "clusters": clusters,
        "sources": {ssge.SOURCE: status},
        "errors": {ssge.SOURCE: errors} if errors else {},
        "page": filters.page,
        "hasMore": has_more,
    }
