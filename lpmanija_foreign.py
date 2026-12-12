import json
from pathlib import Path
from datetime import datetime, timezone
from lpmanija import check_lpmanija


def main():
    path = Path("foreign_records.json")
    now = datetime.now(timezone.utc).isoformat()

    old_data = {"records": []}

    if path.exists():
        old_data = json.loads(
            path.read_text(encoding="utf-8")
        )

    old_records = {
        r["id"]: r
        for r in old_data.get("records", [])
    }

    history = old_data.get("history", {})

    for record_id, record in old_records.items():
        if record_id not in history:
            history[record_id] = {
                "first_seen": record.get("first_seen")
                or old_data.get("last_check")
                or now,
                "price": record.get("price"),
                "previous_price": record.get("previous_price"),
                "price_changes": []
            }

    categories = [
        {"name": "LPManija", "category_id": 33},
        {"name": "LPManija", "category_id": 31}
    ]

    records = {}
    new_count = 0
    discount_count = 0

    for source in categories:
        print("Tikrinama kategorija:", source["category_id"])

        products = check_lpmanija(source)

        for product in products:
            records[product["id"]] = product

    for record_id, product in records.items():

        if record_id not in history:
            history[record_id] = {
                "first_seen": now,
                "price": product["price"],
                "previous_price": None,
                "price_changes": []
            }
            new_count += 1

        entry = history[record_id]
        old_price = entry.get("price")
        new_price = product["price"]

        if old_price and old_price != new_price:
            entry["previous_price"] = old_price

            entry.setdefault("price_changes", []).append({
                "date": now,
                "old_price": old_price,
                "new_price": new_price
            })

        entry["price"] = new_price

        product["first_seen"] = entry["first_seen"]
        product["previous_price"] = entry.get("previous_price")

        previous = product["previous_price"]

        if previous:
            try:
                previous_value = float(
                    previous.replace("€", "")
                    .replace(",", ".").strip()
                )

                if product["price_value"] < previous_value:
                    discount_count += 1

            except (ValueError, TypeError):
                pass

    result = {
        "last_check": now,
        "total_records": len(records),
        "new_records": new_count,
        "discounted_records": discount_count,
        "records": list(records.values()),
        "history": history
    }

    temp = path.with_suffix(".tmp")

    temp.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    temp.replace(path)

    print("Is viso uzsienietisku ploksteliu:", len(records))
    print("Nauji radiniai:", new_count)
    print("Atpigusios ploksteles:", discount_count)


if __name__ == "__main__":
    main()
