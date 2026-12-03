"""Shared types: the search filters and the normalized listing every source returns."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

SORTS = ("newest", "price_asc", "price_desc", "price_m2_asc")
CURRENCIES = ("GEL", "USD")
MAX_ROOMS = 5  # "5" in the filter means 5 or more


class FilterError(ValueError):
    """The request body could not be turned into valid filters."""


def _opt_number(value: Any, name: str) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise FilterError(f"{name} must be a number") from None
    if number < 0:
        raise FilterError(f"{name} must not be negative")
    return number


def _range(body: dict, key: str) -> tuple[float | None, float | None]:
    raw = body.get(key) or {}
    if not isinstance(raw, dict):
        raise FilterError(f"{key} must be an object with min and max")
    lo = _opt_number(raw.get("min"), f"{key}.min")
    hi = _opt_number(raw.get("max"), f"{key}.max")
    if lo is not None and hi is not None and lo > hi:
        raise FilterError(f"{key}.min is greater than {key}.max")
    return lo, hi


@dataclass(frozen=True)
class Filters:
    city: str = "tbilisi"
    districts: tuple[int, ...] = ()
    subdistricts: tuple[int, ...] = ()
    price_min: float | None = None
    price_max: float | None = None
    currency: str = "USD"
    rooms: tuple[int, ...] = ()
    area_min: float | None = None
    area_max: float | None = None
    floor_min: int | None = None
    floor_max: int | None = None
    not_first_floor: bool = False
    not_last_floor: bool = False
    furnished: bool | None = None
    sort: str = "newest"
    page: int = 1

    @classmethod
    def from_request(cls, body: Any) -> "Filters":
        if not isinstance(body, dict):
            raise FilterError("request body must be a JSON object")

        def int_list(key: str) -> tuple[int, ...]:
            raw = body.get(key) or []
            if not isinstance(raw, list):
                raise FilterError(f"{key} must be a list")
            try:
                return tuple(sorted({int(v) for v in raw}))
            except (TypeError, ValueError):
                raise FilterError(f"{key} must contain numbers") from None

        price = body.get("price") or {}
        currency = str(price.get("currency") or "USD").upper() if isinstance(price, dict) else "USD"
        if currency not in CURRENCIES:
            raise FilterError(f"price.currency must be one of {', '.join(CURRENCIES)}")
        price_min, price_max = _range(body, "price")
        area_min, area_max = _range(body, "area")
        floor_min, floor_max = _range(body, "floor")

        rooms = int_list("rooms")
        if any(r < 1 or r > MAX_ROOMS for r in rooms):
            raise FilterError(f"rooms must be between 1 and {MAX_ROOMS}")

        sort = body.get("sort") or "newest"
        if sort not in SORTS:
            raise FilterError(f"sort must be one of {', '.join(SORTS)}")

        furnished = body.get("furnished")
        if furnished not in (None, True, False):
            raise FilterError("furnished must be true, false or null")

        try:
            raw_page = body.get("page")
            page = 1 if raw_page is None else int(raw_page)
        except (TypeError, ValueError):
            raise FilterError("page must be a number") from None
        if page < 1 or page > 50:
            raise FilterError("page must be between 1 and 50")

        return cls(
            city=str(body.get("city") or "tbilisi").lower(),
            districts=int_list("districts"),
            subdistricts=int_list("subdistricts"),
            price_min=price_min,
            price_max=price_max,
            currency=currency,
            rooms=rooms,
            area_min=area_min,
            area_max=area_max,
            floor_min=int(floor_min) if floor_min is not None else None,
            floor_max=int(floor_max) if floor_max is not None else None,
            not_first_floor=bool(body.get("notFirstFloor")),
            not_last_floor=bool(body.get("notLastFloor")),
            furnished=furnished,
            sort=sort,
            page=page,
        )


@dataclass
class Listing:
    source: str
    source_id: str
    url: str
    title: str
    poster_id: str | None
    city_id: int | None
    city: str | None
    district_id: int | None
    district: str | None
    subdistrict_id: int | None
    subdistrict: str | None
    street: str | None
    street_number: str | None
    price_gel: float | None
    price_usd: float | None
    area_m2: float | None
    rooms: int | None
    bedrooms: int | None
    floor: int | None
    floors_total: int | None
    furnished: bool | None
    created_at: str | None
    image_urls: list[str] = field(default_factory=list)
    site_flags: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Listing":
        return cls(**data)

    def price_in(self, currency: str) -> float | None:
        return self.price_usd if currency == "USD" else self.price_gel
