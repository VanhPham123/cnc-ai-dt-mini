"""Offline CNC scene: illustrative geometry, measured signals supplied separately."""
from __future__ import annotations

import base64
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHANNELS = ("Fx_N", "Fy_N", "Fz_N", "Fxy_N")


def _number(value, name):
    if value is None:
        return None
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name}: cần số hữu hạn hoặc None.")
    return value


def _summary(summary):
    summary = summary or {}
    return {channel: {key: _number((summary.get(channel) or {}).get(key), f"{channel}.{key}")
                      for key in ("mean", "rms", "min", "max", "std", "p2p", "crest_abs")}
            for channel in CHANNELS}


def _sample_count(value):
    value = _number(value, "n_samples")
    if value is not None and (value < 1 or value != int(value)):
        raise ValueError("n_samples phải nguyên dương hoặc None.")
    return value


def scene_html(payload: dict | None = None) -> str:
    """Return a self-contained HTML document for Streamlit or offline download.

    This function never derives signal values, wear, or physical motion from
    unrelated fields. Empty payloads render the geometry with absent values.
    """
    payload = payload or {}
    mode = payload.get("mode", "no_data")
    if mode not in {"no_data", "PHM2010", "synthetic_fixture"}:
        raise ValueError("Chế độ scene không được hỗ trợ.")
    waveform = payload.get("waveform") or []
    if not isinstance(waveform, list) or len(waveform) > 2000:
        raise ValueError("Scene nhận tối đa 2000 mẫu preview, không phải toàn bộ raw.")
    normalized = []
    previous = -1
    for row in waveform:
        index = _number(row.get("sample_index"), "sample_index")
        if index is None or index < 0 or index != int(index) or index <= previous:
            raise ValueError("sample_index phải là số nguyên tăng dần, không âm.")
        previous = index
        normalized.append({"sample_index": int(index), **{
            channel: _number(row.get(channel), channel) for channel in CHANNELS
        }})
    values = _summary(payload.get("force_summary"))
    raw_sequence = payload.get("cut_sequence") or []
    if not isinstance(raw_sequence, list) or len(raw_sequence) > 500:
        raise ValueError("Bản phát lại offline nhận tối đa 500 cut đã tính trước.")
    sequence, previous_cut = [], 0
    for row in raw_sequence:
        cut_id = _number(row.get("cut_id"), "cut_sequence.cut_id")
        if cut_id is None or cut_id != int(cut_id) or cut_id <= previous_cut:
            raise ValueError("cut_sequence.cut_id phải nguyên dương, duy nhất và tăng dần.")
        previous_cut = cut_id
        sequence.append({"cut_id": int(cut_id), "force_summary": _summary(row.get("force_summary")),
                         "n_samples": _sample_count(row.get("n_samples")),
                         "estimated_wear_um": _number(row.get("estimated_wear_um"), "estimated_wear_um"),
                         "reference_wear_um": _number(row.get("reference_wear_um"), "reference_wear_um")})
    clean = {"mode": mode, "cutter_id": str(payload.get("cutter_id") or "—")[:100],
             "cut_id": _number(payload.get("cut_id"), "cut_id"),
             "n_samples": _sample_count(payload.get("n_samples",payload.get("n_raw_samples"))),
             "force_summary": values, "waveform": normalized, "cut_sequence": sequence,
             "sample_rate_hz": _number(payload.get("sample_rate_hz"), "sample_rate_hz"),
             "estimated_wear_um": _number(payload.get("estimated_wear_um"), "estimated_wear_um"),
             "reference_wear_um": _number(payload.get("reference_wear_um"), "reference_wear_um"),
             "source_note": str(payload.get("source_note") or
                 "Hình học và chuyển động minh họa; không có dữ liệu máy CNC trực tiếp.")[:2000]}
    encoded = json.dumps(clean, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    # Payload can never terminate the inert application/json script element.
    encoded = encoded.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    library = base64.b64encode((ROOT/"web/vendor/three.module.min.js").read_bytes()).decode()
    template = (ROOT/"web/cnc_scene.html").read_text()
    comparison = payload.get("training_comparison")
    if comparison is not None:
        if not isinstance(comparison, dict) or len(comparison.get("sequence", [])) > 500:
            raise ValueError("training_comparison phải là metadata và tối đa 500 cut.")
        clean["training_comparison"] = comparison
        # Re-encode after attaching optional comparison metadata.
        encoded = json.dumps(clean, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        encoded = encoded.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    files = ["cnc_scene.js", "cnc_sequence.js", "cnc_quantitative.js", "cnc_process.js"]
    if (ROOT/"web/cnc_dataset.js").exists():
        files.append("cnc_dataset.js")
    files.append("cnc_integration.js")
    application = "\n".join((ROOT/"web"/name).read_text() for name in files)
    # Fill executable slots first; payload strings that resemble a template
    # marker must remain inert user data.
    return template.replace(
        "__THREE_MODULE_URL__", "data:text/javascript;base64,"+library).replace(
        "__SCENE_APPLICATION__", application).replace("__SCENE_PAYLOAD__", encoded, 1)
