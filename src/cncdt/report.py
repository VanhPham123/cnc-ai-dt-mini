"""Portable HTML/report and download bundles without raw data."""
from __future__ import annotations

import html
import os
from pathlib import Path
import subprocess
import zipfile

from .common import now, read_json, sha256, write_json


def render_report(output, run_dir=None, *, source_report="reports/source_access.json"):
    output = Path(output)
    source = read_json(source_report) if Path(source_report).exists() else {}
    result_path = Path(run_dir)/"evaluation/metrics.json" if run_dir else None
    if result_path and result_path.exists():
        from .evaluation import verified_evaluation
        result = verified_evaluation(run_dir)
    else:
        result = None
    real = bool(result and result["scientific_result"])
    title = "Nguyên mẫu AI-enhanced Digital Twin giám sát mòn dao"
    status = "Đã có kết quả PHM được kiểm tra" if real else "Chưa có kết quả thực nghiệm PHM"
    table = "<p>Không hiển thị chỉ số mô hình khi chưa có đánh giá dữ liệu thực hợp lệ.</p>"
    if real:
        table = "<table><tr><th>Mô hình</th><th>Số cut</th><th>MAE (µm)</th><th>RMSE (µm)</th></tr>"
        for name, values in result["models"].items():
            table += (f"<tr><td>{html.escape(name)}</td><td>{values['n_samples']}</td>"
                      f"<td>{values['mae_um']:.4f}</td><td>{values['rmse_um']:.4f}</td></tr>")
        table += "</table>"
    # A figure is generated only from actual real-data predictions.
    plot = ""
    if real:
        import base64
        import io
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib import pyplot as plt
        import pandas as pd
        frame = pd.read_csv(result_path.parent/"predictions.csv")
        fig, ax = plt.subplots(figsize=(9, 4))
        for name, rows in frame.groupby("model_id"):
            ax.plot(rows.cut_id, rows.y_pred_um, label=name)
        rows = frame[frame.model_id == "lstm"]
        ax.plot(rows.cut_id, rows.y_true_um, label="Measured reference", color="black")
        ax.set(xlabel="Cut index (not physical time)", ylabel="Wear (µm)")
        ax.legend()
        fig.tight_layout()
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", dpi=140)
        output.parent.mkdir(parents=True, exist_ok=True)
        (output.parent/"predicted_vs_measured.png").write_bytes(buffer.getvalue())
        plt.close(fig)
        encoded = base64.b64encode(buffer.getvalue()).decode()
        plot = f'<img style="width:100%" alt="Dự đoán và mòn đo thực trên C6" src="data:image/png;base64,{encoded}">'
    source_text = html.escape(source.get("summary", "Xem source_access.json và provenance của dữ liệu."))
    text = f"""<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>body{{font:17px/1.6 system-ui,sans-serif;max-width:1000px;margin:40px auto;padding:0 24px;color:#183043;background:#f5f7fa}}
h1{{line-height:1.2}}section{{background:white;padding:24px;border-radius:14px;margin:20px 0}}
.status{{background:#e9f2ff;padding:16px;border-left:5px solid #276db0}}
.flow{{display:flex;gap:10px;flex-wrap:wrap}}.flow span{{background:#edf3f7;border-radius:8px;padding:12px}}
table{{border-collapse:collapse;width:100%}}th,td{{padding:10px;text-align:left;border-bottom:1px solid #d9e1e8}}
code{{background:#edf3f7;padding:3px 6px}}a{{color:#155d96}}</style>
<h1>{title}</h1><p>Nguyên mẫu giáo dục • dữ liệu gia công ghi sẵn phát lại • CPU</p>
<p class="status">{status}. Không kết nối hoặc điều khiển máy CNC thật.</p>
<section><h2>Chương trình giải quyết việc gì?</h2>
<p>AI ước tính độ mòn dao từ tín hiệu lực, rung và phát xạ âm. Digital Twin lưu trạng thái riêng của dao,
nhận từng lượt cắt theo thứ tự, cập nhật ước tính và theo dõi nguồn dữ liệu. Không có phép đo camera trực tiếp.</p>
<div class="flow"><span>Tín hiệu đã ghi</span><span>49 đặc trưng / cut</span><span>AI dự đoán mòn</span>
<span>Trạng thái dao</span><span>Giao diện replay</span></div>
<p>Nhãn đo thực đi vào bộ đánh giá riêng, không đi vào đầu vào AI.</p></section>
<section><h2>Dữ liệu và nguồn</h2><p>{source_text}</p>
<p>Trích dẫn: PHM Society, 2010 CNC milling data challenge.
<a href="https://phmsociety.org/phm_competition/2010-phm-society-conference-data-challenge/">Trang nguồn</a>.
Bản tải từ mirror phải được ghi rõ; MD5 mirror và SHA256 tự tính không chứng minh đồng nhất với archive gốc không còn tải được.</p>
<p>7 kênh: Fx/Fy/Fz (N), ax/ay/az (g), AE-RMS (V); nguồn mô tả 50 kHz/kênh.
Wear sau cut có đơn vị 10⁻³ mm = µm. Target dự án: trung bình ba răng, không nhân thêm 1000.</p></section>
<section><h2>Phương pháp và chống rò rỉ dữ liệu</h2>
<p>Train C1, validation C4, test C6. Scaler chỉ fit C1. Mỗi cut tạo 7 thống kê cho mỗi kênh:
mean, std (ddof=0), RMS, max, min, P2P, crest tuyệt đối. Cửa sổ gồm 10 cut cùng dao,
kết thúc tại cut cần dự đoán; không nhìn tương lai.</p>
<p>Đối chứng: mean train và Ridge alpha=1. LSTM một lớp, đầu ra bước cuối → Linear → ReLU →
Dropout → Linear; học bằng MAE và Adam. Chọn một trong ba cấu hình bằng validation, đóng băng trước khi mở test.
Smoke 2 epoch là kiểm thử kỹ thuật, không là kết quả cuối.</p></section>
<section><h2>Kết quả thực tế</h2>{table}{plot}</section>
<section><h2>AI và Digital Twin khác nhau thế nào?</h2>
<p>AI là bộ dự đoán: features → estimated_wear_um. Digital Twin là lớp trạng thái:
cutter_id, cut_id, model_id, nguồn, trạng thái warmup, thời điểm phần mềm xử lý và lịch sử cập nhật.
Chín cut đầu chưa đủ cửa sổ nên chưa có ước tính. Đổi dao/reset sẽ xóa history đang dùng, giữ log cũ theo run_id.
Từ chối event trùng, thiếu hoặc sai thứ tự. Tốc độ replay không phải tốc độ máy.</p></section>
<section><h2>Giới hạn và cách thuyết trình trung thực</h2>
<p>Chỉ ba cutter; split theo cutter hạn chế khả năng khái quát. Ước tính wear sau cut, chưa phải tuổi thọ còn lại.
Replay không chứng minh độ trễ thực trong xưởng, tiết kiệm chi phí, kéo dài tuổi thọ dao hay điều khiển vòng kín.
Bài Springer S1 là tham khảo phương pháp, dùng thí nghiệm khác; không tuyên bố tái lập và không dùng
33.17/119.36 µm làm kết quả của dự án này. Dự đoán âm được báo, không tự cắt về 0 khi chấm điểm.</p>
<p>Đây là báo cáo HTML độc lập; việc mở báo cáo không đồng nghĩa đã triển khai website.</p></section>
<footer>Tạo từ trạng thái thực tại {html.escape(now())}. Chi tiết: PROJECT_STATE.md và reports/.</footer></html>"""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text)
    return output


