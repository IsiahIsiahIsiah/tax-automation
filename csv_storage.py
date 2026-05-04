"""Store parsed payslip data to CSV with deduplication."""

import csv
from pathlib import Path

FIELDNAMES = [
    "pay_period_start",
    "pay_period_end",
    "payment_date",
    "employee_name",
    "employer_name",
    "gross_earnings",
    "tax_withheld",
    "superannuation",
    "net_pay",
    "hours_worked",
    "overtime_hours",
    "source_file",
]

DEFAULT_CSV_PATH = Path(__file__).parent / "payslip_data.csv"


def load_existing_records(csv_path: Path = DEFAULT_CSV_PATH) -> list[dict]:
    """Load existing records from CSV."""
    if not csv_path.exists():
        return []
    with open(csv_path, newline="") as f:
        return list(csv.DictReader(f))


def get_existing_source_files(csv_path: Path = DEFAULT_CSV_PATH) -> set[str]:
    """Get set of source filenames already in the CSV (for dedup)."""
    records = load_existing_records(csv_path)
    return {r.get("source_file", "") for r in records}


def save_records(records: list[dict], csv_path: Path = DEFAULT_CSV_PATH):
    """Write all records to CSV (overwrites)."""
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for row in records:
            writer.writerow({k: row.get(k, "") for k in FIELDNAMES})


def append_record(record: dict, csv_path: Path = DEFAULT_CSV_PATH):
    """Append a single record to CSV, creating the file with headers if needed."""
    file_exists = csv_path.exists()
    with open(csv_path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
        writer.writerow({k: record.get(k, "") for k in FIELDNAMES})
