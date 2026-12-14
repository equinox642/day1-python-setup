"""Validate JSON/CSV hospital appointments, filter them, and write audit reports."""

import csv
from datetime import datetime
import json
from pathlib import Path
import time
from typing import Any

from settings import Settings, load_settings

OUTPUT_FIELDS = [
    "appointment_id", "patient_name", "patient_age", "doctor_name",
    "department", "appointment_date", "status", "duration_minutes",
]
ALLOWED_STATUSES = {"scheduled", "confirmed", "completed"}


class AppointmentError(Exception):
    """Base class for expected appointment data problems."""


class InputDataError(AppointmentError, ValueError):
    """Raised when input has the wrong structure or a record is invalid."""


class DataFileError(AppointmentError, OSError):
    """Raised when an input or output file cannot be accessed."""


def _text(value: object, field: str, limit: int = 160) -> str:
    if not isinstance(value, str):
        raise InputDataError(f"{field} must be text.")
    value = value.strip()
    if not value:
        raise InputDataError(f"{field} cannot be empty.")
    if len(value) > limit:
        raise InputDataError(f"{field} exceeds {limit} characters.")
    return value


def _integer(value: object, field: str, optional: bool = False) -> int | None:
    if optional and (value is None or (isinstance(value, str) and not value.strip())):
        return None
    if isinstance(value, bool):
        raise InputDataError(f"{field} must be an integer.")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError as error:
            raise InputDataError(f"{field} must be an integer.") from error
    raise InputDataError(f"{field} must be an integer.")


