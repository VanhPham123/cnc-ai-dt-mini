"""Vietnamese replay interface. Start: python -m streamlit run app.py."""
from __future__ import annotations

from dataclasses import asdict
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from cncdt.common import read_json, sha256
from cncdt.data import load_record, prepared_manifest
from cncdt.evaluation import metrics
from cncdt.model import frozen_predictor
from cncdt.twin import Event, ToolTwin
from cncdt.scene import scene_html
from cncdt.telemetry import empty_scene, force_snapshot
from cncdt.comparison import build_comparison

st.set_page_config(page_title="Phòng thí nghiệm CNC 3D", page_icon="⚙️", layout="wide")
st.title("Phòng thí nghiệm CNC 3D")
st.caption("Máy 3D minh họa · tín hiệu gia công ghi sẵn phát lại · không kết nối hoặc điều khiển CNC thật")

with st.expander("Hiểu AI và Digital Twin để thuyết trình", expanded=False):
    st.markdown(
        "**AI ước tính:** tín hiệu lực, rung, phát xạ âm → 49 đặc trưng/cut → cửa sổ 10 cut → mòn ước tính (µm).\n\n"
        "**Digital Twin cập nhật:** nhận từng cut đúng thứ tự, lưu trạng thái riêng của dao và nguồn dữ liệu. "
        "Đổi dao hoặc đặt lại sẽ bắt đầu history mới.\n\n"
        "**Mòn đo thực** là giá trị tham chiếu để đánh giá; không đưa vào đầu vào AI. "
        "Tốc độ phát lại không phải tốc độ máy CNC."
    )

fixture = os.getenv("CNC_DT_SOFTWARE_TEST") == "1"
if fixture:
    st.warning("KIỂM THỬ PHẦN MỀM BẰNG DỮ LIỆU TỔNG HỢP — không phải dữ liệu PHM hoặc kết quả khoa học.")

with st.sidebar:
    st.header("Điều khiển thí nghiệm")
    with st.expander("Thiết lập tệp · nâng cao"):
        prepared_path = st.text_input("Thư mục dữ liệu đã audit", os.getenv("CNC_DT_PREPARED", str(ROOT/"data/derived")))
        run_path = st.text_input("Thư mục thí nghiệm đã đóng băng", os.getenv("CNC_DT_RUN_DIR", str(ROOT/"artifacts/phm2010")))
        raw_path = st.text_input("Thư mục tín hiệu gốc", os.getenv("CNC_DT_RAW", str(ROOT/"data/raw")))
    model_name = st.selectbox("Bộ ước tính", ["lstm", "ridge", "constant"],
                             format_func=lambda x: {"lstm": "LSTM đã chọn bằng validation",
                                                    "ridge": "Đối chứng Ridge",
                                                    "constant": "Đối chứng trung bình train"}[x])
    cutter = st.selectbox("Dao phát lại", ["c6", "c4", "c1"],
                          index=0 if (Path(run_path)/"selection.json").exists() else 2,
                          format_func=lambda x: {"c6": "C6 · test đã đánh giá cuối",
                                                 "c4": "C4 · validation", "c1": "C1 · train"}[x])
    speed = st.slider("Tốc độ phát lại (cut/giây)", .25, 5.0, 1.0, .25)
    st.caption("Không phải tần số lấy mẫu hay tốc độ gia công thực.")


@st.cache_data(show_spinner=False, max_entries=16)
def cached_force(prepared, raw, cutter_id, cut_id, dataset_id, is_fixture):
    return force_snapshot(prepared, raw, cutter_id, cut_id, fixture=is_fixture)


@st.cache_data(show_spinner=False, max_entries=3)
def cached_comparison(prepared, run_dir, predictions_digest, is_fixture):
    return build_comparison(prepared, run_dir, fixture=is_fixture)


