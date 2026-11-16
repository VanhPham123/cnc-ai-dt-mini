"""All generated records here are SYNTHETIC SOFTWARE FIXTURES, never PHM results."""
from pathlib import Path
import json

import numpy as np
import pandas as pd
import pytest

from cncdt.common import PHM_SOURCE, read_json, write_json
from cncdt.data import prepare


@pytest.fixture
def cfg():
    result = read_json(Path(__file__).parents[1]/"configs/mini.json")
    result["epochs"] = 4
    return result


@pytest.fixture
def raw_fixture(tmp_path):
    root = tmp_path/"raw"
    provenance = {"dataset_kind": "synthetic_fixture", "source_units": "um", "records": {}}
    for k, cutter in enumerate(("c1", "c4", "c6")):
        folder = root/cutter
        folder.mkdir(parents=True)
        labels = []
        for cut in range(1, 15):
            # Deliberate toy values for software invariants, not machining measurements.
            values = np.arange(35, dtype=float).reshape(5, 7)/100 + cut/10 + k*3
            np.savetxt(folder/f"c_{cutter[1]}_{cut:03}.csv", values, delimiter=",")
            labels.append([cut, cut/2, cut/2+.1, cut/2+.2])
        pd.DataFrame(labels, columns=["cut", "flute_1", "flute_2", "flute_3"]).to_csv(
            folder/f"{cutter}_wear.csv", index=False)
        provenance["records"][cutter] = {
            "source_url": "synthetic-software-fixture://not-phm",
            "retrieved_at": "not-a-physical-measurement",
            "archive_sha256": "0"*64,
            "license_notes": "Generated software fixture only, excluded from scientific reports.",
        }
    source = tmp_path/"provenance.json"
    write_json(source, provenance)
    return root, source


@pytest.fixture
def prepared_fixture(tmp_path, raw_fixture):
    raw, source = raw_fixture
    output = tmp_path/"prepared"
    prepare(raw, source, output, fixture=True)
    return output


@pytest.fixture
def trained_fixture(tmp_path, prepared_fixture, cfg):
    from cncdt.training import fit_baselines, train_stage
    run = tmp_path/"fixture-run"
    fit_baselines(prepared_fixture, run, cfg, fixture=True)
    assert train_stage(prepared_fixture, run, cfg, fixture=True)["status"] == "complete"
    assert train_stage(prepared_fixture, run, cfg, stage="full", fixture=True)["status"] == "complete"
    return prepared_fixture, run
