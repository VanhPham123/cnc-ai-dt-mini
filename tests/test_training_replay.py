"""Software-only integration; toy fixtures are excluded from PHM experiments."""
from dataclasses import fields
from pathlib import Path

import numpy as np
import pytest
import torch

from cncdt.common import SPLIT, read_json, write_json
from cncdt.data import load_record, prepared_manifest
from cncdt.evaluation import evaluate, metrics
from cncdt.features import fit_scaler
from cncdt.model import frozen_predictor, load_checkpoint
from cncdt.training import fit_baselines, train_stage, train_trial
from cncdt.twin import Event, ToolTwin, replay_events


def trial_inputs(prepared_fixture):
    manifest = prepared_manifest(prepared_fixture, fixture=True)
    train = load_record(prepared_fixture, "c1", manifest)
    val = load_record(prepared_fixture, "c4", manifest)
    scaler = fit_scaler(train["X"], ["c1"])
    contract = {"dataset_fingerprint": manifest["fingerprint"], "split": SPLIT,
                "purpose": "SYNTHETIC SOFTWARE TEST ONLY"}
    return train, val, scaler, contract


def test_checkpoint_resume_matches_uninterrupted(tmp_path, prepared_fixture, cfg):
    train, val, scaler, contract = trial_inputs(prepared_fixture)
    candidate = cfg["configs"][0]
    full = tmp_path/"continuous"
    resumed = tmp_path/"resumed"
    train_trial(train, val, scaler, candidate, cfg, contract, full, epochs=4, budget_seconds=60)
    partial = train_trial(train, val, scaler, candidate, cfg, contract, resumed, epochs=4,
                          budget_seconds=60, stop_after_epochs=2)
    assert partial["status"] == "preempted" and partial["epochs_completed"] == 2
    result = train_trial(train, val, scaler, candidate, cfg, contract, resumed, epochs=4,
                         budget_seconds=60, resume=True)
    assert result["status"] == "complete"
    first, second = load_checkpoint(full/"last.pt"), load_checkpoint(resumed/"last.pt")
    # CPU float32 kernels can differ at rounding level even BEFORE interruption.
    # Require identical RNG continuation and explicit tight numeric tolerance.
    assert torch.equal(first["rng"]["torch"], second["rng"]["torch"])
    for key in first["model"]:
        torch.testing.assert_close(first["model"][key], second["model"][key], rtol=1e-6, atol=1e-6)
    np.testing.assert_allclose(
        [x["validation_mae_um"] for x in first["progress"]["history"]],
        [x["validation_mae_um"] for x in second["progress"]["history"]], rtol=1e-6, atol=1e-6)
    # A different data/config fingerprint must never quietly resume.
    with pytest.raises(ValueError, match="từ chối resume"):
        train_trial(train, val, scaler, candidate, cfg, {**contract, "dataset_fingerprint": "changed"},
                    resumed, epochs=4, budget_seconds=60, resume=True)


def test_batch_budget_checkpoint_resumes_exactly(tmp_path, prepared_fixture, cfg, monkeypatch):
    import cncdt.training as module
    train, val, scaler, contract = trial_inputs(prepared_fixture)
    candidate = {**cfg["configs"][0], "batch_size": 2}
    reference, interrupted = tmp_path/"full", tmp_path/"budget"
    train_trial(train, val, scaler, candidate, cfg, contract, reference, epochs=2, budget_seconds=60)
    original_clock = module.time.monotonic
    ticks = iter(np.arange(0, 100, .01))
    monkeypatch.setattr(module.time, "monotonic", lambda: float(next(ticks)))
    result = train_trial(train, val, scaler, candidate, cfg, contract, interrupted,
                         epochs=2, budget_seconds=.035)
    assert result["status"] == "incomplete_time_budget"
    progress = load_checkpoint(interrupted/"last.pt")["progress"]
    assert 0 < progress["cursor"] < len(train["X"])-9
    monkeypatch.setattr(module.time, "monotonic", original_clock)
    train_trial(train, val, scaler, candidate, cfg, contract, interrupted,
                epochs=2, budget_seconds=60, resume=True)
    a, b = load_checkpoint(reference/"last.pt"), load_checkpoint(interrupted/"last.pt")
    assert torch.equal(a["rng"]["torch"], b["rng"]["torch"])
    for key in a["model"]:
        torch.testing.assert_close(a["model"][key], b["model"][key], rtol=1e-6, atol=1e-6)


