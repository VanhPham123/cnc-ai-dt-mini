"""Retrospective educational comparison, separate from frozen test evaluation.

An epoch-zero network uses precisely the frozen C1-fitted preprocessing. Neither
the selected architecture nor its checkpoint is changed after opening C6.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from .common import CHANNELS, PHM_SOURCE, fingerprint, read_json, sha256
from .data import load_record, prepared_manifest
from .evaluation import metrics, verified_evaluation
from .features import transform, windows
from .model import WearLSTM, load_checkpoint


def _weight_hash(model):
    digest = hashlib.sha256()
    for name, tensor in model.state_dict().items():
        digest.update(name.encode())
        digest.update(tensor.detach().cpu().numpy().tobytes())
    return digest.hexdigest()


def build_comparison(prepared, run_dir, fixture=False):
    """Return portable scalar data; never train, select, or overwrite test results.

    The existing test result must already exist and pass its hash bindings. Only
    epoch-zero predictions are newly calculated. References are used afterwards
    for error calculation, never as a network input.
    """
    run_dir = Path(run_dir)
    manifest = prepared_manifest(prepared, fixture=fixture)
    selection = read_json(run_dir / "selection.json")
    # Verification instantiates the frozen architecture before loading weights;
    # isolate that initialization as well as the epoch-zero network below.
    with torch.random.fork_rng(devices=[]):
        frozen_scores = verified_evaluation(run_dir)
    if selection["dataset_fingerprint"] != manifest["fingerprint"]:
        raise ValueError("So sánh không cùng dữ liệu với checkpoint đã đóng băng.")
    checkpoint_path = (run_dir / selection["checkpoint"]).resolve()
    checkpoint_path.relative_to(run_dir.resolve())
    checkpoint = load_checkpoint(checkpoint_path)
    contract = checkpoint["contract"]
    if contract["seed"] != 42 or checkpoint["scaler"]["fitted_cutters"] != ["c1"]:
        raise ValueError("Cần đúng seed 42 và scaler đã fit trên C1, không fit lại.")
    candidate = contract["candidate"]
    length = contract["length"]
    record = load_record(prepared, "c6", manifest)
    # Random-state isolation avoids changing any caller's RNG continuation.
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(contract["seed"])
        untrained = WearLSTM(candidate["hidden"], candidate["fc"], candidate["dropout"])
        untrained.eval()
        initial_sha = _weight_hash(untrained)
        features = windows(transform(record["X"], checkpoint["scaler"]), record["cut_ids"], length)
        with torch.inference_mode():
            epoch_zero = untrained(torch.from_numpy(features)).numpy().astype(float)
    # The selected model's test outputs remain the verified, already published
    # outputs. No model fitting, new test selection or trained-test rescoring.
    frame = pd.read_csv(run_dir / "evaluation/predictions.csv")
    trained = frame[frame.model_id == "lstm"].sort_values("cut_id")
    endpoint_ids = record["cut_ids"][length-1:]
    if (trained.cut_id.duplicated().any()
            or not np.array_equal(trained.cut_id.to_numpy(), endpoint_ids)
            or not np.allclose(trained.y_true_um, record["y"][length-1:], rtol=0, atol=1e-9)):
        raise ValueError("Các cut/nhãn đã lưu không khớp dữ liệu so sánh.")
    trained_values = dict(zip(trained.cut_id.astype(int), trained.y_pred_um.astype(float)))
    untrained_values = dict(zip(endpoint_ids.astype(int), epoch_zero))
    sequence = [{"cut_id": int(cut), "untrained_um": untrained_values.get(int(cut)),
                 "trained_um": trained_values.get(int(cut)), "reference_um": float(record["y"][i])}
                for i, cut in enumerate(record["cut_ids"])]
    scores = {"untrained": metrics(record["y"][length-1:], epoch_zero),
              "trained": {key: frozen_scores["models"]["lstm"][key]
                          for key in ("n_samples", "mae_um", "rmse_um", "negative_predictions")},
              "ridge": {key: frozen_scores["models"]["ridge"][key]
                        for key in ("n_samples", "mae_um", "rmse_um", "negative_predictions")}}
    kinds = {record.get("source_kind", manifest["dataset_kind"])
             for record in manifest["records"].values()}
    sources = sorted({record["source_url"] for record in manifest["records"].values()})
    archives = sorted({record["archive_sha256"] for record in manifest["records"].values()})
    dataset_info = {
        "name": manifest["dataset_kind"], "sample_rate_hz": manifest["sample_rate_hz"],
        "channels": [{"name": channel, "unit": "N" if i < 3 else "g" if i < 6 else "V"}
                     for i, channel in enumerate(CHANNELS)],
        "records": [{"cutter_id": cutter, "role": role,
                     "n_cuts": manifest["records"][cutter]["n_cuts"],
                     "n_rows": manifest["records"][cutter]["n_rows"]}
                    for role, cutters in manifest["split"].items() for cutter in cutters],
        "feature_count": 49, "window_cuts": length, "target_unit": "µm",
        "target": "Trung bình nhãn mòn ba lưỡi dao của cùng cut; chỉ dùng làm mục tiêu/tham chiếu.",
        "feature_explanation": "7 thống kê mỗi kênh × 7 kênh = 49 đặc trưng; cửa sổ 10 cut liên tiếp, không dùng cut tương lai.",
        "scaler": "StandardScaler đã fit trên C1; giữ nguyên cho cả hai trạng thái.",
        "source_kind": ", ".join(sorted(kinds)), "source_urls": sources,
        "archive_sha256": archives, "original_publisher": PHM_SOURCE,
        "checksum_notice": "Checksum xác định bản mirror đã dùng; không chứng minh trùng archive gốc PHM Society.",
    }
    paper_aj = read_json(Path(__file__).resolve().parents[2] / "configs/paper_aj.json")
    return {
        "scope": "retrospective_illustration_already_opened_c6",
        "label": "Minh họa hồi cứu: cùng dữ liệu PHM C6, LSTM epoch 0 và checkpoint đã huấn luyện",
        "scientific_result": False, "dataset_kind": manifest["dataset_kind"],
        "fixture_notice": "SYNTHETIC SOFTWARE FIXTURE — không phải số liệu thí nghiệm" if fixture else None,
        "notice": "C6 đã được đánh giá trước khi bổ sung minh họa này. Đây không phải lần test độc lập mới và không được dùng để chọn mô hình hoặc điều chỉnh tham số.",
        "untrained_label": "Chưa huấn luyện trọng số (epoch 0, seed 42); tiền xử lý đã cố định từ C1",
        "trained_label": f"Sau huấn luyện C1, chọn trên C4: {selection['selected_id']}",
        "training_rule": "C1 để huấn luyện; C4 chọn cấu hình; C6 chỉ đối chiếu sau đóng băng. Không huấn luyện bằng tập test.",
        "epoch_zero_clarification": "Epoch 0 không có nghĩa hệ thống chưa đọc dữ liệu: scaler C1 và kiến trúc đã chọn được giữ cố định để chỉ minh họa tác động của trọng số học được.",
        "binding": {"dataset_fingerprint": manifest["fingerprint"],
                    "selection_sha256": sha256(run_dir / "selection.json"),
                    "checkpoint_sha256": selection["checkpoint_sha256"],
                    "original_predictions_sha256": frozen_scores["predictions_sha256"],
                    "scaler_fingerprint": fingerprint(checkpoint["scaler"]),
                    "initial_weights_sha256": initial_sha, "seed": contract["seed"],
                    "candidate": candidate, "trained_best_epoch": checkpoint["best_epoch"]},
        "dataset_info": dataset_info, "paper_aj": paper_aj, "sequence": sequence,
        "metrics": scores, "metrics_scope": f"Toàn C6: cut {length}–{int(record['cut_ids'][-1])}, {len(epoch_zero)} dự đoán; không gồm {length-1} cut khởi động.",
        "conclusion": "Trọng số học được không đảm bảo tổng quát tốt. Hãy đối chiếu thêm Ridge đã đóng băng; không chọn lại mô hình bằng C6.",
    }
