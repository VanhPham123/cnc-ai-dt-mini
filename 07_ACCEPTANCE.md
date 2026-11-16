# Tiêu chí nghiệm thu
- Audit chứng minh đúng nhãn cut và units; lỗi missing/duplicate không bị bỏ qua âm thầm.
- Test bằng tiny synthetic fixtures (chỉ software tests): mean/std/RMS đúng, no NaN khi signal=0, sequence không vượt cutter, input chỉ đến cut hiện tại.
- Kiểm tra split disjoint; scaler chỉ fit train; test labels không tới predictor.
- Train save/load prediction giống trong tolerance; checkpoint resume trên tiny run hợp lệ.
- Replay và offline prediction giống cùng model/window; đổi cutter/reset không giữ history cũ; out-of-order xử lý rõ.
- Metrics kiểm tra bằng ví dụ số biết trước; CSV có số cut tương ứng và units.
- UI chạy thực, không ảnh tĩnh giả kết quả; missing model/data hiển thị hành động khắc phục.
- README có lệnh từ môi trường sạch; logs và config đủ tái hiện; chưa chạy test nào phải ghi chưa chạy.

Deliverables cần Codex tạo: mã nguồn, dependency lock, data audit, feature manifest, split JSON, train logs, best checkpoint/scaler, baseline+LSTM predictions/metrics, plots, UI, README tiếng Việt, report.md, PROJECT_STATE.md. Chỉ đưa artifact thực tồn tại vào báo cáo kết quả.