def _appointment_date(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InputDataError("appointment_date must be a date string.")
    value = value.strip()
    parsed = None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        for pattern in ("%m/%d/%Y", "%Y/%m/%d", "%d-%m-%Y"):
            try:
                parsed = datetime.strptime(value, pattern)
                break
            except ValueError:
                continue
    if parsed is None:
        raise InputDataError("appointment_date has an unsupported or invalid format.")
    return parsed.date().isoformat()


def _flatten(record: object) -> dict[str, object]:
    if not isinstance(record, dict):
        raise InputDataError("each appointment must be an object.")
    # JSON input uses nested objects; CSV input already has flat column names.
    if "patient" in record or "provider" in record or "schedule" in record:
        patient, provider, schedule = record.get("patient"), record.get("provider"), record.get("schedule")
        if not isinstance(patient, dict) or not isinstance(provider, dict) or not isinstance(schedule, dict):
            raise InputDataError("patient, provider, and schedule must be objects.")
        return {
            "appointment_id": record.get("appointment_id"),
            "patient_name": patient.get("name"),
            "patient_age": patient.get("age"),
            "doctor_name": provider.get("name"),
            "department": provider.get("department"),
            "appointment_date": schedule.get("date"),
            "status": record.get("status"),
            "duration_minutes": schedule.get("duration_minutes"),
        }
    return record


def normalize_appointment(record: object) -> dict[str, object]:
    """Flatten nested JSON or flat CSV data and enforce the common record schema."""
    values = _flatten(record)
    appointment_id = _text(values.get("appointment_id"), "appointment_id", 40)
    status = _text(values.get("status"), "status", 30).casefold()
    if status not in ALLOWED_STATUSES:
        raise InputDataError("status_excluded")
    patient_age = _integer(values.get("patient_age"), "patient_age", optional=True)
    if patient_age is not None and not 0 <= patient_age <= 120:
        raise InputDataError("patient_age must be between 0 and 120.")
    duration = _integer(values.get("duration_minutes"), "duration_minutes")
    if duration is None or not 1 <= duration <= 480:
        raise InputDataError("duration_minutes must be between 1 and 480.")
    return {
        "appointment_id": appointment_id,
        "patient_name": _text(values.get("patient_name"), "patient_name"),
        "patient_age": patient_age,
        "doctor_name": _text(values.get("doctor_name"), "doctor_name"),
        "department": _text(values.get("department"), "department").title(),
        "appointment_date": _appointment_date(values.get("appointment_date")),
        "status": status,
        "duration_minutes": duration,
    }


def read_records(path: str | Path) -> list[object]:
    """Read a JSON appointment list or a flat CSV table based on the extension."""
    path = Path(path)
    try:
        if path.suffix.casefold() == ".json":
            payload = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                payload = payload.get("appointments")
            if not isinstance(payload, list):
                raise InputDataError("JSON root must be an appointment list or an object with an appointments list.")
            return payload
        if path.suffix.casefold() == ".csv":
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if not reader.fieldnames:
                    return []
                return list(reader)
        raise InputDataError("Input file must use .json or .csv extension.")
    except (OSError, UnicodeError, json.JSONDecodeError, csv.Error) as error:
        raise DataFileError(f"Could not read appointment file: {path}") from error


def filter_records(records: list[object]) -> tuple[list[dict[str, object]], dict[str, int]]:
    """Normalize records, remove invalid/excluded/duplicate appointments, and audit counts."""
    if not isinstance(records, list):
        raise TypeError("records must be a list.")
    if len(records) > 1_000_000:
        raise InputDataError("A single input cannot contain more than 1000000 records.")
    kept: list[dict[str, object]] = []
    seen: set[str] = set()
    reasons: dict[str, int] = {}
    for source_record in records:
        try:
            normalized = normalize_appointment(source_record)
        except InputDataError as error:
            reason = str(error)
            reasons[reason] = reasons.get(reason, 0) + 1
            continue
        appointment_id = str(normalized["appointment_id"])
        if appointment_id in seen:
            reasons["duplicate_appointment_id"] = reasons.get("duplicate_appointment_id", 0) + 1
            continue
        seen.add(appointment_id)
        kept.append(normalized)
    audit = {
        "input_records": len(records),
        "kept_records": len(kept),
        "rejected_records": len(records) - len(kept),
        "rejections_by_reason": dict(sorted(reasons.items())),
    }
    return kept, audit


def _write_outputs(records: list[dict[str, object]], audit: dict[str, Any], output_dir: Path) -> None:
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "filtered_appointments.json").write_text(
            json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        with (output_dir / "filtered_appointments.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS)
            writer.writeheader()
            writer.writerows(records)
        (output_dir / "audit_summary.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    except OSError as error:
        raise DataFileError(f"Could not write appointment audit to: {output_dir}") from error


def run_audit(settings: Settings | None = None) -> dict[str, Any]:
    """Read both configured sources, filter them together, and write outputs plus timings."""
    if settings is None:
        settings = load_settings()
    if not isinstance(settings, Settings):
        raise TypeError("settings must be a Settings object.")
    started = time.perf_counter()
    json_rows = read_records(settings.json_file)
    csv_rows = read_records(settings.csv_file)
    filtered, combined_audit = filter_records(json_rows + csv_rows)
    audit: dict[str, Any] = {
        "sources": {
            str(settings.json_file.name): len(json_rows),
            str(settings.csv_file.name): len(csv_rows),
        },
        **combined_audit,
        "filtered_by_status": {status: sum(row["status"] == status for row in filtered)
                                for status in sorted(ALLOWED_STATUSES)},
        "appointments_by_department": {
            department: sum(row["department"] == department for row in filtered)
            for department in sorted({str(row["department"]) for row in filtered})
        },
        "runtime_seconds": 0.0,
    }
    _write_outputs(filtered, audit, settings.output_dir)
    audit["runtime_seconds"] = round(time.perf_counter() - started, 6)
    try:
        (settings.output_dir / "audit_summary.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    except OSError as error:
        raise DataFileError(f"Could not update timing audit: {settings.output_dir}") from error
    return {"appointments": filtered, "audit": audit}


def main() -> None:
    result = run_audit()
    print(f"Kept {result['audit']['kept_records']} of {result['audit']['input_records']} appointments")
    print(f"Runtime: {result['audit']['runtime_seconds']:.6f} seconds")
    print(f"Audit files saved to {load_settings().output_dir}")


if __name__ == "__main__":
    main()
