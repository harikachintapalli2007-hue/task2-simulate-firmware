#!/usr/bin/env python3
"""Synthetic sensor-monitor firmware simulator."""
import argparse
import csv
from datetime import datetime
from pathlib import Path

REQUIRED = ["sample_id", "timestamp", "sensor", "value", "threshold", "status"]
ALLOWED_STATUS = {"open", "pending", "closed"}

def simulate_row(row):
    # Missing required fields are errors; do not silently replace missing values.
    missing = [key for key in REQUIRED if row.get(key) in (None, "")]
    if missing:
        raise ValueError("missing required field(s): " + ", ".join(missing))
    try:
        value = float(row["value"])
        threshold = float(row["threshold"])
    except (TypeError, ValueError):
        raise ValueError("value and threshold must be numeric")
    if value < 0 or threshold < 0:
        raise ValueError("value and threshold must be non-negative")
    if row["status"] not in ALLOWED_STATUS:
        raise ValueError("status must be open, pending, or closed")
    # Validate ISO timestamp, including the Z suffix used by the practice data.
    datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))

    state = "ALERT" if value > threshold else "NORMAL"
    result = dict(row)
    result["simulated_read"] = f"{value:g}"
    result["threshold_state"] = state
    result["threshold_message"] = (
        "Reading exceeds threshold" if state == "ALERT"
        else "Reading is within threshold"
    )
    return result

def run(input_path, output_path):
    input_path, output_path = Path(input_path), Path(output_path)
    with input_path.open(newline="", encoding="utf-8") as src:
        reader = csv.DictReader(src)
        if reader.fieldnames is None or any(k not in reader.fieldnames for k in REQUIRED):
            raise ValueError("input CSV header is missing required columns")
        rows = list(reader)

    if not rows:
        print("NO DATA: input file contains zero records; output was not generated.")
        return 0

    output_rows = []
    errors = []
    for line_number, row in enumerate(rows, start=2):
        try:
            output_rows.append(simulate_row(row))
        except ValueError as exc:
            errors.append(f"line {line_number}: {exc}")

    if errors:
        for error in errors:
            print("ERROR:", error)
        return 2

    out_fields = REQUIRED + ["simulated_read", "threshold_state", "threshold_message"]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as dst:
        writer = csv.DictWriter(dst, fieldnames=out_fields)
        writer.writeheader()
        writer.writerows(output_rows)
    alerts = sum(r["threshold_state"] == "ALERT" for r in output_rows)
    print(f"SUCCESS: processed {len(output_rows)} records; ALERT={alerts}; NORMAL={len(output_rows)-alerts}")
    print(f"Output: {output_path}")
    return 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulate sensor reads and threshold states.")
    parser.add_argument("--input", default="input/practice-data.csv")
    parser.add_argument("--output", default="output/sensor-simulation-output.csv")
    args = parser.parse_args()
    raise SystemExit(run(args.input, args.output))
