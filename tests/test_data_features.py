"""Synthetic software acceptance: streaming, schema, provenance, integrity and causal inputs."""
import hashlib
import io
import json
import stat
import zipfile

import numpy as np
import pandas as pd
import pytest

from cncdt.common import config, read_json, sha256, write_json
from cncdt.data import (download, load_record, prepare, prepared_manifest,
                        safe_extract, verify_archive)
from cncdt.features import Moments, extract, fit_scaler, transform, windows


def test_streaming_known_features_and_zero(tmp_path):
    values = np.tile(np.array([-2., 0., 4.])[:, None], (1, 7))
    path = tmp_path/"cut.csv"
    np.savetxt(path, values, delimiter=",")
    vector, rows = extract(path, chunksize=1)
    expected = [values[:, 0].mean(), values[:, 0].std(ddof=0),
                np.sqrt(np.mean(values[:, 0]**2)), 4., -2., 6.,
                4./(np.sqrt(np.mean(values[:, 0]**2))+1e-12)]
    assert rows == 3
    np.testing.assert_allclose(vector.reshape(7, 7), np.tile(expected, (7, 1)), rtol=1e-6)
    moments = Moments()
    moments.add(np.zeros((3, 7)))
    np.testing.assert_array_equal(moments.result(), np.zeros(49))


@pytest.mark.parametrize("values", [np.zeros((2, 6)), np.full((2, 7), np.nan), np.full((2, 7), np.inf)])
def test_invalid_signal_rejected(values):
    with pytest.raises(ValueError):
        Moments().add(values)


def test_windows_are_causal_and_refuse_gaps():
    x = np.arange(12*49).reshape(12, 49)
    first = windows(x, np.arange(1, 13))
    changed_future = x.copy()
    changed_future[10:] = -9999
    second = windows(changed_future, np.arange(1, 13))
    np.testing.assert_array_equal(first[0], second[0])
    np.testing.assert_array_equal(first[0], x[:10])
    with pytest.raises(ValueError, match="thiếu"):
        windows(x, np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13]))
    with pytest.raises(ValueError):
        windows(x[:9], np.arange(1, 10))


def test_scaler_train_only():
    train = np.arange(12*49, dtype=float).reshape(12, 49)
    scaler = fit_scaler(train, ["c1"])
    np.testing.assert_allclose(scaler["mean"], train.mean(axis=0))
    # A remote-shifted validation set cannot change previously fitted parameters.
    saved = json.dumps(scaler)
    transform(np.ones((12, 49))*1e6, scaler)
    assert json.dumps(scaler) == saved
    with pytest.raises(ValueError):
        fit_scaler(train, ["c1", "c4"])


def test_config_rejects_leaking_split(tmp_path, cfg):
    cfg["split"]["train"].append("c6")
    path = tmp_path/"bad.json"
    write_json(path, cfg)
    with pytest.raises(ValueError, match="Split"):
        config(path)


def test_prepare_join_target_and_cache_integrity(prepared_fixture):
    with pytest.raises(ValueError, match="tổng hợp"):
        prepared_manifest(prepared_fixture)
    manifest = prepared_manifest(prepared_fixture, fixture=True)
    record = load_record(prepared_fixture, "c1", manifest)
    assert record["X"].shape == (14, 49)
    np.testing.assert_allclose(record["y"], np.arange(1, 15)/2+.1)
    assert manifest["records"]["c1"]["n_rows"] == 14*5
    with (prepared_fixture/"c1.npz").open("ab") as stream:
        stream.write(b"tamper")
    with pytest.raises(ValueError, match="hash"):
        load_record(prepared_fixture, "c1", manifest)


@pytest.mark.parametrize("fault", ["missing", "duplicate_label", "bad_header", "nan", "units"])
def test_audit_refuses_unverified_records(tmp_path, raw_fixture, fault):
    raw, source = raw_fixture
    label = raw/"c1/c1_wear.csv"
    if fault == "missing":
        (raw/"c1/c_1_003.csv").unlink()
    elif fault == "duplicate_label":
        frame = pd.read_csv(label)
        frame.loc[1, "cut"] = 1
        frame.to_csv(label, index=False)
    elif fault == "bad_header":
        label.write_text(label.read_text().replace("flute_1", "unknown_wear"))
    elif fault == "nan":
        np.savetxt(raw/"c1/c_1_003.csv", np.full((3, 7), np.nan), delimiter=",")
    else:
        metadata = read_json(source)
        metadata["source_units"] = "mm"
        write_json(source, metadata)
    with pytest.raises((ValueError, FileNotFoundError)):
        prepare(raw, source, tmp_path/"bad-prepared", fixture=True)
    assert not (tmp_path/"bad-prepared/feature_manifest.json").exists()


