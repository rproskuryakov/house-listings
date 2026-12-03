"""ss.ge adapter: builds search-page URLs and parses the listings out of them.

ss.ge has no public API. Its search page is a Next.js page that embeds the
results as JSON in a <script id="__NEXT_DATA__"> tag, which is what we read.

Query parameters (found by reading the site's own search code, Dec 2026):
    cityIdList       95 Tbilisi, 96 Batumi, 97 Kutaisi
    subdistrictIds   comma-separated
    rooms            comma-separated room counts
    priceFrom/To     needs priceType=1 (total price) and currencyId (1 GEL, 2 USD)
    areaFrom/To      m2
    order            1 newest, 3 price desc, 4 price asc, 6 price per m2 asc
    page             1-based, 16 listings per page
There is no floor or furnished parameter; those are filtered after fetching.
"""

from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urlencode

from models import MAX_ROOMS, Filters, Listing

SOURCE = "ssge"
BASE = "https://home.ss.ge/en/real-estate"
SEARCH_PATH = f"{BASE}/l/Flat/For-Rent"
PAGE_SIZE = 16
CURRENCY_IDS = {"GEL": 1, "USD": 2}
ORDERS = {"newest": 1, "price_desc": 3, "price_asc": 4, "price_m2_asc": 6}
ROOMS_OVERFLOW = range(MAX_ROOMS, 11)  # "5+" asks ss.ge for 5..10 rooms

_NEXT_DATA = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S
)
_ROOMS_IN_TITLE = re.compile(r"^\s*(\d+)\s*room", re.I)


class ParseError(Exception):
    """The page did not have the structure we expect; ss.ge probably changed it."""


def _num(value: float | None) -> str:
    return str(int(value)) if value is not None and float(value).is_integer() else str(value)


def build_search_url(filters: Filters, city_id: int, subdistrict_ids: list[int], page: int) -> str:
    params: dict[str, Any] = {"cityIdList": city_id}
    if subdistrict_ids:
        params["subdistrictIds"] = ",".join(str(i) for i in sorted(subdistrict_ids))
    if filters.rooms:
        rooms: set[int] = set()
        for r in filters.rooms:
            rooms.update(ROOMS_OVERFLOW if r >= MAX_ROOMS else [r])
        params["rooms"] = ",".join(str(r) for r in sorted(rooms))
    if filters.price_min is not None or filters.price_max is not None:
        params["priceType"] = 1
        params["currencyId"] = CURRENCY_IDS[filters.currency]
        if filters.price_min is not None:
            params["priceFrom"] = _num(filters.price_min)
        if filters.price_max is not None:
            params["priceTo"] = _num(filters.price_max)
    if filters.area_min is not None:
        params["areaFrom"] = _num(filters.area_min)
    if filters.area_max is not None:
        params["areaTo"] = _num(filters.area_max)
    params["order"] = ORDERS[filters.sort]
    params["page"] = page
    return f"{SEARCH_PATH}?{urlencode(params, safe=',')}"


def _int(value: Any) -> int | None:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _float(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _listing(item: dict[str, Any]) -> Listing:
    if item.get("applicationId") is None:
        raise KeyError("applicationId")
    address = item.get("address") or {}
    price = item.get("price") or {}
    title = item.get("title") or ""
    rooms_match = _ROOMS_IN_TITLE.match(title)
    images = sorted(item.get("appImages") or [], key=lambda i: i.get("orderNo", 0))
    return Listing(
        source=SOURCE,
        source_id=str(item["applicationId"]),
        url=f"{BASE}/{item.get('detailUrl') or item['applicationId']}",
        title=title.strip(),
        poster_id=item.get("userId"),
        city_id=address.get("cityId"),
        city=address.get("cityTitle"),
        district_id=address.get("districtId"),
        district=address.get("districtTitle"),
        subdistrict_id=address.get("subdistrictId"),
        subdistrict=address.get("subdistrictTitle"),
        street=address.get("streetTitle"),
        street_number=address.get("streetNumber"),
        price_gel=_float(price.get("priceGeo")),
        price_usd=_float(price.get("priceUsd")),
        area_m2=_float(item.get("totalArea")),
        rooms=int(rooms_match.group(1)) if rooms_match else None,
        bedrooms=_int(item.get("numberOfBedrooms")),
        floor=_int(item.get("floorNumber")),
        floors_total=_int(item.get("totalAmountOfFloor")),
        furnished=item.get("furniture"),
        created_at=item.get("createDate"),
        image_urls=[i["fileName"] for i in images if i.get("fileName")],
        site_flags={
            "isConfirmed": item.get("isConfirmed"),
            "identityVerified": item.get("identityVerificationEnabled"),
            "isExclusive": item.get("isExclusive"),
            "similarityGroup": item.get("similarityGroup"),
        },
    )


def parse_search_page(html: str) -> list[Listing]:
    match = _NEXT_DATA.search(html)
    if not match:
        raise ParseError("no __NEXT_DATA__ script on the page")
    try:
        data = json.loads(match.group(1))
        items = data["props"]["pageProps"]["applicationList"]["realStateItemModel"]
    except (ValueError, KeyError, TypeError) as e:
        raise ParseError(f"unexpected __NEXT_DATA__ shape: {e!r}") from None
    if items is None:
        return []
    if not isinstance(items, list):
        raise ParseError("realStateItemModel is not a list")
    listings = []
    for item in items:
        # Skip anything that is not a flat for rent (dealType 1, type 5).
        if item.get("dealType") not in (None, 1) or item.get("type") not in (None, 5):
            continue
        try:
            listings.append(_listing(item))
        except (KeyError, TypeError):
            continue  # one malformed listing should not sink the page
    return listings
