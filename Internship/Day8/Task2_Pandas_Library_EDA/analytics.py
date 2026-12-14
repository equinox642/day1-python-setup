"""Clean messy library loan records and produce grouped EDA summaries."""

from pathlib import Path
import json

import pandas as pd

from settings import Settings, load_settings

REQUIRED_COLUMNS = {
    "loan_id", "member_id", "title", "category", "checkout_date",
    "return_date", "days_late", "fine_amount",
}


class DataValidationError(ValueError):
    """Raised when tabular input cannot be analyzed as library loans."""


class DataFileError(OSError):
    """Raised when the configured input data cannot be read."""


def clean_records(data: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Normalize fields, drop unusable/duplicate loans, and report cleaning counts."""
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame.")
    if len(data) > 1_000_000:
        raise DataValidationError("Input cannot contain more than 1000000 rows.")
    if data.empty:
        raise DataValidationError("Input dataset is empty.")

    frame = data.copy()
    frame.columns = [str(column).strip().lower() for column in frame.columns]
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise DataValidationError(f"Missing required columns: {', '.join(sorted(missing))}.")

    original_count = len(frame)
    for column in REQUIRED_COLUMNS:
        if frame[column].dtype == object or pd.api.types.is_string_dtype(frame[column]):
            frame[column] = frame[column].replace(r"^\s*$", pd.NA, regex=True)

    normalized_ids = frame["loan_id"].astype("string").str.strip().replace("", pd.NA)
    blank_id_count = int(normalized_ids.isna().sum())
    duplicate_count = int(normalized_ids.dropna().duplicated().sum())
    missing_member_count = int(frame["member_id"].isna().sum())
    missing_title_count = int(frame["title"].isna().sum())
    missing_category_count = int(frame["category"].isna().sum())
    frame["loan_id"] = normalized_ids
    frame = frame.dropna(subset=["loan_id"])
    frame = frame.drop_duplicates(subset=["loan_id"], keep="first")
    valid_id_count = int(frame.shape[0])
    id_drop_count = original_count - valid_id_count

    for column, fallback in (("member_id", "Unknown"), ("title", "Untitled"), ("category", "Unknown")):
        frame[column] = frame[column].astype("string").str.strip().fillna(fallback)
        frame[column] = frame[column].replace("", fallback)
    frame["category"] = frame["category"].str.title()

    parsed_checkout = pd.to_datetime(frame["checkout_date"], errors="coerce", format="mixed")
    invalid_checkout_count = int(parsed_checkout.isna().sum())
    frame["checkout_date"] = parsed_checkout
    frame = frame.dropna(subset=["checkout_date"])
    frame["return_date"] = pd.to_datetime(frame["return_date"], errors="coerce", format="mixed")

    frame["days_late"] = pd.to_numeric(frame["days_late"], errors="coerce").fillna(0).clip(lower=0)
    frame["fine_amount"] = pd.to_numeric(frame["fine_amount"], errors="coerce").fillna(0).clip(lower=0)
    frame["returned"] = frame["return_date"].notna()
    frame["checkout_month"] = frame["checkout_date"].dt.to_period("M").astype("string")
    frame = frame.sort_values(["checkout_date", "loan_id"]).reset_index(drop=True)
    audit = {
        "input_rows": original_count,
        "output_rows": int(len(frame)),
        "rows_removed_for_missing_or_duplicate_loan_id": id_drop_count,
        "rows_removed_for_invalid_checkout_date": invalid_checkout_count,
        "blank_loan_ids_removed": blank_id_count,
        "duplicate_loan_ids_removed": duplicate_count,
        "missing_member_ids_filled": missing_member_count,
        "missing_titles_filled": missing_title_count,
        "missing_categories_filled": missing_category_count,
    }
    return frame, audit


def category_summary(cleaned: pd.DataFrame) -> pd.DataFrame:
    """Aggregate lending and fine indicators by normalized category."""
    if not isinstance(cleaned, pd.DataFrame):
        raise TypeError("cleaned must be a pandas DataFrame.")
    if cleaned.empty:
        return pd.DataFrame(columns=["category", "loans", "unique_members", "returned_rate", "avg_days_late", "total_fines"])
    summary = cleaned.groupby("category", dropna=False).agg(
        loans=("loan_id", "count"),
        unique_members=("member_id", "nunique"),
        returned_rate=("returned", "mean"),
        avg_days_late=("days_late", "mean"),
        total_fines=("fine_amount", "sum"),
    ).reset_index()
    return summary.sort_values("category").reset_index(drop=True)


def monthly_summary(cleaned: pd.DataFrame) -> pd.DataFrame:
    """Summarize checkout volume and fine totals by month."""
    if not isinstance(cleaned, pd.DataFrame):
        raise TypeError("cleaned must be a pandas DataFrame.")
    if cleaned.empty:
        return pd.DataFrame(columns=["checkout_month", "loans", "returned_loans", "total_fines"])
    return (
        cleaned.groupby("checkout_month", dropna=False)
        .agg(loans=("loan_id", "count"), returned_loans=("returned", "sum"), total_fines=("fine_amount", "sum"))
        .reset_index()
        .sort_values("checkout_month")
        .reset_index(drop=True)
    )


def analyze_file(settings: Settings | None = None) -> dict[str, object]:
    """Read configured CSV, clean it, write all reports, and return analysis outputs."""
    settings = settings or load_settings()
    if not isinstance(settings, Settings):
        raise TypeError("settings must be a Settings object.")
    try:
        raw = pd.read_csv(settings.data_file)
    except (OSError, pd.errors.ParserError, UnicodeError) as error:
        raise DataFileError(f"Could not read loan data file: {settings.data_file}") from error
    cleaned, audit = clean_records(raw)
    by_category = category_summary(cleaned)
    by_month = monthly_summary(cleaned)

    try:
        settings.output_dir.mkdir(parents=True, exist_ok=True)
        cleaned.to_csv(settings.output_dir / "cleaned_loans.csv", index=False)
        by_category.to_csv(settings.output_dir / "category_summary.csv", index=False)
        by_month.to_csv(settings.output_dir / "monthly_summary.csv", index=False)
        (settings.output_dir / "audit_summary.json").write_text(
            json.dumps(audit, indent=2), encoding="utf-8"
        )
    except OSError as error:
        raise DataFileError(f"Could not write reports to: {settings.output_dir}") from error
    return {"cleaned": cleaned, "category_summary": by_category, "monthly_summary": by_month, "audit": audit}


def main() -> None:
    result = analyze_file()
    print(f"Analyzed {result['audit']['output_rows']} loans; reports saved to {load_settings().output_dir}")
    print(result["category_summary"].to_string(index=False))


if __name__ == "__main__":
    main()
