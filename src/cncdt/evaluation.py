"""Frozen test evaluation and report artifacts; no parameter/model selection."""
from __future__ import annotations

from pathlib import Path
import time

import numpy as np
import pandas as pd

from .common import fingerprint, finite, now, read_json, sha256, write_json
from .data import load_record, prepared_manifest
from .model import frozen_predictor


def metrics(reference, predicted):
    reference, predicted = np.asarray(reference, dtype=float), np.asarray(predicted, dtype=float)
    if reference.ndim != 1 or reference.shape != predicted.shape or not len(reference):
        raise ValueError("Metrics cần hai vector cùng kích thước, không rỗng.")
    finite(reference, "Reference")
    finite(predicted, "Prediction")
    error = predicted-reference
    return {"n_samples": len(reference), "mae_um": float(np.mean(np.abs(error))),
            "rmse_um": float(np.sqrt(np.mean(error**2))),
            "negative_predictions": int(np.sum(predicted < 0))}


def verified_evaluation(run_dir):
    """Verify frozen inference contract and result bindings without re-opening test."""
    run_dir = Path(run_dir)
    selection = read_json(run_dir/"selection.json")
    fixture = selection["dataset_kind"] == "synthetic_fixture"
    frozen_predictor(run_dir, fixture=fixture)
    directory = run_dir/"evaluation"
    expected = {"selection_sha256": sha256(run_dir/"selection.json"),
                "dataset_fingerprint": selection["dataset_fingerprint"],
                "split": "test", "cutter_id": "c6"}
    if read_json(directory/"intent.json") != expected:
        raise ValueError("Đã mở test cho model/data khác; từ chối dùng kết quả test lại.")
    result = read_json(directory/"metrics.json")
    if (result["dataset_kind"] != selection["dataset_kind"] or
            result.get("dataset_fingerprint") != selection["dataset_fingerprint"] or
            result["scientific_result"] != (not fixture) or
            sha256(directory/"predictions.csv") != result["predictions_sha256"]):
        raise ValueError("Result/predictions artifact không khớp bản đã đóng băng.")
    return result


def evaluate(prepared, run_dir, *, fixture=False):
    run_dir = Path(run_dir)
    manifest = prepared_manifest(prepared, fixture=fixture)
    selection = read_json(run_dir / "selection.json")
    if selection["dataset_fingerprint"] != manifest["fingerprint"]:
        raise ValueError("Test data không cùng fingerprint đã đóng băng.")
    # Load and verify ALL frozen predictors before reading any test reference.
    predictors = {name: frozen_predictor(run_dir, name, fixture=fixture)
                  for name in ("constant", "ridge", "lstm")}
    directory = run_dir / "evaluation"
    directory.mkdir(exist_ok=True)
    intent = {"selection_sha256": sha256(run_dir/"selection.json"),
              "dataset_fingerprint": manifest["fingerprint"], "split": "test", "cutter_id": "c6"}
    if (directory/"intent.json").exists():
        if read_json(directory/"intent.json") != intent:
            raise ValueError("Đã mở test cho model/data khác; từ chối test lại để chọn mô hình.")
        if (directory/"metrics.json").exists():
            return verified_evaluation(run_dir)
    else:
        write_json(directory/"intent.json", intent)
    record = load_record(prepared, "c6", manifest)
    rows, scores = [], {}
    for name, predictor in predictors.items():
        values, durations = [], []
        # Timing excludes warmup, and does not represent real CNC system latency.
        first = record["X"][:predictor.length]
        predictor(first)
        for i in range(predictor.length-1, len(record["X"])):
            start = time.perf_counter()
            value = predictor(record["X"][i-predictor.length+1:i+1])
            durations.append((time.perf_counter()-start)*1000)
            values.append(value)
            rows.append({"cutter_id": "c6", "cut_id": int(record["cut_ids"][i]),
                         "y_true_um": float(record["y"][i]), "y_pred_um": value,
                         "model_id": name, "split": "test",
                         "dataset_kind": manifest["dataset_kind"]})
        scores[name] = {**metrics(record["y"][predictor.length-1:], values),
                        "inference_ms_median": float(np.median(durations)),
                        "inference_ms_p95": float(np.quantile(durations, .95))}
    frame = pd.DataFrame(rows)
    frame.to_csv(directory/"predictions.csv", index=False)
    result = {"dataset_kind": manifest["dataset_kind"], "scientific_result": not fixture,
              "dataset_fingerprint": manifest["fingerprint"],
              "units": "um", "split": "test", "cutter_id": "c6", "models": scores,
              "selected_before_test": selection["selected_id"], "evaluated_at": now(),
              "predictions_sha256": sha256(directory/"predictions.csv"),
              "notice": "Synthetic software test only" if fixture else
                        "PHM mirror data; no equivalence claim to Springer experiments"}
    write_json(directory/"metrics.json", result)
    return result
