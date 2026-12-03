import json

import pytest


def ssge_item(**overrides):
    """A synthetic ss.ge search item with the fields the adapter reads."""
    item = {
        "applicationId": 1001,
        "address": {
            "cityId": 95,
            "cityTitle": "Tbilisi",
            "districtId": 5,
            "districtTitle": "Old Tbilisi",
            "subdistrictId": 52,
            "subdistrictTitle": "Sololaki",
            "streetId": 1,
            "streetTitle": "Example St",
            "streetNumber": "3",
        },
        "price": {"priceGeo": 1700, "unitPriceGeo": 27, "priceUsd": 656, "unitPriceUsd": 11, "currencyType": 1},
        "appImages": [
            {"fileName": "https://static.ss.ge/b_Thumb.jpg", "isMain": False, "orderNo": 1},
            {"fileName": "https://static.ss.ge/a_Thumb.jpg", "isMain": True, "orderNo": 0},
        ],
        "title": "2 room Flat For Rent. Sololaki ",
        "totalArea": 62,
        "totalAmountOfFloor": 4,
        "floorNumber": "2",
        "numberOfBedrooms": 1,
        "type": 5,
        "dealType": 1,
        "isExclusive": False,
        "identityVerificationEnabled": False,
        "createDate": "2026-12-03T19:09:15.361808+04:00",
        "userId": "poster-a",
        "isConfirmed": False,
        "detailUrl": "2-room-Flat-For-Rent-Sololaki-1001",
        "similarityGroup": None,
        "furniture": True,
    }
    item.update(overrides)
    return item


def ssge_page(items):
    data = {"props": {"pageProps": {"applicationList": {"realStateItemModel": items, "totalCount": 0}}}}
    return (
        "<!DOCTYPE html><html><body>"
        f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script>'
        "</body></html>"
    )


@pytest.fixture
def item():
    return ssge_item


@pytest.fixture
def page():
    return ssge_page
