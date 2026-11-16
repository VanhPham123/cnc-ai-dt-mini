"""Commands for independently reproducible pipeline stages."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
import zipfile
from urllib.request import Request, urlopen

import pandas as pd

from .common import config, now, read_json, sha256, write_json
from .data import (UA, discover, download, import_bundle, load_record, prepare,
                   prepared_manifest)
from .evaluation import evaluate, metrics
from .model import frozen_predictor
from .report import export_bundle, render_report
from .training import fit_baselines, train_stage
from .twin import ToolTwin, replay_events


def acquire(args):
    sources = read_json(args.sources)
    report = {"checked_at": now(), "status": "started", "source_kind": "user_authorized_mirror",
              "original_publisher": "PHM Society", **sources}
    try:
        report["official_source"] = discover()
        with urlopen(Request(sources["mirror_metadata_raw"], headers={"User-Agent": UA}), timeout=40) as response:
            metadata = response.read()
        if (sources["mirror_url"] not in metadata.decode() or
                sources["mirror_md5"] not in metadata.decode()):
            raise ValueError("URL/checksum không khớp metadata mirror hiện tại.")
        report["mirror_metadata_sha256"] = hashlib.sha256(metadata).hexdigest()
        write_json(args.source_report, report)
        archive = Path(args.data_root)/"archives/PHM10_train.zip"
        digest = download(sources["mirror_url"], archive, expected_md5=sources["mirror_md5"],
                          expected_size=sources["expected_bytes"])
        provenance = import_bundle(archive, args.data_root, sources["mirror_url"],
                                   expected_md5=sources["mirror_md5"],
                                   expected_size=sources["expected_bytes"])
        report.update(status="downloaded_and_extracted", archive_sha256=digest,
                      records={key: value["archive_files_for_record"]
                               for key, value in provenance["records"].items()},
                      summary="Đã tải mirror được người dùng cho phép; MD5/ZIP đã kiểm tra, SHA256 tự tính. Cần chạy prepare để audit schema và features.")
        return report
    except Exception as error:
        report.update(status="blocked", error=f"{type(error).__name__}: {error}",
                      summary="Nguồn PHM gốc công bố link CDN đang trả HTML đỗ tên miền. Mirror được người dùng cho phép chưa tải/kiểm tra thành công: " + str(error))
        raise
    finally:
        write_json(args.source_report, report)


def replay(prepared, run_dir, cutter, output):
    manifest = prepared_manifest(prepared)
    if cutter == "c6" and not (Path(run_dir)/"evaluation/metrics.json").exists():
        raise ValueError("Chỉ replay test C6 sau bước đánh giá cuối đã đóng băng.")
    selection = read_json(Path(run_dir)/"selection.json")
    if selection["dataset_fingerprint"] != manifest["fingerprint"]:
        raise ValueError("Model và dữ liệu không cùng fingerprint.")
    predictor = frozen_predictor(run_dir)
    record = load_record(prepared, cutter, manifest)
    twin = ToolTwin(predictor, cutter, Path(run_dir)/"replay_logs")
    rows = []
    for i, event in enumerate(replay_events(record, cutter, manifest["fingerprint"])):
        state = twin.process(event)
        rows.append({**asdict(state), "reference_wear_um": float(record["y"][i]),
                     "run_id": twin.run_id})
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(output, index=False)
    eligible = frame.dropna(subset=["estimated_wear_um"])
    scores = metrics(eligible.reference_wear_um, eligible.estimated_wear_um)
    write_json(output.with_suffix(".metrics.json"), scores)
    return {"output": str(output), "run_id": twin.run_id, **scores}


def parser():
    root = argparse.ArgumentParser(description="CNC AI-enhanced DT: chỉ recorded data replay, không điều khiển CNC.")
    sub = root.add_subparsers(dest="command", required=True)
    source = sub.add_parser("source", help="Đọc link và metadata nguồn PHM chính thức.")
    source.add_argument("--output", default="reports/source_discovery.json")
    get = sub.add_parser("download", help="Tải mirror được cho phép, kiểm MD5/SHA256/ZIP rồi giải nén.")
    get.add_argument("--sources", default="configs/sources.json")
    get.add_argument("--data-root", default="data")
    get.add_argument("--source-report", default="reports/source_access.json")
    imp = sub.add_parser("import", help="Kiểm tra và nhận bundle mirror đã tải thủ công.")
    imp.add_argument("--archive", required=True)
    imp.add_argument("--sources", default="configs/sources.json")
    imp.add_argument("--data-root", default="data")
    prep = sub.add_parser("prepare", help="Audit raw CSV và trích 49 features/cut theo streaming.")
    prep.add_argument("--raw-root", default="data/raw")
    prep.add_argument("--provenance", default="data/provenance.json")
    prep.add_argument("--output", default="data/derived")
    for name in ("baseline", "smoke", "train", "evaluate", "replay"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--prepared", default="data/derived")
        cmd.add_argument("--run-dir", default="artifacts/phm2010")
        if name in ("baseline", "smoke", "train"):
            cmd.add_argument("--config", default="configs/mini.json")
            cmd.add_argument("--resume", action="store_true")
        if name == "replay":
            cmd.add_argument("--cutter", choices=["c1", "c4", "c6"], default="c6")
            cmd.add_argument("--output", default="artifacts/phm2010/replay.csv")
    report = sub.add_parser("report")
    report.add_argument("--run-dir", default="artifacts/phm2010")
    report.add_argument("--output", default="reports/index.html")
    export = sub.add_parser("export")
    export.add_argument("--run-dir", default="artifacts/phm2010")
    export.add_argument("--prepared", default="data/derived")
    export.add_argument("--output", default="artifacts/cnc-deliverable.zip")
    return root


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "source":
            result = discover()
            write_json(args.output, result)
        elif args.command == "download":
            result = acquire(args)
        elif args.command == "import":
            sources = read_json(args.sources)
            result = import_bundle(args.archive, args.data_root, sources["mirror_url"],
                                   expected_md5=sources["mirror_md5"],
                                   expected_size=sources["expected_bytes"])
        elif args.command == "prepare":
            result = prepare(args.raw_root, args.provenance, args.output)
        elif args.command == "baseline":
            result = fit_baselines(args.prepared, args.run_dir, config(args.config))
        elif args.command in ("smoke", "train"):
            result = train_stage(args.prepared, args.run_dir, config(args.config),
                                 stage="smoke" if args.command == "smoke" else "full",
                                 resume=args.resume)
        elif args.command == "evaluate":
            result = evaluate(args.prepared, args.run_dir)
        elif args.command == "replay":
            result = replay(args.prepared, args.run_dir, args.cutter, args.output)
        elif args.command == "report":
            result = {"html": str(render_report(args.output, args.run_dir))}
        else:
            result = export_bundle(args.output, args.run_dir, args.prepared)
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        if isinstance(result, dict) and result.get("status") == "incomplete":
            return 3
        return 0
    except (ValueError, FileNotFoundError, FileExistsError, OSError, KeyError,
            zipfile.BadZipFile, RuntimeError) as error:
        print(f"CHƯA HOÀN THÀNH: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
