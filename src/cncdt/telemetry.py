"""Measured force telemetry for visualization; never an input label adapter."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .common import finite, sha256
from .data import SIGNAL, load_record, prepared_manifest


def empty_scene(note="Chưa có dữ liệu PHM đã audit. Không tự tạo lực hoặc độ mòn."):
    return {"mode": "no_data", "cutter_id": None, "cut_id": None,
            "force_summary": {}, "waveform": [], "sample_rate_hz": 50000,
            "estimated_wear_um": None, "reference_wear_um": None,
            "source_note": note}


def force_snapshot(prepared, raw_root, cutter_id, cut_id, *, fixture=False, max_points=1200):
    """Sample real rows for plotting; full-cut means/RMS/min/max use every row.

    Fxy is derived from each sample's Fx/Fy, not from the vector of channel means.
    sample_index is within this cut, never a fabricated inter-cut machine timeline.
    """
    if max_points < 2:
        raise ValueError("Cần ít nhất 2 điểm đồ thị.")
    manifest = prepared_manifest(prepared, fixture=fixture)
    record = load_record(prepared, cutter_id, manifest)
    positions = np.flatnonzero(record["cut_ids"] == cut_id)
    if len(positions) != 1:
        raise ValueError("cut_id không duy nhất hoặc không có trong record.")
    row = int(positions[0])
    vector = record["X"][row]
    summary = {
        name: {"mean": float(vector[i*7]), "std": float(vector[i*7+1]), "rms": float(vector[i*7+2]),
               "min": float(vector[i*7+4]), "max": float(vector[i*7+3]),
               "p2p": float(vector[i*7+5]), "crest_abs": float(vector[i*7+6])}
        for i, name in enumerate(("Fx_N", "Fy_N", "Fz_N"))
    }
    payload = {"mode": manifest["dataset_kind"], "cutter_id": cutter_id, "cut_id": int(cut_id),
               "force_summary": summary, "waveform": [], "sample_rate_hz": 50000,
               "estimated_wear_um": None, "reference_wear_um": None,
               "source_note": "Lực từ PHM đã audit; thông số là thống kê toàn cut. Chuyển động 3D chỉ minh họa.",
               "dataset_fingerprint": manifest["fingerprint"]}
    raw_root = Path(raw_root).resolve()
    candidates = []
    for relative, expected in manifest["records"][cutter_id]["signal_sha256"].items():
        match = SIGNAL.fullmatch(Path(relative).name)
        if match and "c"+match[1] == cutter_id and int(match[2]) == cut_id:
            candidates.append((relative, expected))
    if len(candidates) != 1:
        raise ValueError("Không tìm thấy tín hiệu raw duy nhất trong provenance.")
    relative, expected = candidates[0]
    path = (raw_root/relative).resolve()
    path.relative_to(raw_root)
    if not path.exists():
        payload["source_note"] += " Raw chưa có ở phiên này: chỉ hiển thị thống kê đã cache, không có waveform."
        return payload
    if sha256(path) != expected:
        raise ValueError("Hash raw đã đổi; không hiển thị như tín hiệu đã audit.")
    with np.load(Path(prepared)/(cutter_id+".npz"), allow_pickle=False) as cache:
        n_rows = int(cache["rows"][row])
    payload["n_samples"] = n_rows
    indices = np.unique(np.linspace(0, n_rows-1, min(max_points, n_rows), dtype=int))
    offset, count = 0, 0
    fxy_sum, fxy_squares, fxy_min, fxy_max = 0., 0., np.inf, -np.inf
    waveform = []
    for chunk in pd.read_csv(path, header=None, dtype=np.float64, chunksize=50_000):
        values = chunk.to_numpy()
        if values.ndim != 2 or values.shape[1] != 7:
            raise ValueError("Raw không còn đúng 7 cột.")
        finite(values, "Raw telemetry")
        fxy = np.hypot(values[:, 0], values[:, 1])
        fxy_sum += float(fxy.sum())
        fxy_squares += float((fxy**2).sum())
        fxy_min, fxy_max = min(fxy_min, float(fxy.min())), max(fxy_max, float(fxy.max()))
        selected = indices[(indices >= offset) & (indices < offset+len(values))]
        for index in selected:
            value = values[int(index)-offset]
            waveform.append({"sample_index": int(index), "Fx_N": float(value[0]),
                             "Fy_N": float(value[1]), "Fz_N": float(value[2]),
                             "Fxy_N": float(np.hypot(value[0], value[1]))})
        count += len(values)
        offset += len(values)
    if count != n_rows or len(waveform) != len(indices):
        raise ValueError("Số mẫu raw khác cache đã audit.")
    payload["force_summary"]["Fxy_N"] = {"mean": fxy_sum/count, "rms": float(np.sqrt(fxy_squares/count)),
                                        "min": fxy_min, "max": fxy_max,
                                        "std": float(np.sqrt(max(fxy_squares/count-(fxy_sum/count)**2,0))),
                                        "p2p": fxy_max-fxy_min,
                                        "crest_abs": fxy_max/(np.sqrt(fxy_squares/count)+1e-12)}
    payload["waveform"] = waveform
    payload["raw_sha256"] = expected
    payload["n_raw_samples"] = count
    payload["source_note"] += " Đồ thị lấy mẫu thưa từ hàng thật; Fxy=√(Fx²+Fy²), là đại lượng tính toán."
    return payload
