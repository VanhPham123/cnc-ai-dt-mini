"""AI predictors accept features only, never measured wear."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from torch import nn

from .common import finite, implementation_fingerprint, read_json, sha256
from .features import transform


class WearLSTM(nn.Module):
    def __init__(self, hidden=32, fc=16, dropout=0.1):
        super().__init__()
        self.lstm = nn.LSTM(49, hidden, num_layers=1, batch_first=True)
        self.head = nn.Sequential(nn.Linear(hidden, fc), nn.ReLU(),
                                  nn.Dropout(dropout), nn.Linear(fc, 1))

    def forward(self, features):
        # No hidden-state reuse between overlapping windows.
        sequence, _ = self.lstm(features)
        return self.head(sequence[:, -1]).squeeze(-1)


def load_checkpoint(path):
    # No arbitrary pickle classes, even for downloaded/exported checkpoints.
    return torch.load(path, map_location="cpu", weights_only=True)


class Predictor:
    def __init__(self, model, scaler, length, model_id, baseline=None):
        self.model, self.scaler, self.length = model, scaler, length
        self.model_id, self.baseline = model_id, baseline
        if model is not None:
            model.eval()

    def __call__(self, feature_window):
        window = np.asarray(feature_window, dtype=np.float32)
        if window.shape != (self.length, 49):
            raise ValueError("Predictor chỉ nhận cửa sổ causal [L,49] features.")
        finite(window, "Predictor input")
        scaled = transform(window, self.scaler)
        if self.baseline is not None:
            if self.model_id == "constant":
                return float(self.baseline["constant"])
            return float(scaled[-1] @ np.asarray(self.baseline["ridge_coef"])
                         + self.baseline["ridge_intercept"])
        with torch.inference_mode():
            return float(self.model(torch.from_numpy(scaled[None]))[0])


def frozen_predictor(run_dir, model_id="lstm", *, fixture=False):
    torch.set_num_threads(2)
    run_dir = Path(run_dir)
    selection = read_json(run_dir / "selection.json")
    kind = "synthetic_fixture" if fixture else "PHM2010"
    if selection["dataset_kind"] != kind:
        raise ValueError("Không dùng mô hình fixture như mô hình PHM.")
    if sha256(run_dir / "baselines.json") != selection["baselines_sha256"]:
        raise ValueError("Baseline artifact đã đổi.")
    path = (run_dir / selection["checkpoint"]).resolve()
    path.relative_to(run_dir.resolve())
    if sha256(path) != selection["checkpoint_sha256"]:
        raise ValueError("Checkpoint khác bản đã đóng băng trước test.")
    checkpoint = load_checkpoint(path)
    if checkpoint["contract"].get("implementation_sha256") != implementation_fingerprint():
        raise ValueError("Mã inference/training đã đổi sau đóng băng; từ chối dùng model/cache cũ.")
    if checkpoint["contract"].get("versions") != {"torch": str(torch.__version__), "numpy": str(np.__version__)}:
        raise ValueError("Phiên bản thư viện khác checkpoint đã đóng băng.")
    if checkpoint["contract"]["dataset_fingerprint"] != selection["dataset_fingerprint"]:
        raise ValueError("Checkpoint không cùng dữ liệu đã đóng băng.")
    if model_id not in ("lstm", "constant", "ridge"):
        raise ValueError("Model không được hỗ trợ.")
    if model_id == "lstm":
        candidate = checkpoint["contract"]["candidate"]
        model = WearLSTM(candidate["hidden"], candidate["fc"], candidate["dropout"])
        model.load_state_dict(checkpoint["model"])
        baseline = None
    else:
        model, baseline = None, read_json(run_dir / "baselines.json")
    return Predictor(model, checkpoint["scaler"], checkpoint["contract"]["length"],
                     selection["selected_id"] if model_id == "lstm" else model_id, baseline)