def show_scene(manifest=None, record=None, index=None, estimate=None, reference=None):
    if manifest is not None and record is not None and index is not None:
        cut_id = int(record["cut_ids"][index])
        try:
            payload = cached_force(prepared_path, raw_path, cutter, cut_id,
                                   manifest["fingerprint"], fixture)
        except (ValueError, OSError) as error:
            payload = empty_scene(f"Không dùng telemetry chưa xác minh: {error}")
        payload["estimated_wear_um"] = estimate
        payload["reference_wear_um"] = reference
    else:
        payload = empty_scene("Hình học và chuyển động máy chỉ minh họa. Chưa phát dữ liệu; không tạo thông số lực giả.")
    if manifest is not None and cutter == "c6" and (Path(run_path)/"evaluation/predictions.csv").exists():
        try:
            payload["training_comparison"] = cached_comparison(
                prepared_path,run_path,sha256(Path(run_path)/"evaluation/predictions.csv"),fixture)
        except (ValueError, OSError, KeyError) as error:
            payload["source_note"] += f" Chưa dùng so sánh chưa xác minh: {error}"
    components.html(scene_html(payload), height=850, scrolling=True)


manifest, record = None, None
try:
    manifest = prepared_manifest(prepared_path, fixture=fixture)
    if cutter == "c6" and not (Path(run_path)/"evaluation/metrics.json").exists():
        raise ValueError("Cần hoàn thành đánh giá test đã đóng băng trước khi replay C6.")
    record = load_record(prepared_path, cutter, manifest)
    selection = read_json(Path(run_path)/"selection.json")
    if manifest["fingerprint"] != selection["dataset_fingerprint"]:
        raise ValueError("Dữ liệu không cùng fingerprint với mô hình đã chọn.")
    predictor = frozen_predictor(run_path, model_name, fixture=fixture)
except (ValueError, FileNotFoundError, KeyError, OSError) as error:
    if record is not None:
        st.info("Đã có tín hiệu được audit. Bạn có thể xem lực trên máy 3D; ước tính AI chờ mô hình đã đóng băng.")
        selected_cut = st.slider("Lượt cắt để xem tín hiệu", 1, len(record["cut_ids"]), 1)
        show_scene(manifest, record, selected_cut-1)
    else:
        show_scene()
        st.error(f"Chưa có dữ liệu/mô hình hợp lệ để phát lại: {error}")
    source_path = ROOT/"reports/source_access.json"
    if source_path.exists():
        st.warning(read_json(source_path).get("summary", "Nguồn dữ liệu đang được kiểm tra."))
    st.subheader("Cách chuẩn bị dữ liệu thực")
    st.markdown(
        "Chạy các lệnh dưới đây trong terminal tại thư mục gốc repository. "
        "Dừng và xử lý lỗi nguồn/schema trước khi huấn luyện. Không có chế độ tự thay dữ liệu thật bằng dữ liệu giả."
    )
    st.code("""source .venv/bin/activate
python scripts/cnc.py download
python scripts/cnc.py prepare
python scripts/cnc.py baseline
python scripts/cnc.py smoke
# Xem thời gian smoke và dự toán trước lượt đầy đủ
python scripts/cnc.py train
python scripts/cnc.py evaluate
python scripts/cnc.py replay
python scripts/cnc.py report""", language="bash")
    report_path = ROOT/"reports/index.html"
    if report_path.exists():
        st.download_button("Tải báo cáo HTML hiện tại", report_path.read_bytes(),
                           file_name="bao-cao-cnc.html", mime="text/html")
    st.info("Chưa có chỉ số thực nghiệm để hiển thị. HTML là báo cáo độc lập, không là website đã triển khai.")
    st.stop()

st.info("Nguồn: PHM Society · bản tải mirror được ghi trong provenance · đơn vị wear: µm · chế độ: recorded_data_replay")
if fixture:
    st.caption("Mọi số dưới đây chỉ dùng kiểm tra hành vi phần mềm.")

asset_key = (str(Path(prepared_path).resolve()), str(Path(run_path).resolve()), cutter, model_name,
             manifest["fingerprint"], sha256(Path(run_path)/"selection.json"))
if st.session_state.get("asset_key") != asset_key:
    st.session_state.asset_key = asset_key
    st.session_state.twin = ToolTwin(predictor, cutter, Path(run_path)/"replay_logs")
    st.session_state.index = 0
    st.session_state.playing = False
    st.session_state.step_requested = False
    st.session_state.rows = []

columns = st.columns(4)
finished = st.session_state.index >= len(record["cut_ids"])
if columns[0].button("Phát", disabled=finished):
    st.session_state.playing = True
if columns[1].button("Tạm dừng"):
    st.session_state.playing = False
if columns[2].button("Lượt cắt tiếp theo", disabled=finished):
    st.session_state.playing = False
    st.session_state.step_requested = True
