#!/usr/bin/env python3
"""Export retrospective epoch-zero versus frozen-LSTM PHM comparison."""
from pathlib import Path
import argparse
import csv
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cncdt.common import sha256, write_json
from cncdt.comparison import build_comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", default="data/derived")
    parser.add_argument("--run-dir", default="artifacts/phm2010")
    parser.add_argument("--output", default="artifacts/comparison")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    directory = Path(args.output)
    if directory.exists() and any(directory.iterdir()) and not args.overwrite:
        parser.error("Output đã có; chọn thư mục mới hoặc dùng --overwrite.")
    payload = build_comparison(args.prepared, args.run_dir)
    directory.mkdir(parents=True, exist_ok=True)
    predictions = directory / "predictions.csv"
    with predictions.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["cut_id", "untrained_um", "trained_um", "reference_um"])
        writer.writeheader()
        writer.writerows(payload["sequence"])
    write_json(directory / "comparison.json", payload)
    write_json(directory / "metrics.json", {key: payload[key] for key in
               ("scope", "notice", "binding", "metrics", "metrics_scope", "scientific_result")})
    write_json(directory / "checksums.json", {name: sha256(directory / name) for name in
               ("comparison.json", "predictions.csv", "metrics.json")})
    print(f"Đã xuất minh họa hồi cứu vào {directory}; không huấn luyện/chọn lại mô hình.")
    print(payload["metrics"])


if __name__ == "__main__":
    main()
