"""Force views tested with visibly synthetic software fixtures only."""
from pathlib import Path
import numpy as np
import pytest

from cncdt.telemetry import empty_scene, force_snapshot


def test_no_data_has_no_fabricated_measurements():
    payload = empty_scene()
    assert payload["mode"] == "no_data" and not payload["waveform"]
    assert not payload["force_summary"] and payload["estimated_wear_um"] is None


def test_force_values_and_fxy_are_sample_based(prepared_fixture, raw_fixture):
    raw, _ = raw_fixture
    payload = force_snapshot(prepared_fixture, raw, "c1", 1, fixture=True, max_points=3)
    values = np.loadtxt(raw/"c1/c_1_001.csv", delimiter=",")
    assert payload["mode"] == "synthetic_fixture"
    assert len(payload["waveform"]) == 3
    np.testing.assert_allclose([p["Fx_N"] for p in payload["waveform"]], values[[0,2,4],0])
    fxy = np.hypot(values[:,0], values[:,1])
    assert payload["force_summary"]["Fxy_N"]["mean"] == pytest.approx(fxy.mean())
    assert payload["force_summary"]["Fxy_N"]["rms"] == pytest.approx(np.sqrt(np.mean(fxy**2)))
    assert payload["estimated_wear_um"] is None and payload["reference_wear_um"] is None


def test_changed_raw_not_shown_as_verified(prepared_fixture, raw_fixture):
    raw, _ = raw_fixture
    with (raw/"c1/c_1_001.csv").open("a") as stream:
        stream.write("bad")
    with pytest.raises(ValueError, match="Hash"):
        force_snapshot(prepared_fixture, raw, "c1", 1, fixture=True)


def test_missing_raw_keeps_cached_summary_not_fake_waveform(prepared_fixture, tmp_path):
    payload = force_snapshot(prepared_fixture, tmp_path/"missing", "c1", 1, fixture=True)
    assert payload["force_summary"]["Fx_N"]["mean"] is not None
    assert payload["waveform"] == []
