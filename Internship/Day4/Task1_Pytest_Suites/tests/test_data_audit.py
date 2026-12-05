import csv
import json
import sys

import pytest

import data_audit


def test_load_csv_supports_utf8_bom(tmp_path):
    path = tmp_path / "orders.csv"
    path.write_text("\ufefforder_id,customer_name,status,total\n1,Ada,completed,12.50\n", encoding="utf-8")

    assert data_audit.load_records(path) == [
        {"order_id": "1", "customer_name": "Ada", "status": "completed", "total": "12.50"}
    ]


@pytest.mark.parametrize(
    "payload",
    [
        [{"id": 1}],
        {"records": [{"id": 1}]},
        {"orders": [{"id": 1}]},
        {"data": [{"id": 1}]},
    ],
)
def test_load_json_supported_shapes(tmp_path, payload):
    path = tmp_path / "records.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert data_audit.load_records(path) == [{"id": 1}]


def test_load_json_rejects_unrecognized_object(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"unexpected": []}', encoding="utf-8")

    with pytest.raises(ValueError, match="must contain a list"):
        data_audit.load_records(path)


def test_load_records_rejects_unsupported_extension(tmp_path):
    path = tmp_path / "orders.txt"
    path.write_text("data", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported file type"):
        data_audit.load_records(path)


def test_transform_nested_customer_and_item_totals():
    result = data_audit.transform(
        {
            "order_id": 7,
            "customer": {"name": "  Ada Lovelace "},
            "status": " COMPLETED ",
            "items": [
                {"quantity": 2, "unit_price": 3.25},
                {"quantity": 1, "price": 4},
            ],
        },
        "json",
    )

    assert result == {
        "order_id": "7",
        "customer_name": "Ada Lovelace",
        "status": "completed",
        "total": 10.5,
        "source": "json",
    }


def test_transform_uses_csv_total_and_customer_name():
    assert data_audit.transform(
        {"id": "C-1", "customer_name": "Jo", "status": "Pending", "amount": "8.5"}, "csv"
    ) == {
        "order_id": "C-1",
        "customer_name": "Jo",
        "status": "pending",
        "total": 8.5,
        "source": "csv",
    }


def test_transform_rejects_non_numeric_total():
    with pytest.raises(ValueError):
        data_audit.transform({"total": "not a number"}, "csv")


def test_main_writes_filtered_records_and_audit_for_explicit_files(tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / "orders.csv"
    csv_path.write_text(
        "order_id,customer_name,status,total\n"
        "1,Ada,completed,5\n"
        "2,Bo,cancelled,7\n",
        encoding="utf-8",
    )
    json_path = tmp_path / "orders.json"
    json_path.write_text(
        json.dumps({"orders": [
            {"id": "3", "customer": {"name": "Cy"}, "status": "completed", "items": [{"quantity": 2, "price": 4}]},
            None,
        ]}),
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["data_audit.py", str(csv_path), str(json_path), "--output-dir", "reports"])
    monkeypatch.setattr(data_audit, "__file__", str(tmp_path / "data_audit.py"))

    data_audit.main()

    output_dir = tmp_path / "reports"
    records = json.loads((output_dir / "filtered_records.json").read_text(encoding="utf-8"))
    summary = json.loads((output_dir / "audit_summary.json").read_text(encoding="utf-8"))
    assert [record["order_id"] for record in records] == ["1", "3"]
    assert summary["records_read"] == 4
    assert summary["records_rejected_as_invalid"] == 1
    assert summary["records_filtered_out_by_status"] == 1
    assert summary["kept_by_source"] == {"csv": 1, "json": 1}
    assert "Kept 2 completed records" in capsys.readouterr().out


def test_main_uses_default_sample_paths(tmp_path, monkeypatch):
    project = tmp_path / "project"
    data = project / "data"
    data.mkdir(parents=True)
    (data / "orders.csv").write_text("order_id,customer_name,status,total\n1,Ada,completed,2\n", encoding="utf-8")
    (data / "orders.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["data_audit.py"])
    monkeypatch.setattr(data_audit, "__file__", str(project / "data_audit.py"))

    data_audit.main()

    assert (project / "output" / "audit_summary.json").exists()