def test_training_never_loads_test_and_requires_smoke(tmp_path, prepared_fixture, cfg, monkeypatch):
    import cncdt.training as module
    original = module.load_record
    loaded = []

    def guarded(directory, record, manifest):
        assert record != "c6", "Test reference must not enter training/selection."
        loaded.append(record)
        return original(directory, record, manifest)
    monkeypatch.setattr(module, "load_record", guarded)
    run = tmp_path/"no-test-peek"
    with pytest.raises(FileNotFoundError):
        train_stage(prepared_fixture, run, cfg, stage="full", fixture=True)
    fit_baselines(prepared_fixture, run, cfg, fixture=True)
    smoke = train_stage(prepared_fixture, run, cfg, fixture=True)
    assert smoke["purpose"] == "technical_smoke_only"
    assert smoke["trials"][0]["epochs_completed"] == 2
    assert smoke["projected_max_full_training_seconds"] > 0
    full = train_stage(prepared_fixture, run, cfg, stage="full", fixture=True)
    assert full["status"] == "complete"
    selection = read_json(run/"selection.json")
    assert selection["selected_by"] == "C4 validation MAE only"
    assert set(loaded) == {"c1", "c4"}
    with pytest.raises(FileExistsError):
        train_stage(prepared_fixture, run, cfg, stage="full", fixture=True)


def test_frozen_test_guard_and_metrics(trained_fixture, monkeypatch):
    prepared, run = trained_fixture
    scores = evaluate(prepared, run, fixture=True)
    assert not scores["scientific_result"]
    assert set(scores["models"]) == {"lstm", "ridge", "constant"}
    assert all(x["n_samples"] == 5 for x in scores["models"].values())
    import cncdt.evaluation as module
    monkeypatch.setattr(module, "load_record", lambda *a, **k: pytest.fail("Must reuse frozen result"))
    assert evaluate(prepared, run, fixture=True) == scores
    selection = read_json(run/"selection.json")
    selection["frozen_at"] = "modified after test"
    write_json(run/"selection.json", selection)
    with pytest.raises(ValueError, match="test lại"):
        evaluate(prepared, run, fixture=True)


def test_checkpoint_tamper_and_real_fixture_separation(trained_fixture):
    prepared, run = trained_fixture
    with pytest.raises(ValueError, match="fixture"):
        frozen_predictor(run)
    selection = read_json(run/"selection.json")
    with (run/selection["checkpoint"]).open("ab") as stream:
        stream.write(b"tamper")
    with pytest.raises(ValueError, match="Checkpoint"):
        frozen_predictor(run, fixture=True)


def test_known_metrics_and_no_clipping():
    result = metrics([0., 1.], [-1., 1.])
    assert result["mae_um"] == .5
    assert result["rmse_um"] == pytest.approx(np.sqrt(.5))
    assert result["negative_predictions"] == 1
    with pytest.raises(ValueError):
        metrics([], [])


def test_replay_matches_offline_and_excludes_reference(trained_fixture, tmp_path):
    prepared, run = trained_fixture
    manifest = prepared_manifest(prepared, fixture=True)
    record = load_record(prepared, "c6", manifest)
    predictor = frozen_predictor(run, fixture=True)
    twin = ToolTwin(predictor, "c6", tmp_path/"logs")
    assert "y" not in {field.name for field in fields(Event)}
    predictions = []
    for event in replay_events(record, "c6", manifest["fingerprint"]):
        state = twin.process(event)
        predictions.append(state.estimated_wear_um)
    assert predictions[:9] == [None]*9
    expected = [predictor(record["X"][i-9:i+1]) for i in range(9, 14)]
    np.testing.assert_allclose(predictions[9:], expected, rtol=0, atol=0)
    changed_labels = {**record, "y": record["y"]*1e6}
    other = ToolTwin(predictor, "c6")
    actual = [other.process(e).estimated_wear_um for e in replay_events(changed_labels, "c6", manifest["fingerprint"])]
    assert actual == predictions
    old_run = twin.run_id
    twin.reset("c6")
    assert twin.run_id != old_run and not twin.history
    assert (tmp_path/"logs"/(old_run+".jsonl")).exists()
    assert twin.process(next(replay_events(record, "c6", manifest["fingerprint"]))).estimated_wear_um is None
    assert twin.process(Event("new-cutter", "c1", 1, "different-record", record["X"][0])).estimated_wear_um is None
    assert len(twin.history) == 1 and twin.state.cutter_id == "c1"


