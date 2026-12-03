"""Build the city -> district -> sub-district list from ss.ge search pages.

ss.ge has no public location API, but every listing on a search page carries
its city, district and sub-district IDs and English titles. This script walks
a number of search pages per city and collects every pair it sees.

Usage:
    python3 scripts/build_ssge_locations.py [--pages 30] [--out search/src/locations.json]

Re-run it occasionally: new sub-districts only show up once listings use them.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

CITIES = {"tbilisi": 95, "batumi": 96, "kutaisi": 97}
CITY_NAMES = {"tbilisi": "Tbilisi", "batumi": "Batumi", "kutaisi": "Kutaisi"}
DEALS = ["For-Rent", "For-Sale"]  # sales widen coverage of rare sub-districts
ORDERS = [1, 3, 4]  # newest, price desc, price asc: different slices of the market
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
NEXT_DATA = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S
)


def fetch_items(deal: str, city_id: int, page: int, order: int) -> list[dict]:
    url = (
        f"https://home.ss.ge/en/real-estate/l/Flat/{deal}"
        f"?cityIdList={city_id}&page={page}&order={order}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    m = NEXT_DATA.search(html)
    if not m:
        return []
    data = json.loads(m.group(1))
    return data["props"]["pageProps"]["applicationList"]["realStateItemModel"] or []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=30, help="pages per city, deal and order")
    ap.add_argument("--delay", type=float, default=0.7, help="seconds between requests")
    ap.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent.parent / "search/src/locations.json"),
    )
    args = ap.parse_args()

    result = []
    for slug, city_id in CITIES.items():
        districts: dict[int, dict] = {}
        for deal in DEALS:
            for order in ORDERS:
                for page in range(1, args.pages + 1):
                    try:
                        items = fetch_items(deal, city_id, page, order)
                    except Exception as e:  # keep going; a partial list is still useful
                        print(f"  {slug} {deal} p{page}: {e}", file=sys.stderr)
                        items = []
                    for it in items:
                        a = it.get("address") or {}
                        if a.get("cityId") != city_id or not a.get("districtId"):
                            continue
                        d = districts.setdefault(
                            a["districtId"],
                            {"id": a["districtId"], "name": a["districtTitle"], "subdistricts": {}},
                        )
                        if a.get("subdistrictId"):
                            d["subdistricts"][a["subdistrictId"]] = a["subdistrictTitle"]
                    time.sleep(args.delay)
            n_sub = sum(len(d["subdistricts"]) for d in districts.values())
            print(f"{slug} {deal}: {len(districts)} districts, {n_sub} sub-districts", file=sys.stderr)

        result.append(
            {
                "slug": slug,
                "name": CITY_NAMES[slug],
                "ssgeId": city_id,
                "districts": [
                    {
                        "id": d["id"],
                        "name": d["name"],
                        "subdistricts": [
                            {"id": sid, "name": name}
                            for sid, name in sorted(d["subdistricts"].items(), key=lambda kv: kv[1])
                        ],
                    }
                    for d in sorted(districts.values(), key=lambda d: d["name"])
                ],
            }
        )

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps({"cities": result}, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
