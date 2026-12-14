import csv
import json

import pytest

from appointment_audit import (
    DataFileError, InputDataError, filter_records, normalize_appointment,
    read_records, run_audit,
)
from settings import Settings


def nested_record(**updates):
    row = {
        "appointment_id": "APT-1",
        "patient": {"name": "Asha Rao", "age": 35},
        "provider": {"name": "Dr. Sen", "department": "cardiology"},
        "schedule": {"date": "2026-09-01T10:30:00", "duration_minutes": 30},
        "status": "Scheduled",
    }
    row.update(updates)
    return row


def test_normalizes_nested_json_record_and_mixed_date():
    record = normalize_appointment(nested_record(schedule={"date": "09/01/2026", "duration_minutes": "30"}))
    assert record == {
        "appointment_id": "APT-1", "patient_name": "Asha Rao", "patient_age": 35,
        "doctor_name": "Dr. Sen", "department": "Cardiology", "appointment_date": "2026-09-01",
        "status": "scheduled", "duration_minutes": 30,
    }


@pytest.mark.parametrize("record", [None, [], "record"])
def test_rejects_wrong_record_types(record):
    with pytest.raises(InputDataError):
        normalize_appointment(record)


@pytest.mark.parametrize("field_value", [None, "", "  ", 2])
def test_rejects_empty_or_wrong_required_fields(field_value):
    record = nested_record(appointment_id=field_value)
    with pytest.raises(InputDataError):
        normalize_appointment(record)


@pytest.mark.parametrize("age", [-1, 121, True, "unknown"])
def test_rejects_invalid_patient_age(age):
    with pytest.raises(InputDataError, match="patient_age"):
        normalize_appointment(nested_record(patient={"name": "Asha", "age": age}))


@pytest.mark.parametrize("duration", [0, -5, 481, True, "long"])
def test_rejects_invalid_duration(duration):
    with pytest.raises(InputDataError, match="duration_minutes"):
        normalize_appointment(nested_record(schedule={"date": "2026-09-01", "duration_minutes": duration}))


def test_rejects_bad_dates_status_and_nested_wrong_types():
    with pytest.raises(InputDataError, match="appointment_date"):
        normalize_appointment(nested_record(schedule={"date": "yesterday", "duration_minutes": 30}))
    with pytest.raises(InputDataError, match="status_excluded"):
        normalize_appointment(nested_record(status="cancelled"))
    with pytest.raises(InputDataError, match="must be objects"):
        normalize_appointment(nested_record(patient=[]))


def test_filters_duplicates_and_audits_rejection_reasons():
    first = nested_record()
    second = nested_record(patient={"name": "Other", "age": 20})
    cancelled = nested_record(appointment_id="APT-2", status="cancelled")
    result, audit = filter_records([first, second, cancelled, None])
    assert [row["appointment_id"] for row in result] == ["APT-1"]
    assert audit["input_records"] == 4
    assert audit["kept_records"] == 1
    assert audit["rejections_by_reason"]["duplicate_appointment_id"] == 1
    assert audit["rejections_by_reason"]["status_excluded"] == 1


def test_empty_wrong_type_and_very_large_input_checks():
    assert filter_records([]) == ([], {
        "input_records": 0, "kept_records": 0, "rejected_records": 0, "rejections_by_reason": {}
    })
    with pytest.raises(TypeError):
        filter_records({})

    class LargeList(list):
        def __len__(self):
            return 1_000_001

    with pytest.raises(InputDataError, match="1000000"):
        filter_records(LargeList())


def test_read_records_supports_json_and_csv_and_rejects_bad_inputs(tmp_path):
    json_path = tmp_path / "records.json"
    json_path.write_text(json.dumps({"appointments": [nested_record()]}), encoding="utf-8")
    assert len(read_records(json_path)) == 1

    csv_path = tmp_path / "records.csv"
    csv_path.write_text(
        "appointment_id,patient_name,patient_age,doctor_name,department,appointment_date,status,duration_minutes\n"
        "APT-2,Sam,22,Dr X,ENT,2026-09-02,confirmed,30\n",
        encoding="utf-8",
    )
    csv_row = read_records(csv_path)[0]
    assert normalize_appointment(csv_row)["patient_name"] == "Sam"

    malformed = tmp_path / "bad.json"
    malformed.write_text("{", encoding="utf-8")
    with pytest.raises(DataFileError):
        read_records(malformed)
    with pytest.raises(InputDataError, match="extension"):
        read_records(tmp_path / "records.txt")
    with pytest.raises(DataFileError, match="Could not read"):
        read_records(tmp_path / "missing.csv")


def test_end_to_end_combines_sources_writes_outputs_and_runtime(tmp_path):
    json_path = tmp_path / "input.json"
    json_path.write_text(json.dumps({"appointments": [nested_record()]}), encoding="utf-8")
    csv_path = tmp_path / "input.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "appointment_id", "patient_name", "patient_age", "doctor_name", "department",
            "appointment_date", "status", "duration_minutes",
        ])
        writer.writeheader()
        writer.writerow({
            "appointment_id": "APT-2", "patient_name": "Sam", "patient_age": "22",
            "doctor_name": "Dr X", "department": "ENT", "appointment_date": "2026-09-02",
            "status": "confirmed", "duration_minutes": "30",
        })
    output = tmp_path / "output"
    result = run_audit(Settings(json_path, csv_path, output))
    assert result["audit"]["kept_records"] == 2
    assert result["audit"]["runtime_seconds"] >= 0
    assert result["audit"]["appointments_by_department"] == {"Cardiology": 1, "Ent": 1}
    assert result["audit"]["filtered_by_status"] == {"completed": 0, "confirmed": 1, "scheduled": 1}
    assert (output / "filtered_appointments.json").exists()
    assert (output / "filtered_appointments.csv").exists()
    assert json.loads((output / "audit_summary.json").read_text(encoding="utf-8"))["input_records"] == 2


def test_file_and_settings_type_errors_are_clear(tmp_path):
    with pytest.raises(TypeError):
        run_audit("bad settings")
    settings = Settings(tmp_path / "missing.json", tmp_path / "missing.csv", tmp_path / "output")
    with pytest.raises(DataFileError):
        run_audit(settings)
