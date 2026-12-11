from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
import time

BASE = "https://www.imuzika.lt"
AGENT = "VinylHunterLT/0.5"


def fetch(url):
    request = Request(url, headers={
        "User-Agent": AGENT
    })

    with urlopen(request, timeout=30) as response:
        print("HTTP:", response.status)
        return response.read().decode(
            "utf-8", errors="replace"
        )


robots = RobotFileParser()
robots.set_url(BASE + "/robots.txt")
robots.parse(fetch(BASE + "/robots.txt").splitlines())

for number in range(1, 4):
    url = BASE + "/27-lp"

    if number > 1:
        url += f"?page={number}"

    print("PAGE:", number)
    print("URL:", url)

    allowed = robots.can_fetch(AGENT, url)
    print("ALLOWED:", allowed)

    if not allowed:
        raise RuntimeError("Robots.txt riboja prieiga")

    time.sleep(3)
    page = fetch(url)

    print("HTML SIZE:", len(page))
    print("PRODUCTS:", page.count("product-miniature"))
pos = page.find("product-miniature")
print(page[max(0, pos - 300):pos + 12000])
