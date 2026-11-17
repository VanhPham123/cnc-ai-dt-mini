"""Synthetic software checks only; no generated numbers become PHM results."""
from pathlib import Path

import numpy as np
import pytest
import torch

from cncdt.common import read_json, sha256
from cncdt.comparison import build_comparison
from cncdt.evaluation import evaluate


def test_epoch_zero_is_reproducible_and_keeps_frozen_test(trained_fixture, monkeypatch):
    prepared, run = trained_fixture
    evaluate(prepared, run, fixture=True)
    selection = read_json(run / "selection.json")
    protected = [run / "selection.json", run / selection["checkpoint"], run / "scaler.json",
                 run / "evaluation/predictions.csv", run / "evaluation/metrics.json"]
    before = {str(path): sha256(path) for path in protected}
    # A comparison must not train or refit preprocessing, even on fixtures.
    import cncdt.training as training
    import cncdt.features as features
    def forbidden(*args, **kwargs):
        raise AssertionError("Comparison attempted training or scaler fitting")
    monkeypatch.setattr(training, "train_trial", forbidden)
    monkeypatch.setattr(features, "fit_scaler", forbidden)
    import cncdt.comparison as comparison
    original_class = comparison.WearLSTM
    input_shapes = []
    class InputGuard(original_class):
        def forward(self, x):
            input_shapes.append(tuple(x.shape))
            assert x.shape[-2:] == (10, 49)
            return super().forward(x)
    monkeypatch.setattr(comparison, "WearLSTM", InputGuard)
    torch.manual_seed(123)
    rng_before = torch.get_rng_state().clone()
    first = build_comparison(prepared, run, fixture=True)
    assert torch.equal(torch.get_rng_state(), rng_before)
    second = build_comparison(prepared, run, fixture=True)
    assert first == second
    assert input_shapes == [(5, 10, 49), (5, 10, 49)]
    assert {str(path): sha256(path) for path in protected} == before
    assert first["scope"] == "retrospective_illustration_already_opened_c6"
    assert not first["scientific_result"]
    assert first["fixture_notice"].startswith("SYNTHETIC SOFTWARE FIXTURE")
    assert all(row["untrained_um"] is None and row["trained_um"] is None
               for row in first["sequence"][:9])
    rows = first["sequence"][9:]
    error = np.array([row["untrained_um"] - row["reference_um"] for row in rows])
    assert first["metrics"]["untrained"]["n_samples"] == 5
    assert first["metrics"]["untrained"]["mae_um"] == pytest.approx(np.abs(error).mean())
    assert first["metrics"]["trained"]["mae_um"] == read_json(run / "evaluation/metrics.json")["models"]["lstm"]["mae_um"]
    assert first["binding"]["checkpoint_sha256"] == selection["checkpoint_sha256"]


def test_comparison_refuses_changed_frozen_outputs(trained_fixture):
    prepared, run = trained_fixture
    evaluate(prepared, run, fixture=True)
    with (run / "evaluation/predictions.csv").open("a") as stream:
        stream.write("\n")
    with pytest.raises(ValueError, match="Result/predictions"):
        build_comparison(prepared, run, fixture=True)


def test_paper_metadata_is_verified_parameters_not_training_records():
    root = Path(__file__).resolve().parents[1]
    table = read_json(root / "configs/paper_aj.json")
    assert sha256(root / table["local_source"]) == table["local_source_sha256"]
    assert [row["test"] for row in table["rows"]] == list("ABCDEFGHIJ")
    assert all(set(row) == {"test", "Vc", "fz", "n", "Vf", "ae", "ap"} for row in table["rows"])
    assert table["rows"][6]["n"] == 2785  # Exactly Table 3; don't silently recompute.
    assert table["rows"][4] | {"test": "I"} == table["rows"][8]
    assert "chưa có tín hiệu thô" in table["data_status"]