if columns[3].button("Đặt lại"):
    st.session_state.twin.reset(cutter)
    st.session_state.index = 0
    st.session_state.playing = False
    st.session_state.step_requested = False
    st.session_state.rows = []


@st.fragment(run_every=(1.0/speed) if st.session_state.playing else None)
def replay_panel():
    index = st.session_state.index
    if (st.session_state.playing or st.session_state.step_requested) and index < len(record["X"]):
        cut_id = int(record["cut_ids"][index])
        event = Event(f"{manifest['fingerprint']}:{cutter}:{cut_id}", cutter, cut_id,
                      manifest["fingerprint"], record["X"][index])
        state = st.session_state.twin.process(event)
        # Reference is attached only AFTER AI/Twin processing, outside Event/Predictor.
        st.session_state.rows.append({"cut_id": cut_id, "AI ước tính (µm)": state.estimated_wear_um,
                                      "Mòn đo thực (µm)": float(record["y"][index])})
        st.session_state.index += 1
        st.session_state.step_requested = False
    state = st.session_state.twin.state
    # 3D is the primary view; values shown here come only from the current
    # already-replayed cut, never from future reference labels.
    show_scene(manifest, record, st.session_state.index-1 if st.session_state.index else None,
               state.estimated_wear_um,
               float(record["y"][st.session_state.index-1]) if st.session_state.index else None)
    st.progress(st.session_state.index/len(record["X"]),
                text=f"Đã phát {st.session_state.index}/{len(record['X'])} lượt cắt")
    a, b, c, d = st.columns(4)
    a.metric("Dao / cut hiện tại", f"{cutter.upper()} / {state.cut_id}")
    b.metric("AI ước tính mòn (µm)", "—" if state.estimated_wear_um is None else f"{state.estimated_wear_um:.2f}")
    frame = pd.DataFrame(st.session_state.rows)
    eligible = frame.dropna(subset=["AI ước tính (µm)"]) if len(frame) else frame
    if len(eligible):
        current_scores = metrics(eligible["Mòn đo thực (µm)"], eligible["AI ước tính (µm)"])
        c.metric("MAE đã phát (µm)", f"{current_scores['mae_um']:.2f}")
        d.metric("RMSE đã phát (µm)", f"{current_scores['rmse_um']:.2f}")
        st.caption(f"Chỉ tính trên {len(eligible)} cut đã phát và đủ history, không dùng cut tương lai.")
    else:
        c.metric("MAE đã phát (µm)", "—")
        d.metric("RMSE đã phát (µm)", "—")
        st.info(f"Đang tích lũy history: cần {predictor.length} cut; chín cut đầu chưa có ước tính.")
    if len(frame):
        st.subheader("Mòn ước tính và giá trị đo tham chiếu")
        st.line_chart(frame, x="cut_id", y=["AI ước tính (µm)", "Mòn đo thực (µm)"])
        st.caption("Trục ngang là số thứ tự cut; không tạo thời gian gia công vật lý giả.")
        st.subheader("Tóm tắt tín hiệu của cut hiện tại")
        st.dataframe(pd.DataFrame([state.feature_summary]), hide_index=True)
    with st.expander("Trạng thái Digital Twin và provenance"):
        st.json(asdict(state))
        st.caption(f"Run ID: {st.session_state.twin.run_id}. processed_at là thời điểm phần mềm xử lý; inference_ms không là độ trễ CNC thật.")
    if st.session_state.index >= len(record["X"]):
        st.success("Đã phát hết record. Có thể đặt lại; log cũ được giữ theo run ID.")
        if st.session_state.playing:
            st.session_state.playing = False
            st.rerun()


replay_panel()
with st.expander("Cấu hình, split và nguồn tham khảo"):
    st.json({"split": manifest["split"], "feature_version": manifest["feature_version"],
             "target": manifest["target"], "source_units": manifest["source_units"],
             "records": {name: {"n_cuts": value["n_cuts"], "source_url": value["source_url"],
                               "archive_sha256": value["archive_sha256"]}
                         for name, value in manifest["records"].items()}})
    st.markdown("Bài Springer S1 là tham khảo phương pháp; thí nghiệm PHM khác dữ liệu và target. "
                "Không tuyên bố tái lập hoặc dùng kết quả bài báo làm kết quả của nhóm.")
