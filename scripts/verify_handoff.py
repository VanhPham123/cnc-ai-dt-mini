#!/usr/bin/env python3
"""Read-only integrity/model checks for a handoff extracted in any directory."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def file_checks():
    manifest = json.loads((ROOT / "HANDOFF_CONTENTS.json").read_text())
    for relative, expected in manifest["files"].items():
        path = (ROOT / relative).resolve()
        path.relative_to(ROOT)
        if not path.is_file() or (ROOT / relative).is_symlink():
            raise ValueError(f"Tệp thiếu hoặc symlink: {relative}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"SHA256 không khớp: {relative}")
    documents = manifest.get("documents_in_git_bundle", {})
    missing = []
    for relative, expected in documents.items():
        path = (ROOT / relative).resolve()
        path.relative_to(ROOT)
        if path.exists():
            if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError(f"PDF đã đổi: {relative}")
        else:
            missing.append(relative)
    if missing:
        with tempfile.TemporaryDirectory(prefix="cnc-pdf-restore-") as temporary:
            checkout = Path(temporary) / "history"
            subprocess.run(["git", "clone", "--quiet", "--no-checkout",
                            str(ROOT / "artifacts/handoff-history/repository.bundle"),
                            str(checkout)], check=True)
            for relative in missing:
                data = subprocess.check_output(["git", "-C", str(checkout), "show",
                    manifest["packaged_commit"] + ":" + relative])
                if hashlib.sha256(data).hexdigest() != documents[relative]:
                    raise ValueError(f"PDF trong lịch sử không khớp: {relative}")
                path = ROOT / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
    return {"file_checks": len(manifest["files"]), "all_sha256_match": True,
            "pdf_documents_verified": len(documents), "pdf_documents_restored": len(missing)}


def model_checks():
    sys.path.insert(0, str(ROOT / "src"))
    from cncdt.data import prepared_manifest, load_record
    from cncdt.evaluation import verified_evaluation
    from cncdt.model import frozen_predictor
    import pandas as pd
    prepared, run = ROOT / "data/derived", ROOT / "artifacts/phm2010"
    manifest = prepared_manifest(prepared)
    for cutter in ("c1", "c4", "c6"):
        load_record(prepared, cutter, manifest)
    result = verified_evaluation(run)  # verifies existing result, never re-scores test
    predictor = frozen_predictor(run)
    record = load_record(prepared, "c6", manifest)
    prediction = predictor(record["X"][:predictor.length])
    saved = pd.read_csv(run / "evaluation/predictions.csv")
    expected = float(saved[(saved.model_id == "lstm") &
                           (saved.cut_id == predictor.length)].y_pred_um.iloc[0])
    if abs(prediction - expected) > 1e-6:
        raise ValueError("Suy luận phục hồi khác dự đoán đã đóng băng.")
    return {"model_verified": True, "cached_cutters": ["c1", "c4", "c6"],
            "first_eligible_cut": predictor.length, "prediction_um": prediction,
            "matches_frozen_prediction": True,
            "frozen_c6_rmse_um": result["models"]["lstm"]["rmse_um"],
            "training_performed": False, "test_rescored": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", action="store_true",
                        help="Only verify model/cache after installing the locked environment.")
    args = parser.parse_args()
    try:
        print(json.dumps(model_checks() if args.model else file_checks(),
                         ensure_ascii=False, indent=2))
    except Exception as error:
        print(f"KHÔI PHỤC CHƯA ĐẠT: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