class StubPredictor:
    length = 2
    model_id = "SYNTHETIC TEST STUB"

    def __call__(self, values):
        return float(values.sum())


def test_twin_rejects_duplicate_missing_and_changed_source(tmp_path):
    twin = ToolTwin(StubPredictor(), "c1", tmp_path)
    first = Event("one", "c1", 1, "source", np.zeros(49))
    twin.process(first)
    with pytest.raises(ValueError, match="trùng"):
        twin.process(first)
    with pytest.raises(ValueError, match="thứ tự"):
        twin.process(Event("three", "c1", 3, "source", np.zeros(49)))
    with pytest.raises(ValueError, match="Nguồn"):
        twin.process(Event("two", "c1", 2, "changed", np.zeros(49)))
    assert twin.state.cut_id == 1 and len(twin.history) == 1
    with pytest.raises(ValueError, match="49"):
        twin.process(Event("label-appended", "c1", 2, "source", np.zeros(50)))


def test_missing_real_data_fails_clearly(tmp_path, cfg):
    with pytest.raises(FileNotFoundError, match="Chưa có dữ liệu"):
        train_stage(tmp_path/"absent", tmp_path/"run", cfg)


def test_crash_between_last_and_best_is_recovered(tmp_path, prepared_fixture, cfg, monkeypatch):
    import cncdt.training as module
    train, val, scaler, contract = trial_inputs(prepared_fixture)
    directory = tmp_path/"crashed"
    original = module.atomic_checkpoint

    def fail_best(path, state):
        if path.name == "best.pt":
            raise RuntimeError("SIMULATED PROCESS STOP BETWEEN ATOMIC WRITES")
        original(path, state)
    monkeypatch.setattr(module, "atomic_checkpoint", fail_best)
    with pytest.raises(RuntimeError, match="SIMULATED"):
        train_trial(train, val, scaler, cfg["configs"][0], cfg, contract,
                    directory, epochs=1, budget_seconds=60)
    saved = load_checkpoint(directory/"last.pt")
    assert saved["best_snapshot"]["epoch"] == 1
    monkeypatch.setattr(module, "atomic_checkpoint", original)
    # No extra epoch is available to accidentally repair the missing best.
    train_trial(train, val, scaler, cfg["configs"][0], cfg, contract,
                directory, epochs=1, budget_seconds=60, resume=True)
    best = load_checkpoint(directory/"best.pt")
    assert best["validation_mae_um"] == saved["progress"]["best_val"]
    assert best["best_epoch"] == saved["best_snapshot"]["epoch"]
    for key in best["model"]:
        torch.testing.assert_close(best["model"][key], saved["best_snapshot"]["model"][key], rtol=0, atol=0)


def test_frozen_inference_and_cache_refuse_code_or_version_change(trained_fixture, monkeypatch):
    import cncdt.model as module
    prepared, run = trained_fixture
    evaluate(prepared, run, fixture=True)
    original = module.implementation_fingerprint
    monkeypatch.setattr(module, "implementation_fingerprint", lambda: "changed-code")
    with pytest.raises(ValueError, match="Mã"):
        frozen_predictor(run, fixture=True)
    with pytest.raises(ValueError, match="Mã"):
        evaluate(prepared, run, fixture=True)
    monkeypatch.setattr(module, "implementation_fingerprint", original)
    monkeypatch.setattr(module.np, "__version__", "different-version")
    with pytest.raises(ValueError, match="Phiên bản"):
        frozen_predictor(run, fixture=True)


def test_rejected_new_cutter_preserves_old_state():
    twin = ToolTwin(StubPredictor(), "c6")
    twin.process(Event("old", "c6", 1, "old-source", np.zeros(49)))
    old_run, old_history, old_state = twin.run_id, list(twin.history), twin.state
    with pytest.raises(ValueError, match="thứ tự"):
        twin.process(Event("bad-new", "c1", 5, "new-source", np.ones(49)))
    assert twin.run_id == old_run and twin.state is old_state
    np.testing.assert_array_equal(twin.history, old_history)
