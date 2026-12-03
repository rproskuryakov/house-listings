import pytest

from models import FilterError, Filters


def test_defaults():
    f = Filters.from_request({})
    assert f.city == "tbilisi" and f.currency == "USD" and f.sort == "newest" and f.page == 1


def test_full_request():
    f = Filters.from_request(
        {
            "city": "Batumi",
            "districts": [2, 1, 2],
            "subdistricts": ["7"],
            "price": {"min": "300", "max": 900, "currency": "gel"},
            "rooms": [3, 1],
            "area": {"min": 40},
            "floor": {"min": 2, "max": 10},
            "notFirstFloor": True,
            "notLastFloor": True,
            "furnished": False,
            "sort": "price_m2_asc",
            "page": 3,
        }
    )
    assert f.city == "batumi"
    assert f.districts == (1, 2) and f.subdistricts == (7,)
    assert (f.price_min, f.price_max, f.currency) == (300, 900, "GEL")
    assert f.rooms == (1, 3)
    assert (f.area_min, f.area_max) == (40, None)
    assert (f.floor_min, f.floor_max) == (2, 10)
    assert f.not_first_floor and f.not_last_floor and f.furnished is False
    assert f.sort == "price_m2_asc" and f.page == 3


@pytest.mark.parametrize(
    "body",
    [
        [],
        {"price": {"min": 900, "max": 100}},
        {"price": {"min": -1}},
        {"price": {"currency": "EUR"}},
        {"area": {"min": "big"}},
        {"rooms": [0]},
        {"rooms": [6]},
        {"rooms": "2"},
        {"sort": "random"},
        {"furnished": "yes"},
        {"page": 0},
        {"page": 51},
    ],
)
def test_rejects_bad_input(body):
    with pytest.raises(FilterError):
        Filters.from_request(body)
