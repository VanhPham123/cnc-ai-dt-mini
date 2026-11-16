"""Stream one cut at a time; labels never enter feature extraction."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from .common import finite


class Moments:
    def __init__(self):
        self.n = 0
        self.mean = np.zeros(7, dtype=np.float64)
        self.m2 = np.zeros(7, dtype=np.float64)
        self.squares = np.zeros(7, dtype=np.float64)
        self.low = np.full(7, np.inf)
        self.high = np.full(7, -np.inf)

    def add(self, values):
        values = np.asarray(values, dtype=np.float64)
        if values.ndim != 2 or values.shape[1] != 7 or not len(values):
            raise ValueError("Tín hiệu phải có 7 cột số và ít nhất một hàng.")
        finite(values, "Tín hiệu")
        n = len(values)
        mean = values.mean(axis=0)
        delta = mean - self.mean
        total = self.n + n
        self.m2 += ((values - mean) ** 2).sum(axis=0) + delta**2 * self.n * n / total
        self.mean += delta * n / total
        self.squares += (values**2).sum(axis=0)
        self.low = np.minimum(self.low, values.min(axis=0))
        self.high = np.maximum(self.high, values.max(axis=0))
        self.n = total

    def result(self):
        if not self.n:
            raise ValueError("Cut rỗng.")
        rms = np.sqrt(self.squares / self.n)
        output = np.column_stack((
            self.mean, np.sqrt(np.maximum(self.m2 / self.n, 0)), rms,
            self.high, self.low, self.high - self.low,
            np.maximum(np.abs(self.high), np.abs(self.low)) / (rms + 1e-12),
        )).ravel()
        finite(output, "Features")
        result = output.astype(np.float32)
        finite(result, "Float32 features")
        return result


def extract(path, chunksize=50_000):
    moments = Moments()
    # PHM acquisition CSVs have no header; invalid/header/mixed columns fail.
    for chunk in pd.read_csv(path, header=None, dtype=np.float64, chunksize=chunksize):
        moments.add(chunk.to_numpy())
    return moments.result(), moments.n


def windows(values, cut_ids, length=10):
    values, cut_ids = np.asarray(values), np.asarray(cut_ids)
    if values.ndim != 2 or values.shape[1] != 49 or len(values) != len(cut_ids):
        raise ValueError("Features phải có dạng [cut,49].")
    if length < 1 or len(values) < length:
        raise ValueError("Chưa đủ cut để tạo cửa sổ.")
    if not np.all(np.diff(cut_ids) == 1):
        raise ValueError("Cut thiếu, trùng hoặc sai thứ tự; không nối qua khoảng trống.")
    finite(values, "Features")
    return np.stack([values[i-length+1:i+1] for i in range(length-1, len(values))])


def fit_scaler(train_features, train_ids):
    if list(train_ids) != ["c1"]:
        raise ValueError("Chỉ được fit scaler trên C1.")
    scaler = StandardScaler().fit(train_features)
    return {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
            "fitted_cutters": list(train_ids)}


def transform(values, scaler):
    if scaler["fitted_cutters"] != ["c1"]:
        raise ValueError("Scaler không có provenance train-only.")
    mean, scale = np.asarray(scaler["mean"]), np.asarray(scaler["scale"])
    if mean.shape != (49,) or scale.shape != (49,) or np.any(scale <= 0):
        raise ValueError("Scaler không hợp lệ.")
    output = (np.asarray(values) - mean) / scale
    finite(output, "Scaled features")
    return output.astype(np.float32)
