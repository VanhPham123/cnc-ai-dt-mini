"""CLI failure and export checks, not scientific experiments."""
from pathlib import Path
import zipfile

import pytest

from cncdt.cli import main
from cncdt.common import read_json, sha256
from cncdt.report import export_bundle


def test_cli_real_modes_refuse_missing_data(tmp_path, capsys):
    assert main(["smoke", "--prepared", str(tmp_path/"absent"),
                 "--run-dir", str(tmp_path/"run")]) == 2
    assert "Chưa có dữ liệu" in capsys.readouterr().err
    assert not (tmp_path/"run").exists()


def test_export_source_crc_and_sha(tmp_path):
    destination = tmp_path/"source.zip"
    result = export_bundle(destination)
    assert result["sha256"] == sha256(destination)
    assert read_json(destination.with_suffix(".manifest.json")) == result
    assert not result["raw_data_included"] and not result["frozen_model_included"]
    with zipfile.ZipFile(destination) as bundle:
        assert bundle.testzip() is None
        assert "source/AGENTS.md" in bundle.namelist()
        assert not any("/.venv/" in name or name.startswith("source/data/") for name in bundle.namelist())


def test_export_refuses_fixture_as_real_cache(tmp_path, prepared_fixture):
    with pytest.raises(ValueError, match="tổng hợp"):
        export_bundle(tmp_path/"not-real.zip", prepared=prepared_fixture)
    assert not (tmp_path/"not-real.zip").exists()
    assert not (tmp_path/"not-real.zip.partial").exists()


def test_export_retains_interrupted_checkpoint_before_summary(tmp_path):
    # Simulate a process stopped after atomic checkpoint, before summary write.
    # The bytes are a software fixture, not a usable learned model.
    run = tmp_path/"interrupted"
    checkpoint = run/"smoke/small/last.pt"
    checkpoint.parent.mkdir(parents=True)
    checkpoint.write_bytes(b"SYNTHETIC CHECKPOINT CONTAINER TEST ONLY")
    raw = run/"raw/c1/c_1_001.csv"
    raw.parent.mkdir(parents=True)
    raw.write_text("SYNTHETIC RAW FIXTURE - MUST NOT LEAVE RUN DIRECTORY")
    destination = tmp_path/"resume-only.zip"
    result = export_bundle(destination, run_dir=run)
    assert not result["frozen_model_included"]
    with zipfile.ZipFile(destination) as bundle:
        assert "run/smoke/small/last.pt" in bundle.namelist()
        assert not any("/raw/" in name for name in bundle.namelist())


def test_export_refuses_missing_frozen_checkpoint(tmp_path, trained_fixture):
    prepared, run = trained_fixture
    selection = read_json(run/"selection.json")
    (run/selection["checkpoint"]).unlink()
    destination = tmp_path/"invalid-frozen.zip"
    with pytest.raises(FileNotFoundError):
        export_bundle(destination, run_dir=run)
    assert not destination.exists()
