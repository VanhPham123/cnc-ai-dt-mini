#!/usr/bin/env python3
"""One portable handoff: tracked source/history plus reviewed small runtime files."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cncdt.report import allowed_run_artifact
from cncdt.data import load_record, prepared_manifest
from cncdt.evaluation import verified_evaluation


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="artifacts/CNC_AI_DT_HANDOFF_2026-11-27.zip")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    target = Path(args.output).resolve()
    if target.exists() and not args.overwrite:
        raise FileExistsError("Output exists; choose a new name or explicitly use --overwrite.")
    manifest = prepared_manifest(ROOT / "data/derived")
    for cutter in ("c1", "c4", "c6"):
        load_record(ROOT / "data/derived", cutter, manifest)
    verified_evaluation(ROOT / "artifacts/phm2010")
    files = set(git("ls-files", "-z").decode().strip("\0").split("\0"))
    for name in files:
        path = Path(name)
        if (path.parts[0] in ("data", "artifacts", ".venv", "checkpoints", ".git")
                or path.name.startswith(".env") or path.suffix in (".pt", ".pth", ".ckpt")):
            raise ValueError(f"Unexpected runtime/private tracked file: {name}")
    # A bundle contains commit objects/refs only, never .git/config or credentials.
    for line in git("rev-list", "--objects", "--all").decode().splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2:
            path = Path(parts[1])
            if path.name.startswith(".env") or path.suffix in (".pt", ".pth", ".ckpt"):
                raise ValueError("Runtime/private object in Git history; review before bundling.")
    history = ROOT / "artifacts/handoff-history"
    history.mkdir(parents=True, exist_ok=True)
    bundle = history / "repository.bundle"
    git("bundle", "create", str(bundle), "--all")
    refs = {"packaged_commit": git("rev-parse", "HEAD").decode().strip(),
            "branch": git("branch", "--show-current").decode().strip(),
            "refs": git("show-ref").decode().splitlines()}
    (history / "refs.json").write_text(json.dumps(refs, indent=2) + "\n")
    files.update(str(p.relative_to(ROOT)) for p in history.iterdir() if p.is_file())
    files.update("data/derived/" + name for name in
                 ("feature_manifest.json", "audit.csv", "c1.npz", "c4.npz", "c6.npz"))
    files.add("data/provenance.json")
    for path in (ROOT / "artifacts/phm2010").rglob("*"):
        if path.is_file() and allowed_run_artifact(path.relative_to(ROOT / "artifacts/phm2010")):
            files.add(str(path.relative_to(ROOT)))
    for folder in ("comparison", "logs", "preview"):
        for path in (ROOT / "artifacts" / folder).rglob("*"):
            if path.is_file() and path.suffix in (".json", ".csv", ".html", ".png", ".log", ".txt"):
                files.add(str(path.relative_to(ROOT)))
    for path in (ROOT / "artifacts").glob("cnc3d-*"):
        if path.is_file() and (path.suffix == ".html" or path.name.endswith(".manifest.json")
                               and path.with_name(path.name.replace(".manifest.json", ".html")).exists()):
            files.add(str(path.relative_to(ROOT)))
    # These immutable PDFs already exist in the complete Git bundle. Store
    # their bytes once; verify_handoff expands them automatically, without network.
    documents = {}
    for name in ("references/Ban_dich_va_giai_thich_AI_DT_mon_dao.pdf",
                 "references/Original_Springer_AI_DT.pdf"):
        documents[name] = digest(ROOT / name)
        files.remove(name)
    checksums = {}
    for name in sorted(files):
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Missing file or symlink: {name}")
        checksums[name] = digest(path)
    contents = {"created_at_utc": datetime.now(timezone.utc).isoformat(),
                "repository": "VanhPham123/cnc-ai-dt-mini", **refs,
                "files": checksums, "documents_in_git_bundle": documents,
                "raw_data_included": False,
                "omitted": ["PHM raw CSV/extracted archive (about 9.37 GB)",
                            "PHM10_train.zip (3,329,224,892 bytes): source/checksums included",
                            ".venv and package caches: reinstall using lock",
                            "Credentials, account settings and .git/config",
                            "Old ZIP exports: superseded by this package; Git history and HTML retained"],
                "notice": "Contains project context, not a verbatim export of the chat."}
    encoded = (json.dumps(contents, ensure_ascii=False, indent=2) + "\n").encode()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".partial")
    prefix = "CNC_AI_DT_HANDOFF/"
    try:
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for name in sorted(files):
                archive.write(ROOT / name, prefix + name)
            archive.writestr(prefix + "HANDOFF_CONTENTS.json", encoded)
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip() is not None:
                raise ValueError("ZIP CRC failed")
            if len(archive.namelist()) != len(files) + 1:
                raise ValueError("Unexpected ZIP inventory")
        if temporary.stat().st_size > 32 * 1024 * 1024:
            raise ValueError("Handoff exceeds the 32 MiB transfer target.")
        os.replace(temporary, target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    info = {"path": str(target), "bytes": target.stat().st_size,
            "sha256": digest(target), "entries": len(files) + 1,
            "packaged_commit": refs["packaged_commit"], "raw_data_included": False,
            "contains_git_history": True, "contains_model_and_feature_cache": True}
    target.with_suffix(".manifest.json").write_text(json.dumps(info, indent=2) + "\n")
    target.with_name(target.name + ".sha256").write_text(info["sha256"] + "  " + target.name + "\n")
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
