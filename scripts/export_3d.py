#!/usr/bin/env python3
"""Portable CNC replay from frozen C6 results and audited statistics, never raw rows."""
from pathlib import Path
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from cncdt.common import now, read_json, sha256, write_json
from cncdt.data import prepared_manifest, load_record
from cncdt.evaluation import verified_evaluation
from cncdt.scene import scene_html
from cncdt.comparison import build_comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", default="data/derived")
    parser.add_argument("--run-dir", default="artifacts/phm2010")
    parser.add_argument("--model", choices=["lstm", "ridge", "constant"], default="lstm")
    parser.add_argument("--output", default="artifacts/cnc3d-offline.html")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    output = Path(args.output)
    if output.exists() and not args.overwrite:
        parser.error("Output đã có; chọn tên mới hoặc --overwrite để tạo lại có chủ ý.")
    manifest = prepared_manifest(args.prepared)
    selection = read_json(Path(args.run_dir)/"selection.json")
    result = verified_evaluation(args.run_dir)  # verifies hashes, never re-opens/re-scores test
    if result["dataset_fingerprint"] != manifest["fingerprint"]:
        raise ValueError("Cache và thí nghiệm không cùng fingerprint.")
    record = load_record(args.prepared, "c6", manifest)
    frame = pd.read_csv(Path(args.run_dir)/"evaluation/predictions.csv")
    rows = frame[frame.model_id == args.model]
    if rows.cut_id.duplicated().any():
        raise ValueError("Predictions có cut_id trùng.")
    predictions = rows.set_index("cut_id").y_pred_um.to_dict()
    with np.load(Path(args.prepared)/"c6.npz", allow_pickle=False) as cache:
        sample_counts = cache["rows"]
    sequence = []
    for i, cut in enumerate(record["cut_ids"]):
        vector = record["X"][i]
        force = {
            name: {"mean": float(vector[j*7]), "std": float(vector[j*7+1]), "rms": float(vector[j*7+2]),
                   "min": float(vector[j*7+4]), "max": float(vector[j*7+3]),
                   "p2p": float(vector[j*7+5]), "crest_abs": float(vector[j*7+6])}
            for j, name in enumerate(("Fx_N", "Fy_N", "Fz_N"))
        }
        # This identity is valid for RMS, not for mean/min/max of the resultant.
        force["Fxy_N"] = {"mean": None, "min": None, "max": None,
                         "rms": float(np.hypot(float(vector[2]), float(vector[9])))}
        sequence.append({"cut_id": int(cut), "n_samples": int(sample_counts[i]), "force_summary": force,
                         "estimated_wear_um": predictions.get(int(cut)),
                         "reference_wear_um": float(record["y"][i])})
    payload = {"mode": "PHM2010", "cutter_id": "c6", "cut_id": 1,
               "n_samples": int(sample_counts[0]),
               **{key: sequence[0][key] for key in
                  ("force_summary", "estimated_wear_um", "reference_wear_um")},
               "sample_rate_hz": 50000, "waveform": [], "cut_sequence": sequence,
               "source_note": f"PHM Society 2010 qua mirror đã kiểm checksum. Bộ {args.model}, LSTM được chọn "
                   f"trên C4: {selection['selected_id']}. HTML phát kết quả checkpoint đã đóng băng, không huấn luyện. "
                   "Lực là thống kê toàn cut; RMS(Fxy)=√(RMS(Fx)²+RMS(Fy)²); mean/min/max Fxy chưa có sẽ hiện —. "
                   "Không có raw waveform trong HTML; hình học/chuyển động chỉ minh họa, không quỹ đạo máy thật."}
    payload["training_comparison"] = build_comparison(args.prepared, args.run_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name+".partial")
    temporary.write_text(scene_html(payload))
    os.replace(temporary, output)
    info = {"created_at": now(), "html": str(output), "bytes": output.stat().st_size,
            "sha256": sha256(output), "cut_count": len(sequence), "model": args.model,
            "n_predictions": len(predictions), "dataset_fingerprint": manifest["fingerprint"],
            "checkpoint_sha256": selection["checkpoint_sha256"],
            "contains_raw_waveform": False, "illustrative_geometry_and_motion": True,
            "offline_no_network_dependencies": True}
    write_json(output.with_suffix(".manifest.json"), info)
    print(json.dumps(info, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
