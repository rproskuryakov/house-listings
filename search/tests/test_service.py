import asyncio
from urllib.parse import parse_qs, urlparse

import pytest

import locations
import service
from models import FilterError, Filters

TAXONOMY = {
    "cities": [
        {
            "slug": "tbilisi",
            "name": "Tbilisi",
            "ssgeId": 95,
            "districts": [
                {"id": 5, "name": "Old Tbilisi", "subdistricts": [{"id": 52, "name": "Sololaki"}, {"id": 53, "name": "Mtatsminda"}]},
                {"id": 6, "name": "Vake-Saburtalo", "subdistricts": [{"id": 3, "name": "Saburtalo"}]},
            ],
        }
    ]
}


@pytest.fixture(autouse=True)
def taxonomy(monkeypatch):
    monkeypatch.setattr(locations, "load", lambda: TAXONOMY)


class MemoryCache:
    def __init__(self):
        self.data = {}

    async def get(self, key):
        return self.data.get(key)

    async def put(self, key, value, ttl):
        assert ttl == service.CACHE_TTL_SECONDS
        self.data[key] = value


class FakeSite:
    """Serves ss.ge pages by page number; records every URL requested."""

    def __init__(self, page_html, pages):
        self.pages = pages  # page number -> list of items, or an Exception
        self.page_html = page_html
        self.requested = []

    async def __call__(self, url):
        self.requested.append(url)
        n = int(parse_qs(urlparse(url).query)["page"][0])
        content = self.pages.get(n, [])
        if isinstance(content, Exception):
            raise content
        return self.page_html(content)


def run(coro):
    return asyncio.run(coro)


def ids(result):
    return [c["primary"]["source_id"] for c in result["clusters"]]


def test_fetches_three_source_pages_per_page_and_dedupes(item, page):
    site = FakeSite(page, {4: [item(applicationId=1)], 5: [item(applicationId=2), item(applicationId=1)], 6: [item(applicationId=3)]})
    result = run(service.search(Filters(page=2), site, service.NoCache()))
    assert sorted(int(parse_qs(urlparse(u).query)["page"][0]) for u in site.requested) == [4, 5, 6]
    assert ids(result) == ["1", "2", "3"]
    assert result["sources"] == {"ssge": "ok"} and result["hasMore"] is True and result["page"] == 2


def test_no_more_when_last_page_is_empty(item, page):
    site = FakeSite(page, {1: [item(applicationId=1)]})
    result = run(service.search(Filters(), site, service.NoCache()))
    assert ids(result) == ["1"] and result["hasMore"] is False


def test_districts_expand_to_their_subdistricts(page):
    site = FakeSite(page, {})
    run(service.search(Filters(districts=(5,), subdistricts=(3,)), site, service.NoCache()))
    assert parse_qs(urlparse(site.requested[0]).query)["subdistrictIds"] == ["3,52,53"]


def test_unknown_city_is_a_filter_error(page):
    with pytest.raises(FilterError):
        run(service.search(Filters(city="paris"), FakeSite(page, {}), service.NoCache()))


def test_post_filters(item, page):
    items = [
        item(applicationId=1, floorNumber="1", totalAmountOfFloor=5),
        item(applicationId=2, floorNumber="3", totalAmountOfFloor=5),
        item(applicationId=3, floorNumber="5", totalAmountOfFloor=5),
        item(applicationId=4, floorNumber="3", totalAmountOfFloor=5, furniture=False),
        item(applicationId=5, floorNumber="3", totalAmountOfFloor=5, price={"priceUsd": 250000, "priceGeo": 650000}),
    ]
    site = FakeSite(page, {1: items})
    f = Filters(not_first_floor=True, not_last_floor=True, furnished=True)
    assert ids(run(service.search(f, site, service.NoCache()))) == ["2"]
    f = Filters(floor_min=3, floor_max=4)
    assert ids(run(service.search(f, site, service.NoCache()))) == ["2", "4"]


def test_failed_pages_are_reported_not_raised(item, page):
    site = FakeSite(page, {1: [item(applicationId=1)], 2: RuntimeError("HTTP 429"), 3: [item(applicationId=3)]})
    result = run(service.search(Filters(), site, service.NoCache()))
    assert ids(result) == ["1", "3"]
    assert result["sources"] == {"ssge": "partial"} and "HTTP 429" in result["errors"]["ssge"][0]

    site = FakeSite(page, {n: RuntimeError("down") for n in (1, 2, 3)})
    result = run(service.search(Filters(), site, service.NoCache()))
    assert result["clusters"] == [] and result["sources"] == {"ssge": "error"} and result["hasMore"] is False


def test_a_page_missing_its_data_is_retried_once(item, page):
    calls = []

    async def flaky(url):
        calls.append(url)
        return "<html>no data</html>" if len(calls) == 1 else page([item(applicationId=9)])

    result = run(service.search(Filters(), flaky, service.NoCache()))
    assert "9" in ids(result) and result["sources"] == {"ssge": "ok"}
    assert len(calls) == 4  # 3 pages, one of them twice


def test_cache_serves_repeat_searches(item, page):
    cache = MemoryCache()
    site = FakeSite(page, {1: [item(applicationId=1)]})
    first = run(service.search(Filters(), site, cache))
    assert len(site.requested) == 3 and len(cache.data) == 3
    second = run(service.search(Filters(), site, cache))
    assert len(site.requested) == 3  # nothing fetched the second time
    assert first["clusters"] == second["clusters"]
