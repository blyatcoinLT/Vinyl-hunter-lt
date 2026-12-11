from urllib.request import Request, urlopen
from urllib.error import HTTPError

url = "https://www.imuzika.lt/robots.txt"

try:
    request = Request(url, headers={
        "User-Agent": "VinylHunterLT/0.5"
    })

    with urlopen(request, timeout=30) as response:
        print("HTTP STATUS:", response.status)
        print("FINAL URL:", response.geturl())
        print(response.read().decode(
            "utf-8", errors="replace"
        )[:3000])

except HTTPError as error:
    print("HTTP ERROR:", error.code)
    print("REASON:", error.reason)

except Exception as error:
    print("ERROR:", repr(error))