def allowed_run_artifact(relative):
    parts = relative.parts
    if len(parts) == 1:
        return parts[0] in {"scaler.json", "baselines.json", "selection.json", "baseline_summary.json",
                            "smoke_summary.json", "full_summary.json", "replay.csv", "replay.metrics.json"}
    if len(parts) == 3 and parts[0] in ("smoke", "full"):
        return parts[2] in {"last.pt", "best.pt", "status.json", "history.json"}
    if len(parts) == 2 and parts[0] == "evaluation":
        return parts[1] in {"intent.json", "metrics.json", "predictions.csv"}
    if len(parts) == 2 and parts[0] == "replay_logs":
        import re
        return re.fullmatch(r"[0-9a-f-]{36}\.jsonl", parts[1]) is not None
    return False


def _write_bundle(destination, run_dir=None, prepared=None):
    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
    included = []
    frozen_verified = False
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for relative in tracked:
            if relative and (root/relative).is_file():
                if (root/relative).is_symlink():
                    raise ValueError("Không xuất source symlink trỏ ngoài checkout.")
                if relative.startswith((".venv/", "data/", "checkpoints/", ".env")):
                    raise ValueError("Tracked runtime/raw file; từ chối xuất.")
                bundle.write(root/relative, "source/"+relative)
                included.append("source/"+relative)
        for directory, prefix in ((Path(run_dir) if run_dir else None, "run"),
                                  (Path(prepared) if prepared else None, "prepared")):
            if directory and directory.exists():
                if prefix == "prepared":
                    from .data import load_record, prepared_manifest
                    manifest = prepared_manifest(directory)
                    for record in ("c1", "c4", "c6"):
                        load_record(directory, record, manifest)
                elif not (any((directory/name).exists() for name in (
                        "selection.json", "smoke_summary.json", "full_summary.json"))
                        or any(directory.glob("smoke/*/last.pt"))
                        or any(directory.glob("full/*/last.pt"))):
                    # Only recognized experiment directories, not arbitrary raw folders.
                    continue
                elif (directory/"selection.json").exists():
                    from .model import frozen_predictor
                    selection = read_json(directory/"selection.json")
                    frozen_predictor(directory, fixture=selection["dataset_kind"] == "synthetic_fixture")
                    frozen_verified = True
                    if (directory/"evaluation/metrics.json").exists():
                        from .evaluation import verified_evaluation
                        verified_evaluation(directory)
                for path in sorted(directory.rglob("*")):
                    relative = path.relative_to(directory)
                    if prefix == "run" and not allowed_run_artifact(relative):
                        continue
                    if path.is_symlink():
                        raise ValueError("Không xuất symlink trỏ tới artifact ngoài thư mục.")
                    if prefix == "prepared" and relative.as_posix() not in {
                            "feature_manifest.json", "audit.csv", "c1.npz", "c4.npz", "c6.npz"}:
                        continue
                    if path.is_file() and path.suffix in (".json", ".jsonl", ".pt", ".npz", ".csv", ".png"):
                        bundle.write(path, prefix+"/"+path.relative_to(directory).as_posix())
                        included.append(prefix+"/"+path.relative_to(directory).as_posix())
    with zipfile.ZipFile(destination) as check:
        if check.testzip() is not None or sorted(check.namelist()) != sorted(included):
            raise ValueError("Export ZIP không qua kiểm tra CRC/nội dung.")
    result = {"path": str(destination), "sha256": sha256(destination),
              "entries": len(included), "raw_data_included": False, "created_at": now(),
              "frozen_model_included": frozen_verified, "included_files": included,
              "notice": "Partial/smoke checkpoints, if included, are for resume only, not final experimental results."}
    return result


def export_bundle(destination, run_dir=None, prepared=None):
    """Only publish the local ZIP after all checks succeed."""
    destination = Path(destination).resolve()
    temporary = destination.with_name(destination.name + ".partial")
    if destination.exists() or temporary.exists():
        raise FileExistsError("Không ghi đè gói đã có; chọn tên output mới.")
    try:
        result = _write_bundle(temporary, run_dir, prepared)
        os.replace(temporary, destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    result["path"] = str(destination)
    write_json(destination.with_suffix(".manifest.json"), result)
    return result
