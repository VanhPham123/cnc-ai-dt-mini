"""Shared persistence and experiment contracts."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone

import numpy as np

CHANNELS = ("Fx_N", "Fy_N", "Fz_N", "ax_g", "ay_g", "az_g", "AE_RMS_V")
FEATURES = ("mean", "std_ddof0", "rms", "max", "min", "p2p", "crest_abs")
FEATURE_NAMES = [f"{channel}_{feature}" for channel in CHANNELS for feature in FEATURES]
FEATURE_VERSION = "per-cut-49-v1"
SPLIT = {"train": ["c1"], "validation": ["c4"], "test": ["c6"]}
PHM_SOURCE = "https://phmsociety.org/phm_competition/2010-phm-society-conference-data-challenge/"


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def implementation_fingerprint():
    return fingerprint({name: sha256(Path(__file__).with_name(name)) for name in
                        ("common.py", "training.py", "model.py", "features.py")})


def read_json(path):
    return json.loads(Path(path).read_text())


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    os.replace(temporary, path)


def config(path):
    value = read_json(path)
    if (value.get("dataset") != "PHM2010" or
            value.get("target") != "mean_flute_wear_um_after_schema_verification"):
        raise ValueError("Dataset/target không được hỗ trợ; cần xác minh thay đổi phương pháp trước.")
    if value["split"] != SPLIT:
        raise ValueError("Split phải giữ nguyên: train C1 / validation C4 / test C6.")
    if value["device"] != "cpu" or value["augmentation"]:
        raise ValueError("MVP yêu cầu CPU và không augmentation.")
    if value["features"] != list(FEATURES) or value["sequence_length"] != 10:
        raise ValueError("Sai đặc tả 49 features / cửa sổ 10 cut.")
    if value["seed"] != 42 or value["loss"] != "MAE":
        raise ValueError("Sai seed/loss của thí nghiệm đã định trước.")
    ids = [candidate["id"] for candidate in value["configs"]]
    if len(ids) != len(set(ids)) or not ids:
        raise ValueError("ID cấu hình trùng/rỗng.")
    return value


def finite(array, name):
    if not np.isfinite(array).all():
        raise ValueError(f"{name}: có NaN/Inf.")
