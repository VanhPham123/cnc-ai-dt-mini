# Kiến trúc phần mềm
Các module dự kiến:
src/data: source manifest, audit, raw loader, feature cache
src/features: feature definitions and scaler
src/models: baseline, LSTM
src/training: train, select, checkpoint/resume
src/evaluation: metrics, plots, frozen-test report
src/twin: ToolTwin state, event validation, event log
src/replay: causal adapter and speed control
app.py: Streamlit UI
scripts: prepare, train, evaluate, replay entry points

ToolTwin state: cutter_id, cut_id, mode='recorded_data_replay', estimated_wear_um (nullable), model_id, last_event_id, processed_at, source_record, data_status, optional_user_threshold_um. Chưa đủ lịch sử thì estimate=null, status=warming_up.
Event: id, cutter_id, cut_id, features, source_hash. Chống trùng id, từ chối out-of-order hoặc reset có chủ ý và log. Đổi cutter phải reset history. Restart replay reset state; giữ log cũ dưới run_id riêng.
Không có timestamp vật lý cho khoảng giữa cut thì dùng cut_index làm trục; không tạo giả timeline gia công thực. UI ghi tốc độ phát lại, không gọi đó là tốc độ máy.

UI tiếng Việt: nguồn dữ liệu + chế độ replay luôn hiển thị; chọn cutter/model; play/pause/reset/speed; đồ thị tín hiệu/feature; estimated wear; reference wear trong panel đánh giá riêng; RMSE/MAE của các cut đã replay có nhãn, không hiển thị tương lai; trang cấu hình và provenance.
Ngưỡng wear là tùy chọn người dùng, hiển thị “ngưỡng minh họa”. Không tự áp 300 µm của bài Springer cho PHM. Không tự hành động lên CNC.
