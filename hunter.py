import json
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
RECORDS = BASE / "records.json"

def load_records():
    if RECORDS.exists():
        return json.loads(
            RECORDS.read_text(encoding="utf-8")
        )
    return []

def save_records(records):
    RECORDS.write_text(
        json.dumps(
            records,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

def main():
    records = load_records()
    save_records(records)

    status = {
        "last_check": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_records": len(records),
        "mode": "test"
    }

    (BASE / "status.json").write_text(
        json.dumps(status, indent=2),
        encoding="utf-8"
    )

    print("Vinyl Hunter LT: OK")
    print("Records:", len(records))

if __name__ == "__main__":
    main()
