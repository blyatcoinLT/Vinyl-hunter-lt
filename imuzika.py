import re
import time
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser

BASE = "https://www.imuzika.lt"
CATALOG = BASE + "/27-lp"
AGENT = "VinylHunterLT/0.5"


class CatalogParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.products = 0
        self.links = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = a.get("class", "").split()

        if "product-miniature" in classes:
            self.products += 1

        if tag == "a":
            href = a.get("href", "")
            if re.search(r"\.html$", href):
                self.links.add(href)


def test():
    robots = RobotFileParser()
    robots.set_url(BASE + "/robots.txt")
    robots.read()

    for number in range(1, 4):
        url = CATALOG

        if number > 1:
            url += f"?page={number}"

        if not robots.can_fetch(AGENT, url):
            raise RuntimeError(
                f"Robots.txt riboja: {url}"
            )

        time.sleep(3)

        request = Request(url, headers={
            "User-Agent": AGENT,
            "Accept": "text/html"
        })

        with urlopen(request, timeout=30) as response:
            page = response.read().decode(
                "utf-8", errors="replace"
            )
            print("HTTP:", response.status)

        parser = CatalogParser()
        parser.feed(page)

        print("PAGE:", number)
        print("URL:", url)
        print("HTML SIZE:", len(page))
        print("PRODUCTS:", parser.products)
        print("LINKS:", len(parser.links))


if __name__ == "__main__":
    test()