@pytest.mark.parametrize("kind", ["traversal", "absolute", "symlink", "normalized_duplicate"])
def test_zip_safety(tmp_path, kind):
    archive = tmp_path/"attack.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        if kind == "symlink":
            member = zipfile.ZipInfo("link")
            member.create_system = 3
            member.external_attr = (stat.S_IFLNK | 0o777) << 16
            bundle.writestr(member, "/etc/passwd")
        elif kind == "normalized_duplicate":
            bundle.writestr("a//b", "one")
            bundle.writestr("a/b", "two")
        else:
            bundle.writestr("../escaped" if kind == "traversal" else "/absolute", "bad")
    with pytest.raises(ValueError):
        safe_extract(archive, tmp_path/"out")
    assert not (tmp_path/"escaped").exists()
    assert not (tmp_path/"out").exists()


def test_zip_crc_and_no_overwrite(tmp_path):
    archive = tmp_path/"good.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("folder/a.csv", "1,2,3\n")
    expected = hashlib.md5(archive.read_bytes(), usedforsecurity=False).hexdigest()
    verify_archive(archive, expected, archive.stat().st_size)
    assert safe_extract(archive, tmp_path/"out") == 1
    assert (tmp_path/"out/folder/a.csv").read_text() == "1,2,3\n"
    with pytest.raises(FileExistsError):
        safe_extract(archive, tmp_path/"out")
    with pytest.raises(ValueError, match="MD5"):
        verify_archive(archive, "0"*32)


class Response(io.BytesIO):
    def __init__(self, data, status=200, headers=None, url="https://mirror.example/archive.zip"):
        super().__init__(data)
        self.status, self.headers, self.url = status, headers or {}, url


def test_resume_download_validated_in_full(tmp_path, monkeypatch):
    import cncdt.data as module
    memory = io.BytesIO()
    with zipfile.ZipFile(memory, "w") as archive:
        archive.writestr("file.txt", "SYNTHETIC SOFTWARE FIXTURE")
    content = memory.getvalue()
    md5 = hashlib.md5(content, usedforsecurity=False).hexdigest()
    target = tmp_path/"fixture.zip"
    partial = tmp_path/"fixture.zip.part"
    partial.write_bytes(content[:20])
    write_json(tmp_path/"fixture.zip.part.json", {
        "requested_url": "https://mirror.example/archive.zip", "etag": "version1", "expected_md5": md5})

    def reply(request, timeout):
        assert request.get_header("Range") == "bytes=20-"
        return Response(content[20:], 206, {"Content-Range": f"bytes 20-{len(content)-1}/{len(content)}",
                                          "Content-Type": "application/zip", "ETag": "version1",
                                          "Content-Length": str(len(content)-20)})
    monkeypatch.setattr(module, "urlopen", reply)
    digest = download("https://mirror.example/archive.zip", target,
                      expected_md5=md5, expected_size=len(content))
    assert target.read_bytes() == content and digest == sha256(target)


def test_download_rejects_html_and_unsafe_resume(tmp_path, monkeypatch):
    import cncdt.data as module
    monkeypatch.setattr(module, "urlopen", lambda *a, **k: Response(
        b"<html>parked</html>", headers={"Content-Type": "text/html"}))
    with pytest.raises(ValueError, match="archive"):
        download("https://mirror.example/archive.zip", tmp_path/"bad.zip")
    assert not (tmp_path/"bad.zip").exists()
    (tmp_path/"bad.zip.part").write_bytes(b"old")
    with pytest.raises(ValueError, match="Partial"):
        download("https://mirror.example/archive.zip", tmp_path/"bad.zip")


def test_reprepare_identical_data_has_stable_identity(tmp_path, raw_fixture):
    raw, source = raw_fixture
    first = prepare(raw, source, tmp_path/"one", fixture=True)
    provenance = read_json(source)
    for origin in provenance["records"].values():
        origin["retrieved_at"] = "different retrieval bookkeeping only"
    write_json(source, provenance)
    second = prepare(raw, source, tmp_path/"two", fixture=True)
    assert first["fingerprint"] == second["fingerprint"]


@pytest.mark.parametrize("field,value", [("dataset", "other"), ("target", "max_flute_wear")])
def test_config_rejects_silent_dataset_or_target_change(tmp_path, cfg, field, value):
    cfg[field] = value
    path = tmp_path/"changed.json"
    write_json(path, cfg)
    with pytest.raises(ValueError, match="Dataset/target"):
        config(path)
