# Kết quả PHM thực — mini CNC AI-enhanced Digital Twin

## Dữ liệu thực và nguồn

Tải bundle mirror PHM10_train.zip được người dùng cho phép, giữ trích dẫn PHM Society 2010. Kích thước 3.329.224.892 byte; MD5 mirror khớp `663f0980b9058a2c83a6bf110054215c`. SHA256 tự tính: `6f0c7118770c73685861ecf6551baa07db5336f5d5c37f4d60083828f41d823a`. Đây là checksum của bản đã dùng; không chứng minh đồng nhất với archive PHM gốc không còn tải được. Không tái phân phối raw.

ZIP 957 entry, giải nén 9.372.417.429 byte, CRC toàn bộ entry đã đọc đạt. C1/C4/C6 mỗi record 315 cut tín hiệu và 315 hàng nhãn, 3 răng; ghép đúng cut_id 1..315, không thiếu/trùng. Mọi CSV tín hiệu có 7 cột số hữu hạn. Tổng số hàng tín hiệu: C1 69.200.145, C4 70.319.816, C6 69.139.039. Raw read-only; chuẩn bị streaming 49 feature/cut.

Đơn vị theo mô tả nguồn PHM: Fx/Fy/Fz (N), ax/ay/az (g), AE-RMS (V), sampling 50 kHz/kênh. Raw CSV không có header đơn vị; mapping vật lý truy theo tài liệu nguồn, không tự suy ra từ con số. Nhãn sau cut theo 10^-3 mm = µm; target là mean ba răng, không nhân 1000. Đây là định nghĩa dự án, khác target của bài Springer.

## Quy trình và chọn mô hình

Train C1, validation C4, test C6; không random split hoặc fit scaler trên validation/test. Mean/Ridge fit C1 và kiểm C4 trước LSTM. Smoke small 2 epoch thật đạt; đây chỉ là kiểm thử kỹ thuật. Wall smoke 4,38 giây, hai epoch training 0,0901 / 0,0243 giây; dự toán 3×80 epoch khoảng 13,73 giây training, không là cam kết tốc độ CNC.

Ba cấu hình đều hoàn tất bằng early stopping: small 50 epoch, medium 42, regularized 39. Lượt full wall 10,04 giây; training times được ghi riêng trong experiment_actual.json. Chọn **medium** bằng C4 validation MAE 9,8532 µm; small 12,7153, regularized 10,7656. Ridge validation MAE 13,0515 µm. Checkpoint và selection được đóng băng trước khi đọc C6 đánh giá cuối. Không điều chỉnh cấu hình sau xem test.

## Đánh giá cuối C6

Chấm trên cùng 306 cut đủ history, cut 10..315. Chín cut đầu warmup, không có dự đoán LSTM.

| Mô hình đã đóng băng | Số cut | MAE (µm) | RMSE (µm) |
|---|---:|---:|---:|
| constant | 306 | 31.8761 | 44.3146 |
| ridge | 306 | 5.7666 | 7.5009 |
| lstm | 306 | 44.4419 | 69.3576 |

**LSTM kém hơn Ridge trên C6**, dù có validation C4 tốt hơn. Đây là kết quả phải báo; không đổi mô hình hoặc tham số để làm đẹp test. Một cutter validation chưa đủ chứng minh khả năng khái quát sang cutter khác. Không quy nguyên nhân cụ thể khi chưa có thí nghiệm độc lập; không gọi Ridge là model được chọn bằng test cho báo cáo chính. Giao diện cho phép so sánh ba bộ dự đoán đã đóng băng.

Không có dự đoán âm trong lượt này; code không clip về 0 khi chấm. Metrics đã tính lại từ CSV và khớp; replay LSTM khớp chính xác prediction offline trên cùng cửa sổ. Không lẫn nhãn đo vào Predictor/Event.

## Vai trò 3D, AI và Digital Twin

AI: 49 features × history 10 cut → ước tính mòn. Digital Twin: state/cut/source/run_id, kiểm thứ tự sự kiện, warmup và log. Giao diện CNC 3D mới là biểu diễn minh họa; quỹ đạo/animation không tái hiện chính xác máy thật vì không có tọa độ gia công/time-between-cuts. Fx/Fy/Fz hiển thị từ dữ liệu được đánh dấu số đo, khác ước tính AI.

Chưa live CNC, chưa camera đo, chưa vật lý tiếp xúc/cắt gọt, chưa điều khiển vòng kín hoặc RUL. Không suy ra tuổi thọ dao/hiệu quả kinh tế/độ trễ xưởng. Không so trực tiếp với 33.17/119.36 µm hoặc tuyên bố tái lập bài Springer; dữ liệu/thí nghiệm khác.

## Artifact thực

- `data/derived/feature_manifest.json`, audit và cache — local, không Git.
- `artifacts/phm2010/`: baseline/scaler, smoke/full histories, checkpoints best/last, selection, evaluation metrics/predictions, replay CSV/log.
- `reports/data_audit_summary.json`, `reports/smoke_actual.json`, `reports/experiment_actual.json`: báo cáo nhỏ có checksum/lệnh/timing.
- Các artifact huấn luyện phải xuất ZIP riêng để tải/khôi phục; không giả định process hoặc raw data sống qua task mới.
