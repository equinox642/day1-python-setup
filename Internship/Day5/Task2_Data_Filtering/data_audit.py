"""Filter CSV and JSON order data and write a small audit report."""

import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def load_records(path: Path) -> list[dict]:
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file))
    if path.suffix.lower() == ".json":
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if isinstance(data, list):
            return data
        for key in ("records", "orders", "data"):
            if isinstance(data, dict) and isinstance(data.get(key), list):
                return data[key]
        raise ValueError(f"JSON must contain a list or an orders/records/data list: {path}")
    raise ValueError(f"Unsupported file type: {path.suffix}. Use CSV or JSON.")


def transform(record: dict, source: str) -> dict:
    customer = record.get("customer_name") or record.get("customer") or ""
    if isinstance(customer, dict):
        customer = customer.get("name", "")

    total = record.get("total", record.get("amount"))
    if total is None and isinstance(record.get("items"), list):
        total = sum(
            float(item.get("quantity", 0)) * float(item.get("unit_price", item.get("price", 0)))
            for item in record["items"]
        )

    return {
        "order_id": str(record.get("order_id", record.get("id", ""))).strip(),
        "customer_name": str(customer).strip(),
        "status": str(record.get("status", "")).strip().lower(),
        "total": round(float(total), 2),
        "source": source,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Filter completed orders from CSV and JSON files.")
    parser.add_argument("files", nargs="*", type=Path, help="Input CSV or JSON files")
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    args = parser.parse_args()

    project_dir = Path(__file__).resolve().parent
    input_files = args.files or [project_dir / "data" / "orders.csv", project_dir / "data" / "orders.json"]
    output_dir = args.output_dir
    if not output_dir.is_absolute():
        output_dir = project_dir / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    transformed = []
    rejected = 0
    for path in input_files:
        for raw_record in load_records(path):
            try:
                record = transform(raw_record, path.suffix.lower().lstrip("."))
                if not record["order_id"] or not record["customer_name"]:
                    raise ValueError("missing order ID or customer name")
                transformed.append(record)
            except (AttributeError, TypeError, ValueError):
                rejected += 1

    filtered = [record for record in transformed if record["status"] == "completed"]
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_files": [str(path) for path in input_files],
        "records_read": len(transformed) + rejected,
        "records_transformed": len(transformed),
        "records_rejected_as_invalid": rejected,
        "records_kept_completed": len(filtered),
        "records_filtered_out_by_status": len(transformed) - len(filtered),
        "kept_by_source": dict(Counter(record["source"] for record in filtered)),
    }

    (output_dir / "filtered_records.json").write_text(json.dumps(filtered, indent=2), encoding="utf-8")
    (output_dir / "audit_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Kept {len(filtered)} completed records; audit saved in {output_dir}.")


if __name__ == "__main__":
    main()
