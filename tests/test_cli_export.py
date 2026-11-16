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
