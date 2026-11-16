"""PHM provenance, validated downloads, safe ZIP extraction and streaming audit."""
from __future__ import annotations

import os
import re
import shutil
import stat
import tempfile
import zipfile
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlsplit

import numpy as np
import pandas as pd

from .common import (CHANNELS, FEATURE_NAMES, FEATURE_VERSION, PHM_SOURCE, SPLIT,
                     finite, fingerprint, now, read_json, sha256, write_json)
from .features import extract

UA = "Mozilla/5.0 (compatible; CNC-Educational-Research/0.1)"
RECORDS = ("c1", "c4", "c6")
SIGNAL = re.compile(r"c_?([146])_(\d+)\.csv$", re.IGNORECASE)


def data_fingerprint(manifest):
    # Retrieval/preparation timestamps remain in provenance, but do not change
    # the identity of byte-identical data restored/re-prepared in another task.
    stable = {key: value for key, value in manifest.items()
              if key not in ("created_at", "fingerprint", "records")}
    stable["records"] = {
        record: {key: value for key, value in origin.items() if key != "retrieved_at"}
        for record, origin in manifest["records"].items()
    }
    return fingerprint(stable)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs).get("href", ""))


def discover():
    with urlopen(Request(PHM_SOURCE, headers={"User-Agent": UA}), timeout=40) as response:
        body = response.read()
        final = response.url
    parser = Links()
    parser.feed(body.decode("utf-8"))
    urls = {}
    for record in RECORDS:
        matches = [urljoin(final, x) for x in parser.links
                   if PurePosixPath(urlsplit(x).path).name.lower() == record + ".zip"]
        if len(set(matches)) != 1:
            raise ValueError(f"Không tìm thấy link archive duy nhất cho {record} trên nguồn gốc.")
        urls[record] = matches[0]
    import hashlib
    return {"source_page": PHM_SOURCE, "retrieved_at": now(),
            "source_page_sha256": hashlib.sha256(body).hexdigest(),
            "links": urls, "source_units": "um", "sample_rate_hz": 50000,
            "channels": list(CHANNELS),
            "license_notes": "Trang công bố dữ liệu cho data challenge; chưa tìm thấy giấy phép tái phân phối mở. Không phân phối raw data."}


