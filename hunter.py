import json
import re
import time
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from urllib.robotparser import RobotFileParser

BASE = Path(__file__).resolve().parent

def load(name):
    return json.loads(
        (BASE / name).read_text(encoding="utf-8")
    )

def save(name, data):
    (BASE / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

def fetch(url):
    request = Request(
        url,
        headers={"User-Agent": "VinylHunterLT/0.1"}
    )
    with urlopen(request, timeout=30) as response:
        return json.loads(response.read())

def check_source(source):
    parsed = urlparse(source["url"])
    base = f"{parsed.scheme}://{parsed.netloc}"
    category = parse_qs(parsed.query)["product_cat"][0]
    api = base + "/wp-json/wc/store/v1"

    robots = RobotFileParser()
    robots.set_url(base + "/robots.txt")
    robots.read()

    def get(path):
        url = api + path
        if not robots.can_fetch("VinylHunterLT", url):
            raise RuntimeError("Robots.txt riboja prieiga")
        time.sleep(2)
        return fetch(url)

    categories = get(
        "/products/categories?" +
        urlencode({"slug": category})
    )

    if not categories:
        raise RuntimeError("Kategorija nerasta")

    category_id = categories[0]["id"]
    results = []

    for page in range(1, 21):
        products = get(
            "/products?" + urlencode({
                "category": category_id,
                "per_page": 50,
                "page": page
            })
        )

        for p in products:
            if not p.get("is_in_stock"):
                continue

            name = p["name"]
            if "PARDUOTA" in name.upper():
                continue

            parts = re.split(
                r"\s+[–—-]\s+", name, maxsplit=1
            )

            prices = p["prices"]
            amount = int(prices["price"]) / (
                10 ** int(prices["currency_minor_unit"])
            )

            results.append({
                "id": source["name"] + ":" + str(p["id"]),
                "artist": parts[0],
                "album": parts[1] if len(parts) > 1 else "",
                "price": f"{amount:.2f} €",
                "type": source["type"],
                "label": "Nauja plokštelė",
                "source": source["name"],
                "url": p["permalink"],
                "image": p["images"][0]["src"]
                if p.get("images") else ""
            })

        if len(products) < 50:
            break

    return results

def main():
    now = datetime.now(timezone.utc).isoformat()
    old = load("records.json")
    previous = {r["id"]: r for r in old}
    records = previous.copy()
    errors = []
    checked = []
    new_count = 0

    for source in load("sources.json"):
        if not source.get("enabled"):
            continue

        try:
            found = check_source(source)

            for key in list(records):
                if records[key].get("source") == source["name"]:
                    del records[key]

            for record in found:
                key = record["id"]
                record["first_seen"] = previous.get(
                    key, {}
                ).get("first_seen", now)

                if key not in previous:
                    new_count += 1

                records[key] = record

            checked.append(source["name"])

        except Exception as error:
            errors.append({
                "source": source["name"],
                "error": str(error)
            })

    save("records.json", list(records.values()))

    save("status.json", {
        "last_check": now,
        "total_records": len(records),
        "new_records": new_count,
        "checked_sources": checked,
        "errors": errors,
        "mode": "live"
    })

    print("Records:", len(records))
    print("Errors:", errors)

if __name__ == "__main__":
    main()
