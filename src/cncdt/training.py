"""Standalone deterministic CPU training, atomic checkpoints and causal splits."""
from __future__ import annotations

import os
import random
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import Ridge

from .common import FEATURE_VERSION, SPLIT, fingerprint, now, read_json, sha256, write_json
from .data import load_record, prepared_manifest
from .features import fit_scaler, transform, windows
from .model import WearLSTM, load_checkpoint


def seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)


def atomic_checkpoint(path, state):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    torch.save(state, temporary)
    os.replace(temporary, path)


def rng_state():
    name, state, position, has_gauss, cached = np.random.get_state()
    return {"torch": torch.get_rng_state(), "python": random.getstate(),
            "numpy": [name, state.tolist(), position, has_gauss, cached]}


def restore_rng(state):
    torch.set_rng_state(state["torch"])
    random.setstate(state["python"])
    name, array, position, has_gauss, cached = state["numpy"]
    np.random.set_state((name, np.asarray(array, dtype=np.uint32), position, has_gauss, cached))


def train_trial(train, validation, scaler, candidate, cfg, contract, directory, *,
                epochs, budget_seconds, resume=False, stop_after_epochs=None):
    """Stop/resume at batch boundaries, including an unfinished epoch."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    last, best = directory / "last.pt", directory / "best.pt"
    if last.exists() and not resume:
        raise FileExistsError("Đã có checkpoint; dùng --resume hoặc chọn run directory mới.")
    seed_all(cfg["seed"])
    model = WearLSTM(candidate["hidden"], candidate["fc"], candidate["dropout"])
    optimizer = torch.optim.Adam(model.parameters(), lr=cfg["learning_rate"])
    length = cfg["sequence_length"]
    train_x = torch.from_numpy(windows(transform(train["X"], scaler), train["cut_ids"], length))
    val_x = torch.from_numpy(windows(transform(validation["X"], scaler), validation["cut_ids"], length))
    train_y = torch.tensor(train["y"][length-1:], dtype=torch.float32)
    val_y = torch.tensor(validation["y"][length-1:], dtype=torch.float32)
    contract = {**contract, "candidate": candidate, "epochs_limit": epochs,
                "length": length, "feature_version": FEATURE_VERSION,
                "versions": {"torch": str(torch.__version__), "numpy": str(np.__version__)}}
    progress = {"epoch": 0, "cursor": 0, "permutation": None, "epoch_loss": 0.,
                "seen": 0, "best_val": None, "bad_epochs": 0, "history": [],
                "elapsed_seconds": 0.}
    if resume:
        if not last.exists():
            raise FileNotFoundError("Không có last.pt để resume.")
        saved = load_checkpoint(last)
        if saved["contract"] != contract or saved["scaler"] != scaler:
            raise ValueError("Hash/config/split/scaler/phiên bản đổi; từ chối resume.")
        model.load_state_dict(saved["model"])
        optimizer.load_state_dict(saved["optimizer"])
        progress = saved["progress"]
        restore_rng(saved["rng"])
    already_elapsed = progress["elapsed_seconds"]
    start = time.monotonic()

    def elapsed():
        return already_elapsed + time.monotonic() - start

    def save(path):
        progress["elapsed_seconds"] = elapsed()
        atomic_checkpoint(path, {"contract": contract, "scaler": scaler,
                                 "model": model.state_dict(), "optimizer": optimizer.state_dict(),
                                 "rng": rng_state(), "progress": progress})

    if not resume:
        save(last)
    status = "complete"
    while progress["epoch"] < epochs and progress["bad_epochs"] < cfg["patience"]:
        if stop_after_epochs is not None and progress["epoch"] >= stop_after_epochs:
            status = "preempted"
            save(last)
            break
        if progress["permutation"] is None:
            progress["permutation"] = torch.randperm(len(train_x))
            progress["cursor"] = 0
            progress["epoch_loss"], progress["seen"] = 0., 0
        epoch_start = time.monotonic()
        model.train()
        while progress["cursor"] < len(train_x):
            if elapsed() >= budget_seconds:
                status = "incomplete_time_budget"
                save(last)
                break
            cursor = progress["cursor"]
            ids = progress["permutation"][cursor:cursor+candidate["batch_size"]]
            optimizer.zero_grad(set_to_none=True)
            loss = torch.mean(torch.abs(model(train_x[ids]) - train_y[ids]))
            if not torch.isfinite(loss):
                raise ValueError("Loss không hữu hạn; không lưu như kết quả đạt.")
            loss.backward()
            optimizer.step()
            progress["epoch_loss"] += float(loss.detach()) * len(ids)
            progress["seen"] += len(ids)
            progress["cursor"] += len(ids)
        if status != "complete":
            break
        model.eval()
        with torch.inference_mode():
            val_mae = float(torch.mean(torch.abs(model(val_x) - val_y)))
        if not np.isfinite(val_mae):
            raise ValueError("Validation loss không hữu hạn.")
        progress["epoch"] += 1
        progress["history"].append({"epoch": progress["epoch"],
                                    "train_mae_um": progress["epoch_loss"]/progress["seen"],
                                    "validation_mae_um": val_mae,
                                    "epoch_seconds": time.monotonic()-epoch_start})
        improved = progress["best_val"] is None or val_mae < progress["best_val"]
        if improved:
            progress["best_val"], progress["bad_epochs"] = val_mae, 0
        else:
            progress["bad_epochs"] += 1
        progress["permutation"], progress["cursor"] = None, 0
        save(last)
        if improved:
            save(best)
        write_json(directory / "history.json", progress["history"])
    result = {"status": status, "candidate_id": candidate["id"],
              "epochs_completed": progress["epoch"], "best_validation_mae_um": progress["best_val"],
              "elapsed_seconds": elapsed(), "history": progress["history"],
              "stopped_early": progress["bad_epochs"] >= cfg["patience"]}
    write_json(directory / "status.json", result)
    return result


def train_stage(prepared, run_dir, cfg, *, stage="smoke", resume=False, fixture=False):
    run_dir = Path(run_dir)
    if (run_dir / "selection.json").exists():
        raise FileExistsError("Run đã đóng băng; không huấn luyện lại sau test/selection.")
    manifest = prepared_manifest(prepared, fixture=fixture)
    # Deliberately do not load C6 at any point in training or model selection.
    train = load_record(prepared, "c1", manifest)
    validation = load_record(prepared, "c4", manifest)
    scaler = fit_scaler(train["X"], ["c1"])
    contract = {"dataset_fingerprint": manifest["fingerprint"], "split": SPLIT,
                "config_fingerprint": fingerprint(cfg), "stage": stage, "seed": cfg["seed"],
                "learning_rate": cfg["learning_rate"], "loss": cfg["loss"],
                "patience": cfg["patience"], "dataset_kind": manifest["dataset_kind"]}
    contract["implementation_sha256"] = fingerprint({
        name: sha256(Path(__file__).with_name(name))
        for name in ("training.py", "model.py", "features.py")
    })
    if stage not in ("smoke", "full"):
        raise ValueError("Stage phải là smoke hoặc full.")
    if stage == "full":
        smoke = read_json(run_dir / "smoke_summary.json")
        if smoke["status"] != "complete" or smoke["contract"] != {**contract, "stage": "smoke"}:
            raise ValueError("Cần smoke 2 epoch thành công trên cùng dữ liệu/cấu hình trước.")
    run_dir.mkdir(parents=True, exist_ok=True)
    write_json(run_dir / "scaler.json", scaler)
    candidates = cfg["configs"][:1] if stage == "smoke" else cfg["configs"]
    epochs = 2 if stage == "smoke" else cfg["epochs"]
    began = time.monotonic()
    results = []
    for candidate in candidates:
        directory = run_dir / stage / candidate["id"]
        previous = read_json(directory / "status.json") if (directory / "status.json").exists() else {}
        if resume and previous.get("status") == "complete":
            # Validate the old checkpoint's contract through train_trial rather than blindly reuse.
            checkpoint = load_checkpoint(directory / "last.pt")
            expected = {**contract, "candidate": candidate, "epochs_limit": epochs,
                        "length": cfg["sequence_length"], "feature_version": FEATURE_VERSION,
                        "versions": {"torch": str(torch.__version__), "numpy": str(np.__version__)}}
            if checkpoint["contract"] != expected or checkpoint["scaler"] != scaler:
                raise ValueError("Completed trial không đúng provenance/config để resume.")
            results.append(previous)
            continue
        # Account for time spent in prior sessions of all trials, not only this process.
        spent_previous = sum(
            read_json(path)["elapsed_seconds"] for path in (run_dir / stage).glob("*/status.json")
        ) if (run_dir / stage).exists() else 0.
        prior_candidate = previous.get("elapsed_seconds", 0.)
        total_remaining = cfg["max_total_training_seconds"] - spent_previous
        budget = min(cfg["max_trial_seconds"], prior_candidate + max(0., total_remaining))
        result = train_trial(train, validation, scaler, candidate, cfg, contract, directory,
                             epochs=epochs, budget_seconds=budget,
                             resume=resume and (directory / "last.pt").exists())
        results.append(result)
        if result["status"] != "complete":
            break
    complete = len(results) == len(candidates) and all(x["status"] == "complete" for x in results)
    summary = {"status": "complete" if complete else "incomplete", "contract": contract,
               "dataset_kind": manifest["dataset_kind"], "scientific_result": False,
               "purpose": "technical_smoke_only" if stage == "smoke" else "validation_selection",
               "elapsed_this_process_seconds": time.monotonic()-began, "trials": results,
               "not_run": [x["id"] for x in candidates[len(results):]], "recorded_at": now()}
    if stage == "smoke" and complete:
        per_epoch = np.mean([x["epoch_seconds"] for x in results[0]["history"]])
        summary["projected_max_full_training_seconds"] = float(per_epoch*cfg["epochs"]*len(cfg["configs"]))
        summary["projection_note"] = "Dự toán từ smoke cùng dữ liệu, không phải cam kết; checkpoint từng epoch/budget."
    write_json(run_dir / (stage + "_summary.json"), summary)
    if stage == "full" and complete:
        # Baselines use the same eligible cut endpoints as LSTM (warmup excluded).
        begin = cfg["sequence_length"] - 1
        ridge = Ridge(alpha=1.0).fit(transform(train["X"], scaler)[begin:], train["y"][begin:])
        baseline = {"constant": float(np.mean(train["y"][begin:])),
                    "ridge_coef": ridge.coef_.tolist(), "ridge_intercept": float(ridge.intercept_),
                    "fit_cutters": ["c1"], "eligible_from_cut": cfg["sequence_length"],
                    "ridge_alpha": 1.0}
        write_json(run_dir / "baselines.json", baseline)
        best = min(results, key=lambda x: x["best_validation_mae_um"])
        checkpoint = Path("full") / best["candidate_id"] / "best.pt"
        selection = {"selected_id": best["candidate_id"], "selected_by": "C4 validation MAE only",
                     "checkpoint": checkpoint.as_posix(), "checkpoint_sha256": sha256(run_dir/checkpoint),
                     "baselines_sha256": sha256(run_dir/"baselines.json"),
                     "dataset_fingerprint": manifest["fingerprint"], "dataset_kind": manifest["dataset_kind"],
                     "config_fingerprint": fingerprint(cfg), "frozen_at": now(), "split": SPLIT,
                     "validation_candidates": [{"id": x["candidate_id"], "mae_um": x["best_validation_mae_um"]}
                                               for x in results]}
        # Write once, before C6 is read by the separate evaluation command.
        write_json(run_dir / "selection.json", selection)
    return summary
