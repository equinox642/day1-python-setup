import pandas as pd
import pytest

from analytics import (
    DataFileError, DataValidationError, analyze_file, category_summary,
    clean_records, monthly_summary,
)
from settings import Settings


def sample_frame():
    return pd.DataFrame([
        {"loan_id": " A1 ", "member_id": None, "title": " Book ", "category": "fiction", "checkout_date": "2026-01-02", "return_date": None, "days_late": "bad", "fine_amount": None},
        {"loan_id": "A1", "member_id": "M2", "title": "Duplicate", "category": "Fiction", "checkout_date": "2026-01-03", "return_date": "2026-01-04", "days_late": 0, "fine_amount": 0},
        {"loan_id": "A2", "member_id": "M2", "title": None, "category": None, "checkout_date": "01/05/2026", "return_date": "bad date", "days_late": -3, "fine_amount": -2},
        {"loan_id": "A3", "member_id": "M3", "title": "Bad Date", "category": "History", "checkout_date": "not-a-date", "return_date": None, "days_late": 0, "fine_amount": 0},
        {"loan_id": " ", "member_id": "M4", "title": "No ID", "category": "History", "checkout_date": "2026-01-10", "return_date": None, "days_late": 0, "fine_amount": 0},
    ])


def test_cleaning_handles_nulls_duplicates_bad_dates_and_negative_values():
    cleaned, audit = clean_records(sample_frame())
    assert list(cleaned["loan_id"]) == ["A1", "A2"]
    assert cleaned.loc[0, "member_id"] == "Unknown"
    assert cleaned.loc[1, "title"] == "Untitled"
    assert cleaned.loc[1, "category"] == "Unknown"
    assert cleaned["days_late"].tolist() == [0, 0]
    assert cleaned["fine_amount"].tolist() == [0, 0]
    assert cleaned["returned"].tolist() == [False, False]
    assert audit["input_rows"] == 5
    assert audit["output_rows"] == 2
    assert audit["rows_removed_for_invalid_checkout_date"] == 1


def test_empty_wrong_type_and_missing_columns_are_reported():
    with pytest.raises(TypeError):
        clean_records([])
    with pytest.raises(DataValidationError, match="empty"):
        clean_records(pd.DataFrame())
    with pytest.raises(DataValidationError, match="Missing required"):
        clean_records(pd.DataFrame({"loan_id": ["1"]}))


def test_large_input_limit_is_checked():
    large = pd.DataFrame({column: [] for column in [
        "loan_id", "member_id", "title", "category", "checkout_date", "return_date", "days_late", "fine_amount"
    ]})
    # Set the frame's row count without allocating a million full records.
    large = pd.DataFrame({"loan_id": range(1_000_001)})
    with pytest.raises(DataValidationError, match="1000000"):
        clean_records(large)


def test_grouped_category_and_month_summaries():
    cleaned, _ = clean_records(sample_frame())
    by_category = category_summary(cleaned)
    by_month = monthly_summary(cleaned)
    assert set(by_category["category"]) == {"Fiction", "Unknown"}
    assert by_category["loans"].sum() == 2
    assert by_month.loc[0, "loans"] == 2
    assert by_month.loc[0, "returned_loans"] == 0
    assert category_summary(cleaned.iloc[0:0]).empty
    assert monthly_summary(cleaned.iloc[0:0]).empty
    with pytest.raises(TypeError):
        category_summary([])
    with pytest.raises(TypeError):
        monthly_summary(None)


def test_end_to_end_writes_clean_and_summary_files(tmp_path):
    source = tmp_path / "messy.csv"
    sample_frame().to_csv(source, index=False)
    output = tmp_path / "results"
    settings = Settings(source, output)
    result = analyze_file(settings)
    assert result["audit"]["output_rows"] == 2
    assert (output / "cleaned_loans.csv").exists()
    assert (output / "category_summary.csv").exists()
    assert (output / "monthly_summary.csv").exists()
    assert (output / "audit_summary.json").exists()


def test_file_and_settings_errors_are_clear(tmp_path):
    settings = Settings(tmp_path / "absent.csv", tmp_path / "output")
    with pytest.raises(DataFileError, match="Could not read"):
        analyze_file(settings)
    with pytest.raises(TypeError):
        analyze_file("not settings")
