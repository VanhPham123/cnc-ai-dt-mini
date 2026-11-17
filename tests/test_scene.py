"""3D presentation contract only; no synthetic machining results."""
import hashlib
import json
from pathlib import Path
import re

import pytest

from cncdt.scene import scene_html

ROOT = Path(__file__).parents[1]


def payload_from_html(text):
    match = re.search(r'<script type="application/json" id="scene-data">(.+?)</script>', text, re.S)
    return json.loads(match.group(1))


def test_empty_scene_has_no_invented_measurements_and_is_offline():
    text = scene_html()
    payload = payload_from_html(text)
    assert payload["mode"] == "no_data"
    assert payload["waveform"] == []
    assert payload["estimated_wear_um"] is None
    assert all(value is None for channel in payload["force_summary"].values()
               for value in channel.values())
    assert "data:text/javascript;base64," in text
    assert '<script src="http' not in text
    assert "Hình học" in text and "minh họa" in text


def test_payload_safely_embedded_without_ending_script():
    raw = "</script><img src=x onerror=alert(1)>"
    text = scene_html({"cutter_id": raw, "source_note": raw})
    assert raw not in text
    assert text.count("</script>") == 2
    payload = payload_from_html(text)
    assert payload["cutter_id"] == raw and payload["source_note"] == raw


def test_template_marker_in_payload_stays_inert_data():
    marker = "__SCENE_APPLICATION__ __THREE_MODULE_URL__ __SCENE_PAYLOAD__"
    assert payload_from_html(scene_html({"source_note": marker}))["source_note"] == marker


def test_supplied_force_values_preserved_fxy_not_invented():
    text = scene_html({"mode": "synthetic_fixture", "force_summary": {
        "Fx_N": {"mean": 3., "rms": 4.},
        "Fy_N": {"mean": 4., "rms": 5.},
    }, "waveform": [{"sample_index": 12, "Fx_N": 3., "Fy_N": 4., "Fz_N": 2., "Fxy_N": 5.}]})
    payload = payload_from_html(text)
    assert payload["force_summary"]["Fx_N"]["mean"] == 3.
    assert payload["force_summary"]["Fxy_N"]["mean"] is None
    assert payload["waveform"][0]["sample_index"] == 12
    assert payload["waveform"][0]["Fxy_N"] == 5.
    assert "TỔNG HỢP" in text


@pytest.mark.parametrize("payload", [
    {"mode": "unknown"},
    {"waveform": [{}]*2001},
    {"waveform": [{"sample_index": 2}, {"sample_index": 1}]},
    {"waveform": [{"sample_index": 1, "Fx_N": float("nan")}]},
    {"force_summary": {"Fx_N": {"mean": float("inf")}}},
])
def test_invalid_payload_fails_clearly(payload):
    with pytest.raises(ValueError):
        scene_html(payload)


def test_pinned_vendor_matches_verified_provenance():
    root = ROOT/"web/vendor"
    provenance = json.loads((root/"THREE-PROVENANCE.json").read_text())
    assert provenance["package"] == "three" and provenance["version"] == "0.160.1"
    assert provenance["integrity_verified"]
    for name, digest in provenance["files"].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest() == digest
    assert "MIT License" in (root/"THREE-LICENSE.txt").read_text()


def test_optional_cut_sequence_preserves_prerecorded_values_and_warmup():
    raw = {"mode": "synthetic_fixture", "cutter_id": "fixture", "cut_sequence": [
        {"cut_id": 1, "force_summary": {"Fx_N": {"rms": 3.}},
         "estimated_wear_um": None, "reference_wear_um": 10.},
        {"cut_id": 10, "force_summary": {"Fxy_N": {"rms": 5.}},
         "estimated_wear_um": 12.5, "reference_wear_um": 13.},
    ]}
    payload = payload_from_html(scene_html(raw))
    assert payload["cut_sequence"][0]["estimated_wear_um"] is None
    assert payload["cut_sequence"][0]["force_summary"]["Fx_N"]["rms"] == 3.
    assert payload["cut_sequence"][1]["force_summary"]["Fxy_N"]["rms"] == 5.
    assert payload["cut_sequence"][1]["force_summary"]["Fxy_N"]["mean"] is None
    assert payload["cut_sequence"][1]["reference_wear_um"] == 13.


@pytest.mark.parametrize("sequence", [
    [{"cut_id": 1}]*501,
    [{"cut_id": 1}, {"cut_id": 1}],
    [{"cut_id": 2}, {"cut_id": 1}],
    [{"cut_id": 0}],
    [{"cut_id": 1, "estimated_wear_um": float("nan")}],
    [{"cut_id": 1, "force_summary": {"Fx_N": {"rms": float("inf")}}}],
])
def test_invalid_cut_sequence_rejected(sequence):
    with pytest.raises(ValueError):
        scene_html({"cut_sequence": sequence})


def test_quantitative_summary_preserves_sample_count_and_cached_statistics():
    summary = {"Fx_N": {"std": 4., "p2p": 8., "crest_abs": 1.4}}
    value = payload_from_html(scene_html({"n_samples": 250000, "force_summary": summary,
        "cut_sequence": [{"cut_id": 1, "n_samples": 200000, "force_summary": summary}]}))
    assert value["n_samples"] == 250000
    assert value["cut_sequence"][0]["n_samples"] == 200000
    assert value["force_summary"]["Fx_N"]["std"] == 4.
    assert value["force_summary"]["Fx_N"]["p2p"] == 8.
    assert value["force_summary"]["Fx_N"]["crest_abs"] == 1.4
    for count in (0, -1, 1.5, True):
        with pytest.raises(ValueError):
            scene_html({"n_samples": count})


def test_comparison_remains_inert_data_and_rejects_nonfinite_numbers():
    raw = "</script><img src=x onerror=alert(1)>"
    html = scene_html({"training_comparison": {"notice": raw, "sequence": []}})
    assert raw not in html
    assert payload_from_html(html)["training_comparison"]["notice"] == raw
    with pytest.raises(ValueError):
        scene_html({"training_comparison": {"sequence": [{"untrained_um": float("nan")}]}})
