import json
import re
import time
import html
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import urlparse, parse_qs, urlencode
from urllib.robotparser import RobotFileParser

BASE = Path(__file__).resolve().parent

def load(name, default=None):
    path = BASE / name
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))

def save(name, data):
    (BASE / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

def fetch(url):
    request = Request(
        url,
        headers={
            "User-Agent": "VinylHunterLT/0.3",
            "Accept": "application/json"
        }
    )
    with urlopen(request, timeout=30) as response:
        return json.loads(response.read())

def clean(text):
    return html.unescape(str(text or "")).replace(
        "\u200e", ""
    ).strip()

def attribute(product, taxonomy):
    for attr in product.get("attributes", []):
        if attr.get("taxonomy") == taxonomy:
            return ", ".join(
                clean(t["name"])
                for t in attr.get("terms", [])
            )
    return ""

def check_source(source):
    parsed = urlparse(source["url"])
    base = f"{parsed.scheme}://{parsed.netloc}"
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

    category_id = source.get("category_id")

    if not category_id:
        slug = parse_qs(parsed.query)["product_cat"][0]
        categories = get(
            "/products/categories?" +
            urlencode({"slug": slug})
        )
        matches = [
            c for c in categories
            if c.get("slug") == slug
        ]
        if not matches:
            raise RuntimeError("Kategorija nerasta")
        category_id = matches[0]["id"]

    results = []
    seen = set()

    for page in range(1, 21):
        products = get(
            "/products?" + urlencode({
                "category": category_id,
                "per_page": 50,
                "page": page,
                "orderby": "id",
                "order": "asc"
            })
        )

        if not isinstance(products, list):
            raise RuntimeError("Netinkamas API atsakymas")

        for p in products:
            category_ids = [
                c["id"] for c in p.get("categories", [])
            ]

            if category_id not in category_ids:
                continue

            if not p.get("is_in_stock"):
                continue

            if not p.get("is_purchasable"):
                continue

            name = clean(p["name"])

            if "PARDUOTA" in name.upper():
                continue

            key = source["name"] + ":" + str(p["id"])

            if key in seen:
                continue
            seen.add(key)

            parts = re.split(
                r"\s+[–—-]\s+", name, maxsplit=1
            )

            condition = attribute(
                p, "pa_ploksteles-bukle"
            )

            sleeve = attribute(
                p, "pa_virselio-bukle"
            )

            year = attribute(p, "pa_metai")
            label = attribute(p, "pa_irasu-kompanija")

            record_type = source.get(
                "type", "nepatikslinta"
            )

            grade = condition.upper().strip()

            if grade in [
                "VG+", "VG", "G+", "G",
                "F", "P", "EX", "EX+"
            ]:
                record_type = "naudoti"

            if grade in [
                "SEALED", "FACTORY SEALED",
                "NAUJA", "UZPLĖŠTA",
                "NEATPLĖŠTA"
            ]:
                record_type = "nauji"

            labels = {
                "nauji": "Nauja plokštelė",
                "naudoti": "Naudota plokštelė",
                "nepatikslinta": "Būklė nepatikslinta"
            }

            prices = p["prices"]
            amount = int(prices["price"]) / (
                10 ** int(prices["currency_minor_unit"])
            )

            results.append({
                "id": key,
                "artist": parts[0],
                "album": parts[1] if len(parts) > 1 else "",
                "price": f"{amount:.2f} €",
                "price_value": amount,
                "type": record_type,
                "label": labels.get(record_type, ""),
                "country_group": source.get(
                    "country_group", "unknown"
                ),
                "condition": condition,
                "sleeve_condition": sleeve,
                "year": year,
                "record_label": label,
                "source": source["name"],
                "url": p["permalink"],
                "image": p["images"][0]["src"]
                if p.get("images") else ""
            })

        if len(products) < 50:
            break
    else:
        raise RuntimeError("Pasiekta puslapiu riba")

    return results

def main():
    now = datetime.now(timezone.utc).isoformat()
    old = load("records.json", [])
    previous = {r["id"]: r for r in old}
    history = load("history.json", {})
    records = previous.copy()

    errors = []
    checked = []
    new_count = 0

    for source in load("sources.json", []):
        if not source.get("enabled"):
            continue

        try:
            found = check_source(source)

            for key in list(records):
                if records[key].get("source") == source["name"]:
                    del records[key]

            for record in found:
                key = record["id"]
                prior = previous.get(key, {})
                known = history.get(key, {})

                record["first_seen"] = known.get(
                    "first_seen",
                    prior.get("first_seen", now)
                )

                if key not in history and key not in previous:
                    new_count += 1

                old_price = known.get(
                    "price", prior.get("price")
                )

                if old_price and old_price != record["price"]:
                    record["previous_price"] = old_price
                    record["price_changed_at"] = now
                elif prior.get("previous_price"):
                    record["previous_price"] = prior["previous_price"]
                    record["price_changed_at"] = prior.get(
                        "price_changed_at"
                    )

                history[key] = {
                    "first_seen": record["first_seen"],
                    "price": record["price"]
                }

                records[key] = record

            checked.append(source["name"])

        except Exception as error:
            errors.append({
                "source": source["name"],
                "error": str(error)
            })

    final_records = sorted(
        records.values(),
        key=lambda r: r.get("first_seen", ""),
        reverse=True
    )

    save("records.json", final_records)
    save("history.json", history)

    save("status.json", {
        "last_check": now,
        "total_records": len(final_records),
        "new_records": new_count,
        "lithuanian_records": sum(
            r.get("country_group") == "lt"
            for r in final_records
        ),
        "checked_sources": checked,
        "errors": errors,
        "mode": "live"
    })

    print("Records:", len(final_records))
    print("Errors:", errors)

if __name__ == "__main__":
    try:
        url = "https://vinilonamai.lt/?product_cat=lpnew-liet"
        robots = RobotFileParser()
        robots.set_url("https://vinilonamai.lt/robots.txt")
        robots.read()

        if not robots.can_fetch("VinylHunterLT", url):
            raise RuntimeError("Robots.txt riboja prieiga")

        request = Request(url, headers={
            "User-Agent": "VinylHunterLT/0.4"
        })

        with urlopen(request, timeout=30) as response:
            page = response.read().decode(
                "utf-8", errors="replace"
            )
            print("VINILO NAMAI HTTP:", response.status)
            print("HTML SIZE:", len(page))
            print("PRODUCT CLASS:", "type-product" in page)
            print("PRICE CLASS:", "woocommerce-Price-amount" in page)

    except Exception as error:
        print("HTML TEST ERROR:", str(error))

    main()
