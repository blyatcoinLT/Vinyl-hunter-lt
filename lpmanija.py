
import json
import re
import time
import html
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
from urllib.parse import urlencode

BASE = "https://www.lpmanija.lt"
AGENT = "VinylHunterLT/0.6"
DELAY = 120

last_request = None


def fetch(url):
    global last_request

    if last_request is not None:
        wait = DELAY - (time.monotonic() - last_request)
        if wait > 0:
            time.sleep(wait)

    request = Request(url, headers={"User-Agent": AGENT})

    try:
        with urlopen(request, timeout=90) as response:
            return response.read().decode("utf-8")
    finally:
        last_request = time.monotonic()


def clean(text):
    return html.unescape(
        re.sub(r"<[^>]+>", "", text or "")
    ).strip()


def table_value(text, name):
    pattern = (
        r"<th[^>]*>\s*" + re.escape(name)
        + r"\s*:?\s*</th>\s*<td[^>]*>(.*?)</td>"
    )
    match = re.search(pattern, text, re.I | re.S)
    return clean(match.group(1)) if match else ""


def get_price(product):
    price_html = product.get("price_html", "")

    sale = re.search(
        r"<ins\b[^>]*>(.*?)</ins>",
        price_html,
        re.I | re.S
    )

    if sale:
        text = clean(sale.group(1))
        match = re.search(r"(\d[\d\s]*,\d{2})", text)

        if match:
            return float(
                re.sub(r"\s+", "", match.group(1))
                .replace(",", ".")
            )

    prices = product.get("prices", {})
    minor = int(prices.get("currency_minor_unit", 2))

    return int(prices["price"]) / (10 ** minor)


def check_lpmanija(source):
    robots = RobotFileParser()
    robots.parse(fetch(BASE + "/robots.txt").splitlines())

    category = int(source.get("category_id", 29))
    country = "lt" if category == 29 else "foreign"

    records = []
    seen = set()
    page = 1

    while True:
        params = urlencode({
            "category": category,
            "stock_status": "instock",
            "per_page": 100,
            "orderby": "id",
            "order": "asc",
            "page": page
        })

        url = BASE + "/wp-json/wc/store/v1/products?" + params

        if not robots.can_fetch(AGENT, url):
            raise RuntimeError("LPManija robots.txt neleidžia užklausos")

        products = json.loads(fetch(url))

        if not isinstance(products, list):
            raise RuntimeError("Netinkamas LPManija API atsakymas")

        if not products:
            break

        page_ids = {p["id"] for p in products}

        if page_ids & seen:
            raise RuntimeError("LPManija puslapiai kartojasi")

        seen.update(page_ids)

        for product in products:
            if not product.get("is_in_stock"):
                continue

            if not product.get("is_purchasable"):
                continue

            if product.get("is_on_backorder"):
                continue

            name = clean(product.get("name", ""))
            parts = re.split(r"\s+[–—-]\s+", name, maxsplit=1)

            artist = parts[0]
            album = parts[1] if len(parts) > 1 else name

            description = product.get("short_description", "")

            released = table_value(description, "Released")
            year_match = re.search(r"\b(?:19|20)\d{2}\b", released)
            year = year_match.group(0) if year_match else ""

            label = table_value(description, "Label")
            price = get_price(product)

            images = product.get("images", [])
            image = images[0].get("src", "") if images else ""

            records.append({
                "id": "LPManija:" + str(product["id"]),
                "artist": artist,
                "album": album,
                "price": f"{price:.2f} €",
                "price_value": price,
                "type": "nauji",
                "label": "Nauja",
                "country_group": country,
                "condition": "",
                "sleeve_condition": "",
                "year": year,
                "record_label": label,
                "source": source["name"],
                "url": product.get("permalink", ""),
                "image": image
            })

        print(
            f"LPManija: kategorija {category}, "
            f"puslapis {page}, rasta {len(records)}"
        )

        if len(products) < 100:
            break

        page += 1

    return records
