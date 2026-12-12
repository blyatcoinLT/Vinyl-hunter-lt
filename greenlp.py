import json
import re
import time
import html
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
from urllib.parse import urlencode

BASE = "https://greenlp.lt"
AGENT = "VinylHunterLT/0.7"

def fetch(url):
    time.sleep(3)
    request = Request(url, headers={"User-Agent": AGENT})
    with urlopen(request, timeout=90) as response:
        return response.read().decode("utf-8")

def clean(text):
    return html.unescape(
        re.sub(r"<[^>]+>", "", text or "")
    ).strip()

def check_greenlp(source):
    robots = RobotFileParser()
    robots.parse(fetch(BASE + "/robots.txt").splitlines())

    records = []
    seen = set()
    page = 1

    while True:
        params = urlencode({
            "stock_status": "instock",
            "per_page": 100,
            "orderby": "id",
            "order": "asc",
            "page": page
        })

        url = BASE + "/wp-json/wc/store/v1/products?" + params

        if not robots.can_fetch(AGENT, url):
            raise RuntimeError("GreenLP robots.txt neleidzia uzklausos")

        products = json.loads(fetch(url))

        if not isinstance(products, list):
            raise RuntimeError("Netinkamas GreenLP API atsakymas")

        if not products:
            break

        page_ids = {p["id"] for p in products}

        if page_ids & seen:
            raise RuntimeError("GreenLP puslapiai kartojasi")

        seen.update(page_ids)

        for product in products:

            if not product.get("is_in_stock"):
                continue

            if not product.get("is_purchasable"):
                continue

            if product.get("is_on_backorder"):
                continue

            formats = [
                term.get("name", "")
                for attribute in product.get("attributes", [])
                if attribute.get("taxonomy") == "pa_formatas"
                for term in attribute.get("terms", [])
            ]

            if not any(
                re.search(r"LP|vinil", f, re.I)
                for f in formats
            ):
                continue

            name = clean(product.get("name", ""))

            parts = re.split(
                r"\s+[–—-]\s+", name, maxsplit=1
            )

            artist = parts[0]
            album = parts[1] if len(parts) > 1 else name

            prices = product.get("prices", {})
            minor = int(prices.get("currency_minor_unit", 2))
            price = int(prices["price"]) / (10 ** minor)

            price_text = f"{price:.2f} €"

            price_range = prices.get("price_range")

            if price_range:
                minimum = int(price_range["min_amount"]) / (10 ** minor)
                maximum = int(price_range["max_amount"]) / (10 ** minor)
                price = minimum
                price_text = f"{minimum:.2f}–{maximum:.2f} €"

            images = product.get("images", [])
            image = images[0].get("src", "") if images else ""

            stock = (
                product.get("extensions", {})
                .get("gtm4wp", {})
                .get("item", {})
                .get("stocklevel")
            )

            records.append({
                "id": "GreenLP:" + str(product["id"]),
                "artist": artist,
                "album": album,
                "price": price_text,
                "price_value": price,
                "type": "nauji",
                "label": "Nauja",
                "country_group": "lt",
                "condition": "",
                "sleeve_condition": "",
                "year": "",
                "record_label": "",
                "source": source["name"],
                "url": product.get("permalink", ""),
                "image": image,
                "stock": stock
            })

        print(f"GreenLP: puslapis {page}, rasta {len(records)}")

        if len(products) < 100:
            break

        page += 1

    return records
