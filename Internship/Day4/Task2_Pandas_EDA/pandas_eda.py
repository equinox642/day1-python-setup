"""Clean a messy sales CSV and write grouped exploratory summaries."""

import argparse
import json
from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = (
    "order_id",
    "order_date",
    "region",
    "product",
    "category",
    "quantity",
    "unit_price",
    "customer_rating",
)
TEXT_COLUMNS = ["region", "product", "category"]


def load_and_clean(input_path: Path) -> tuple[pd.DataFrame, dict]:
    """Read the CSV, standardize fields, fill usable nulls, and audit changes."""
    frame = pd.read_csv(
        input_path,
        na_values=["unknown", "Unknown", "NULL", "null"],
        keep_default_na=True,
    )
    frame.columns = frame.columns.str.strip().str.lower().str.replace(" ", "_", regex=False)

    missing_columns = set(REQUIRED_COLUMNS) - set(frame.columns)
    if missing_columns:
        raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing_columns))}")

    frame = frame[list(REQUIRED_COLUMNS)].copy()
    input_rows = len(frame)

    frame["order_id"] = frame["order_id"].astype("string").str.strip()
    frame["order_id"] = frame["order_id"].replace("", pd.NA)
    for column in TEXT_COLUMNS:
        frame[column] = frame[column].astype("string").str.strip()
        frame[column] = frame[column].replace("", pd.NA)

    frame["order_date"] = pd.to_datetime(
        frame["order_date"].astype("string").str.strip(), errors="coerce", format="mixed"
    )

    duplicate_count = int(frame.duplicated(subset=["order_id"], keep="first").sum())
    frame = frame.drop_duplicates(subset=["order_id"], keep="first").copy()

    invalid_critical = frame["order_id"].isna() | frame["order_date"].isna()
    dropped_incomplete_count = int(invalid_critical.sum())
    frame = frame.loc[~invalid_critical].copy()

    frame["quantity"] = pd.to_numeric(frame["quantity"], errors="coerce")
    frame.loc[frame["quantity"] <= 0, "quantity"] = pd.NA

    cleaned_price = (
        frame["unit_price"]
        .astype("string")
        .str.replace(r"[$,]", "", regex=True)
        .str.strip()
    )
    frame["unit_price"] = pd.to_numeric(cleaned_price, errors="coerce")
    frame.loc[frame["unit_price"] < 0, "unit_price"] = pd.NA

    frame["customer_rating"] = pd.to_numeric(frame["customer_rating"], errors="coerce")
    frame.loc[~frame["customer_rating"].between(1, 5), "customer_rating"] = pd.NA

    fill_counts = {
        column: int(frame[column].isna().sum())
        for column in [*TEXT_COLUMNS, "quantity", "unit_price", "customer_rating"]
    }
    for column in TEXT_COLUMNS:
        frame[column] = frame[column].fillna("Unknown")

    quantity_median = frame["quantity"].median()
    frame["quantity"] = frame["quantity"].fillna(quantity_median if pd.notna(quantity_median) else 0)
    frame["quantity"] = frame["quantity"].round().astype(int)

    price_median = frame["unit_price"].median()
    frame["unit_price"] = frame["unit_price"].fillna(price_median if pd.notna(price_median) else 0)

    rating_median = frame["customer_rating"].median()
    frame["customer_rating"] = frame["customer_rating"].fillna(
        rating_median if pd.notna(rating_median) else 0
    )

    frame["revenue"] = (frame["quantity"] * frame["unit_price"]).round(2)
    frame["month"] = frame["order_date"].dt.to_period("M").astype("string")

    audit = {
        "input_rows": input_rows,
        "duplicate_rows_removed": duplicate_count,
        "rows_dropped_for_missing_order_id_or_invalid_date": dropped_incomplete_count,
        "clean_rows": len(frame),
        "null_values_filled": fill_counts,
        "null_values_remaining": int(frame.isna().sum().sum()),
    }
    return frame, audit


def grouped_analytics(frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Create summary tables by region, category, and month."""
    summaries = {}
    for group_column in ("region", "category", "month"):
        summaries[group_column] = (
            frame.groupby(group_column, dropna=False, as_index=False)
            .agg(
                orders=("order_id", "count"),
                units_sold=("quantity", "sum"),
                total_revenue=("revenue", "sum"),
                average_order_value=("revenue", "mean"),
                average_rating=("customer_rating", "mean"),
            )
            .round(2)
            .sort_values("total_revenue", ascending=False)
            .reset_index(drop=True)
        )
    return summaries


def run_eda(input_path: Path, output_dir: Path) -> dict:
    """Analyze one CSV and write cleaned data, grouped tables, and a JSON summary."""
    frame, audit = load_and_clean(input_path)
    summaries = grouped_analytics(frame)
    output_dir.mkdir(parents=True, exist_ok=True)

    frame.to_csv(output_dir / "cleaned_sales.csv", index=False, float_format="%.2f")
    for group_name, summary_frame in summaries.items():
        summary_frame.to_csv(output_dir / f"{group_name}_summary.csv", index=False)

    average_order_value = float(frame["revenue"].mean()) if not frame.empty else 0.0
    average_customer_rating = float(frame["customer_rating"].mean()) if not frame.empty else 0.0
    report = {
        "input_file": str(input_path),
        "data_quality": audit,
        "overall_indicators": {
            "total_revenue": round(float(frame["revenue"].sum()), 2),
            "average_order_value": round(average_order_value, 2),
            "total_units_sold": int(frame["quantity"].sum()),
            "average_customer_rating": round(average_customer_rating, 2),
        },
        "group_counts": {name: len(group_frame) for name, group_frame in summaries.items()},
    }
    (output_dir / "eda_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean and summarize a messy sales CSV with Pandas.")
    parser.add_argument("input", nargs="?", type=Path, help="CSV file to analyze")
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    args = parser.parse_args()

    project_dir = Path(__file__).resolve().parent
    input_path = args.input or project_dir / "data" / "messy_sales.csv"
    output_dir = args.output_dir
    if not output_dir.is_absolute():
        output_dir = project_dir / output_dir

    report = run_eda(input_path, output_dir)
    audit = report["data_quality"]
    print(
        f"Analyzed {audit['input_rows']} rows: {audit['clean_rows']} clean rows, "
        f"{audit['duplicate_rows_removed']} duplicates removed, "
        f"{audit['rows_dropped_for_missing_order_id_or_invalid_date']} incomplete rows dropped."
    )
    print(f"Total revenue: {report['overall_indicators']['total_revenue']:.2f}")
    print(f"Reports saved to {output_dir}")


if __name__ == "__main__":
    main()
