from urllib.parse import parse_qs, urlparse

import pytest

import ssge
from models import Filters


def query(url):
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


def test_url_defaults_to_city_newest_and_page():
    url = ssge.build_search_url(Filters(), 95, [], 2)
    assert url.startswith("https://home.ss.ge/en/real-estate/l/Flat/For-Rent?")
    assert query(url) == {"cityIdList": "95", "order": "1", "page": "2"}


def test_url_carries_every_supported_filter():
    f = Filters.from_request(
        {
            "price": {"min": 500, "max": 900, "currency": "usd"},
            "area": {"min": 50, "max": 80.5},
            "rooms": [2, 3],
            "sort": "price_asc",
        }
    )
    q = query(ssge.build_search_url(f, 96, [47, 3], 1))
    assert q == {
        "cityIdList": "96",
        "subdistrictIds": "3,47",
        "rooms": "2,3",
        "priceType": "1",
        "currencyId": "2",
        "priceFrom": "500",
        "priceTo": "900",
        "areaFrom": "50",
        "areaTo": "80.5",
        "order": "4",
        "page": "1",
    }


def test_five_rooms_means_five_or_more():
    q = query(ssge.build_search_url(Filters(rooms=(1, 5)), 95, [], 1))
    assert q["rooms"] == "1,5,6,7,8,9,10"


def test_gel_price_uses_currency_1():
    q = query(ssge.build_search_url(Filters(price_max=2000, currency="GEL"), 95, [], 1))
    assert q["currencyId"] == "1" and q["priceTo"] == "2000" and "priceFrom" not in q


def test_parse_normalizes_a_listing(item, page):
    [listing] = ssge.parse_search_page(page([item()]))
    assert listing.source == "ssge"
    assert listing.source_id == "1001"
    assert listing.url == "https://home.ss.ge/en/real-estate/2-room-Flat-For-Rent-Sololaki-1001"
    assert listing.title == "2 room Flat For Rent. Sololaki"
    assert listing.rooms == 2 and listing.bedrooms == 1
    assert listing.floor == 2 and listing.floors_total == 4
    assert listing.price_usd == 656 and listing.price_gel == 1700
    assert listing.subdistrict == "Sololaki" and listing.district_id == 5
    assert listing.poster_id == "poster-a"
    assert listing.image_urls == ["https://static.ss.ge/a_Thumb.jpg", "https://static.ss.ge/b_Thumb.jpg"]
    assert listing.furnished is True


def test_parse_tolerates_odd_values(item, page):
    [listing] = ssge.parse_search_page(
        page([item(floorNumber="basement", title="Flat for rent", price={}, appImages=None)])
    )
    assert listing.floor is None and listing.rooms is None
    assert listing.price_usd is None and listing.image_urls == []


def test_parse_skips_sales_and_broken_items(item, page):
    listings = ssge.parse_search_page(
        page([item(dealType=4), item(applicationId=None), {"no": "id"}, item(applicationId=7)])
    )
    assert [l.source_id for l in listings] == ["7"]


def test_parse_empty_results(page):
    assert ssge.parse_search_page(page(None)) == []


@pytest.mark.parametrize("html", ["<html>no data</html>", '<script id="__NEXT_DATA__" type="application/json">{"props":{}}</script>'])
def test_parse_raises_when_page_shape_changes(html):
    with pytest.raises(ssge.ParseError):
        ssge.parse_search_page(html)
