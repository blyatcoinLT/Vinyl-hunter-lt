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
def check_html_source(source):
    from html.parser import HTMLParser
    from urllib.parse import urljoin

    class ProductParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.products = []
            self.current = None
            self.next_url = None

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            classes = a.get("class", "").split()

            if tag == "a" and "next" in classes:
                self.next_url = a.get("href")

            if tag == "li" and "type-product" in classes:
                self.current = {
                    "classes": classes,
                    "text": [],
                    "url": "",
                    "image": ""
                }

            if self.current is not None:
                if tag == "a" and not self.current["url"]:
                    self.current["url"] = a.get("href", "")

                if tag == "img" and not self.current["image"]:
                    self.current["image"] = (
                        a.get("data-src") or a.get("src", "")
                    )

        def handle_data(self, data):
            if self.current is not None:
                text = clean(data)
                if text:
                    self.current["text"].append(text)

        def handle_endtag(self, tag):
            if tag == "li" and self.current is not None:
                self.products.append(self.current)
                self.current = None

    url = source["url"]
    parsed = urlparse(url)