def download(url, target, *, expected_sha256=None, expected_md5=None, expected_size=None,
             max_bytes=10 * 1024**3):
    """Resume only with matching ETag/URL and a correct HTTP Content-Range."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if not zipfile.is_zipfile(target):
            raise ValueError("Archive hiện có không phải ZIP.")
        if expected_sha256 and sha256(target) != expected_sha256:
            raise ValueError("Checksum archive hiện có không khớp.")
        verify_archive(target, expected_md5, expected_size)
        return sha256(target)
    if urlsplit(url).username or urlsplit(url).password:
        raise ValueError("Không lưu URL có credential vào provenance.")
    # Prefer TLS for the HTTP archive links advertised by the official page.
    requested = ("https:" + url[5:]) if url.startswith("http:") else url
    partial = target.with_suffix(target.suffix + ".part")
    metadata = partial.with_suffix(partial.suffix + ".json")
    previous = read_json(metadata) if metadata.exists() else {}
    offset = partial.stat().st_size if partial.exists() else 0
    headers = {"User-Agent": UA}
    if offset:
        pinned = expected_md5 and previous.get("expected_md5") == expected_md5
        if previous.get("requested_url") != requested or not (previous.get("etag") or pinned):
            raise ValueError("Partial thiếu URL/ETag hoặc checksum phù hợp; giữ nguyên tệp.")
        headers["Range"] = f"bytes={offset}-"
        if previous.get("etag"):
            headers["If-Range"] = previous["etag"]
    with urlopen(Request(requested, headers=headers), timeout=60) as response:
        content_type = response.headers.get("Content-Type", "").lower()
        if "html" in content_type or urlsplit(response.url).scheme != "https":
            raise ValueError(f"Nguồn không trả archive HTTPS: HTTP {response.status}, "
                             f"type={content_type}, final={response.url}")
        if offset:
            expected_range = f"bytes {offset}-"
            if (response.status != 206 or
                    not response.headers.get("Content-Range", "").startswith(expected_range) or
                    (previous.get("etag") and response.headers.get("ETag") != previous["etag"])):
                raise ValueError("Server không xác nhận resume; giữ partial, không nối dữ liệu khác.")
        elif response.status != 200:
            if response.status != 206 or not response.headers.get("Content-Range", "").startswith("bytes 0-"):
                raise ValueError(f"HTTP {response.status}, cần nội dung ZIP từ byte 0.")
        remaining = int(response.headers.get("Content-Length") or 0)
        if offset + remaining > max_bytes:
            raise ValueError("Archive vượt giới hạn dung lượng.")
        if shutil.disk_usage(target.parent).free < max(remaining, 1024**3) + 2 * 1024**3:
            raise ValueError("Không đủ dung lượng đĩa dự phòng.")
        first = response.read(4)
        if not offset and first != b"PK\x03\x04":
            raise ValueError("Nội dung không có magic ZIP; không lưu HTML như dữ liệu.")
        write_json(metadata, {"requested_url": requested, "final_url": response.url,
                              "etag": response.headers.get("ETag"), "retrieved_at": now(),
                              "expected_md5": expected_md5})
        with partial.open("ab" if offset else "wb") as output:
            output.write(first)
            next_progress = output.tell() + 128 * 1024**2
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
                if output.tell() > max_bytes:
                    raise ValueError("Archive vượt giới hạn streaming.")
                if output.tell() >= next_progress:
                    print(f"Downloaded {output.tell():,} bytes (resume offset {offset:,})", flush=True)
                    next_progress += 128 * 1024**2
    if not zipfile.is_zipfile(partial):
        raise ValueError("ZIP chưa đầy đủ hoặc hỏng; partial được giữ lại.")
    digest = sha256(partial)
    if expected_sha256 and digest != expected_sha256:
        raise ValueError("SHA256 không khớp; không giải nén.")
    verify_archive(partial, expected_md5, expected_size)
    os.replace(partial, target)
    return digest


def verify_archive(path, expected_md5=None, expected_size=None):
    import hashlib
    path = Path(path)
    if expected_size and path.stat().st_size != expected_size:
        raise ValueError(f"Kích thước ZIP {path.stat().st_size} != {expected_size}; giữ partial.")
    if expected_md5:
        digest = hashlib.md5(usedforsecurity=False)
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != expected_md5:
            raise ValueError("MD5 không khớp bản mirror công bố; không giải nén.")
    if not zipfile.is_zipfile(path):
        raise ValueError("ZIP không hợp lệ.")


def safe_extract(archive, destination, max_expanded_bytes=25 * 1024**3):
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError("Không ghi đè raw data đã có.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zipped:
        members = zipped.infolist()
        total = sum(x.file_size for x in members)
        if len(members) > 5000 or total > max_expanded_bytes:
            raise ValueError("ZIP vượt giới hạn file/dung lượng giải nén.")
        if total + 2 * 1024**3 > shutil.disk_usage(destination.parent).free:
            raise ValueError("Thiếu đĩa để giải nén an toàn.")
        seen = set()
        for member in members:
            path = PurePosixPath(member.filename)
            if (path.is_absolute() or ".." in path.parts or "\\" in member.filename or
                    ":" in member.filename or stat.S_ISLNK(member.external_attr >> 16) or
                    path.as_posix() in seen):
                raise ValueError("ZIP có đường dẫn, symlink hoặc tên trùng không an toàn.")
            seen.add(path.as_posix())
        staging = Path(tempfile.mkdtemp(prefix="phm-staging-", dir=destination.parent))
        try:
            for member in members:
                path = staging / member.filename
                if member.is_dir():
                    path.mkdir(parents=True, exist_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with zipped.open(member) as source, path.open("wb") as target:
                        shutil.copyfileobj(source, target, 1024 * 1024)
            os.replace(staging, destination)
        finally:
            if staging.exists():
                shutil.rmtree(staging)
    for path in destination.rglob("*"):
        path.chmod(0o555 if path.is_dir() else 0o444)
    destination.chmod(0o555)
    return len(members)


def import_bundle(archive, root, source, *, expected_md5=None, expected_size=None):
    """Validate user-authorized mirror bundle; never assert original-publisher identity."""
    root = Path(root)
    verify_archive(archive, expected_md5, expected_size)
    digest = sha256(archive)
    extracted = root / "extracted" / digest[:16]
    if not extracted.exists():
        safe_extract(archive, extracted)
    else:
        existing = root / "provenance.json"
        if existing.exists():
            provenance = read_json(existing)
            records = provenance.get("records", {})
            if (set(records) == set(RECORDS)
                    and all(records[r].get("archive_sha256") == digest
                            and records[r].get("source_url") == source
                            and (root/"raw"/r).is_dir() for r in RECORDS)):
                return provenance
        raise FileExistsError("Bundle đã giải nén; dùng provenance đã có, không ghi đè raw.")
    all_csv = list(extracted.rglob("*.csv"))
    mapping = {}
    for record in RECORDS:
        signals = [p for p in all_csv if (m := SIGNAL.fullmatch(p.name)) and "c"+m[1] == record]
        wear = [p for p in all_csv if p.name.lower() == record + "_wear.csv"]
        if not signals or len(wear) != 1:
            raise ValueError(f"Bundle thiếu tín hiệu/nhãn duy nhất cho {record}; không suy đoán mapping.")
        files = [*signals, *wear]
        if len({p.name for p in files}) != len(files):
            raise ValueError(f"Bundle chứa nhiều bản {record}; cần xác minh nguồn.")
        mapping[record] = files
    raw = root / "raw"
    if raw.exists() and any(raw.iterdir()):
        raise FileExistsError("Không ghi đè raw records đã có.")
    for record, files in mapping.items():
        directory = raw / record
        directory.mkdir(parents=True, exist_ok=True)
        for original in files:
            # Keep archive bytes intact and avoid a second multi-GB copy.
            os.link(original, directory / original.name)
        directory.chmod(0o555)
    provenance = {"dataset_kind": "PHM2010", "source_units": "um",
                  "units_authority": PHM_SOURCE, "retrieved_at": now(),
                  "source_kind": "user_authorized_mirror", "sample_rate_hz": 50000,
                  "archive_bytes": Path(archive).stat().st_size,
                  "mirror_md5_verified": expected_md5,
                  "checksum_notice": "Mirror checksum is not proof of identity with original PHM archive.",
                  "records": {record: {
                      "source_url": source, "original_publisher_entry": PHM_SOURCE,
                      "source_kind": "user_authorized_mirror", "retrieved_at": now(),
                      "archive_sha256": digest, "mirror_md5": expected_md5,
                      "archive_files_for_record": len(files),
                      "license_notes": "Mirror metadata reports CC BY 4.0; no independent raw redistribution license verification. Raw data excluded from Git/exports.",
                  } for record, files in mapping.items()}}
    write_json(root / "provenance.json", provenance)
    return provenance


def read_wear(path):
    frame = pd.read_csv(path)
    frame.columns = [str(x).strip().lower() for x in frame.columns]
    expected = ["cut", "flute_1", "flute_2", "flute_3"]
    if list(frame.columns) != expected:
        raise ValueError(f"Schema nhãn chưa xác minh: {list(frame.columns)}; cần {expected}.")
    values = frame.to_numpy(dtype=np.float64)
    finite(values, "Nhãn")
    if not len(values) or np.any(values[:, 1:] < 0):
        raise ValueError("Nhãn rỗng hoặc mòn âm.")
    if not np.all(values[:, 0] == np.floor(values[:, 0])):
        raise ValueError("cut_id nhãn không nguyên.")
    frame["cut"] = frame["cut"].astype(int)
    if frame["cut"].duplicated().any():
        raise ValueError("Nhãn cut bị trùng.")
    return frame.sort_values("cut")


def prepare(raw_root, provenance_path, output, *, fixture=False):
    raw_root, output = Path(raw_root), Path(output)
    provenance = read_json(provenance_path)
    kind = "synthetic_fixture" if fixture else "PHM2010"
    if provenance.get("dataset_kind") != kind:
        raise ValueError("Provenance không đúng chế độ; không dùng fixture như dữ liệu thật.")
    if provenance.get("source_units") != "um":
        raise ValueError("Chưa xác nhận đơn vị nhãn µm từ nguồn.")
    if set(provenance.get("records", {})) != set(RECORDS):
        raise ValueError("Cần provenance đầy đủ C1/C4/C6 trước khi tạo feature cache.")
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Không ghi đè cache; chọn thư mục output mới để audit lại.")
    output.mkdir(parents=True, exist_ok=True)
    audits, records = [], {}
    try:
        for record in RECORDS:
            origin = provenance["records"][record]
            required = ("source_url", "retrieved_at", "archive_sha256", "license_notes")
            if any(not origin.get(x) for x in required):
                raise ValueError(f"{record}: thiếu provenance {required}.")
            if not re.fullmatch(r"[a-f0-9]{64}", origin["archive_sha256"]):
                raise ValueError("Archive SHA256 phải là checksum thực đã tính.")
            base = raw_root / record
            if not base.is_dir():
                raise FileNotFoundError(f"Thiếu raw data: {base}")
            csvs = sorted(base.rglob("*.csv"))
            if any(path.is_symlink() for path in base.rglob("*")):
                raise ValueError("Raw data không được chứa symlink.")
            wear_files = [p for p in csvs if p.name.lower() == record + "_wear.csv"]
            if len(wear_files) != 1:
                raise ValueError(f"{record}: cần một file {record}_wear.csv.")
            labels = read_wear(wear_files[0]).set_index("cut")
            paths = {}
            for path in csvs:
                if path == wear_files[0]:
                    continue
                match = SIGNAL.fullmatch(path.name)
                if not match or "c" + match[1] != record:
                    raise ValueError(f"CSV tín hiệu không đúng record/schema tên: {path}")
                cut = int(match[2])
                if cut in paths:
                    raise ValueError("Trùng cut tín hiệu.")
                paths[cut] = path
            ids = sorted(paths)
            if not ids or ids != list(range(1, ids[-1] + 1)):
                raise ValueError(f"{record}: thiếu cut hoặc không bắt đầu tại cut 1.")
            if ids != list(labels.index):
                raise ValueError(f"{record}: tập cut_id tín hiệu và nhãn không khớp.")
            if len(ids) < 10:
                raise ValueError("Record không đủ 10 cut.")
            vectors, row_counts, hashes = [], [], {}
            for cut in ids:
                path = paths[cut]
                vector, rows = extract(path)
                digest = sha256(path)
                vectors.append(vector)
                row_counts.append(rows)
                hashes[str(path.relative_to(raw_root))] = digest
                audits.append({"cutter_id": record, "cut_id": cut, "rows": rows, "channels": 7,
                               "signal_path": str(path.relative_to(raw_root)), "signal_sha256": digest,
                               "label_schema": "cut,flute_1,flute_2,flute_3", "units": "um"})
            cache = output / (record + ".npz")
            y = labels[["flute_1", "flute_2", "flute_3"]].mean(axis=1).to_numpy()
            np.savez_compressed(cache, X=np.stack(vectors), y=y, cut_ids=np.array(ids),
                                flute_wear=labels.to_numpy(), rows=np.array(row_counts))
            records[record] = {"n_cuts": len(ids), "n_rows": int(sum(row_counts)),
                               "min_rows_per_cut": min(row_counts), "max_rows_per_cut": max(row_counts),
                               "wear_sha256": sha256(wear_files[0]), "signal_sha256": hashes,
                               "cache_sha256": sha256(cache), **origin}
        manifest = {"dataset_kind": kind, "created_at": now(), "feature_version": FEATURE_VERSION,
                    "feature_names": FEATURE_NAMES, "source_units": "um", "split": SPLIT,
                    "sample_rate_hz": 50000, "channels": list(CHANNELS),
                    "target": "mean(flute_1,flute_2,flute_3); no unit multiplication",
                    "records": records}
        manifest["fingerprint"] = data_fingerprint(manifest)
        pd.DataFrame(audits).to_csv(output / "audit.csv", index=False)
        # Written last: a partial extraction/cache must never appear ready.
        write_json(output / "feature_manifest.json", manifest)
        return manifest
    except Exception:
        # Leave diagnostic intermediates; absence of the manifest prevents use.
        raise


def prepared_manifest(directory, *, fixture=False):
    directory = Path(directory)
    path = directory / "feature_manifest.json"
    if not path.exists():
        raise FileNotFoundError(f"Chưa có dữ liệu đã audit: {path}. Chạy download/import rồi prepare.")
    manifest = read_json(path)
    expected = manifest.pop("fingerprint")
    if data_fingerprint(manifest) != expected:
        raise ValueError("Feature manifest bị thay đổi.")
    manifest["fingerprint"] = expected
    if manifest["dataset_kind"] != ("synthetic_fixture" if fixture else "PHM2010"):
        raise ValueError("Không dùng dữ liệu tổng hợp cho thí nghiệm PHM.")
    if (manifest["feature_names"] != FEATURE_NAMES or manifest["feature_version"] != FEATURE_VERSION
            or manifest["split"] != SPLIT or manifest["source_units"] != "um"):
        raise ValueError("Feature/split/units không phù hợp đặc tả.")
    return manifest


def load_record(directory, record, manifest):
    path = Path(directory) / (record + ".npz")
    if sha256(path) != manifest["records"][record]["cache_sha256"]:
        raise ValueError(f"Feature cache {record} đổi hash; từ chối dùng.")
    with np.load(path, allow_pickle=False) as cache:
        result = {key: cache[key] for key in ("X", "y", "cut_ids")}
    n = manifest["records"][record]["n_cuts"]
    if result["X"].shape != (n, 49) or result["y"].shape != (n,) or result["cut_ids"].shape != (n,):
        raise ValueError("Shape cache không đúng.")
    if not np.array_equal(result["cut_ids"], np.arange(1, n+1)):
        raise ValueError("Cut IDs không liên tiếp.")
    finite(result["X"], "Cached features")
    finite(result["y"], "Cached labels")
    return result
