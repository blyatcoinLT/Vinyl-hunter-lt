
import json
from pathlib import Path
from datetime import datetime, timezone
from lpmanija import check_lpmanija


def main():
    categories = [
        {
            "name": "LPManija",
            "category_id": 33
        },
        {
            "name": "LPManija",
            "category_id": 31
        }
    ]

    records = {}

    for source in categories:
        print("Tikrinama kategorija:", source["category_id"])

        products = check_lpmanija(source)

        for product in products:
            records[product["id"]] = product

    result = {
        "last_check": datetime.now(timezone.utc).isoformat(),
        "total_records": len(records),
        "records": list(records.values())
    }

    path = Path("foreign_records.json")
    temp = path.with_suffix(".tmp")

    temp.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    temp.replace(path)

    print("Is viso uzsienietisku ploksteliu:", len(records))


if __name__ == "__main__":
    main()
