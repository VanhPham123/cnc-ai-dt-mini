# Mốc giao diện định lượng và CNC minh họa — 17/11/2026

Đã tích hợp công thức từ PDF, thông tin đầu vào PHM/A–J và đồ thị LSTM epoch 0 so với checkpoint đã học. Bản offline có 315 cut C6, 306 dự đoán đã đóng băng; không cần Python hoặc truy cập GitHub để xem. Không huấn luyện mới trong mốc giao diện này.

## Đọc số liệu khi trình bày

| Trạng thái, cùng 306 cửa sổ C6 | MAE (µm) | RMSE (µm) |
| --- | ---: | ---: |
| LSTM epoch 0, seed 42 | 132,4985 | 137,9116 |
| LSTM medium, học C1/chọn C4 | 44,4419 | 69,3576 |
| Ridge đối chứng đã đóng băng | 5,7666 | 7,5009 |

Trọng số đã học cải thiện so với epoch 0, nhưng LSTM vẫn kém Ridge trên dao C6. Epoch 0 dùng cùng scaler fit C1 và kiến trúc đã chọn, không phải hệ thống chưa tiếp xúc bất cứ dữ liệu nào. C6 đã được mở trước mốc này: so sánh bổ sung là hồi cứu, không phải test độc lập mới. Không chọn seed, kiến trúc, checkpoint hoặc điều chỉnh bằng C6. Dấu vết hash và ba dự đoán âm epoch 0 nằm trong `training_comparison.json`; kết quả thí nghiệm ban đầu giữ nguyên.

PHM có bảy kênh, 49 đặc trưng/cut, cửa sổ 10 cut. Nhãn mòn trung bình ba răng là mục tiêu/tham chiếu; không đi vào đầu vào AI. AI thực hiện ánh xạ đặc trưng → wear. Digital Twin cập nhật trạng thái và trình bày từng cut theo thứ tự. Công thức mean/std/RMS/P2P/Fxy/MAE/RMSE giải thích tín hiệu và sai số; chúng không thay thế mô hình ước tính wear.

Bảng 3 A–J được đối chiếu bài DOI10.1007/s10845-025-02606-4, PDF gốc trang tạp chí1502. URL Springer trực tiếp bị proxy403; bản PDF trong `references` được dùng để xác minh. Chỉ có tham số điều kiện cắt A–J, chưa có tín hiệu/nhãn gốc. Chưa thể huấn luyện hoặc tạo kết quả trước/sau A–J từ bảng này. PHM là thí nghiệm khác, không coi 33,17/119,36µm của bài là kết quả của chương trình.

## Tương tác mới và kết quả kiểm tra

- Quét minh họa mở hình dao phóng to; mỗi click tiến 1/5/10 cut đã ghi. Hình ưu tiên wear tham chiếu, thiếu mới dùng AI, nguồn hiện trên bảng. Hình biến dạng và hệ số4× không tái dựng vùng mòn thật hoặc tạo phép đo camera.
- Dao đi theo biên dạng trái tim; các ô phôi hạ chiều cao tạo rãnh. Một chu kỳ tác động636/1976ô. Dừng/tiếp tục hoạt động; thay phôi bị khóa trước hoàn tất. Hai chu kỳ thay phôi đã kiểm tra, PHM vẫn giữ nguyên cut. Không mô phỏng cắt rời/phoi, thể tích, lực tiếp xúc hoặc thời gian CNC vật lý.
- 73 kiểm thử phần mềm đạt. Chromium/WebGL: không lỗi JavaScript, không yêu cầu mạng ngoài; kiểm cut1 không metric, cut10 có218978mẫu/FxyRMS8,506N, cut315 khớp MAE/RMSE đã xuất; bảng A–J10hàng; hai mức hình mòn tăng theo reference ở cut20/cut261. Chi tiết `interactive_validation.json`, `software_validation.json`.
- Bốn tệp tính toán lõi và checkpoint/predictions đã đóng băng giữ nguyên. PDF gốc/bản dịch không sửa. Raw, checkpoint lớn, môi trường Python và khóa không vào Git.

## Mở và khôi phục

Tải `artifacts/cnc3d-formulas-heart-learning.html`, mở Chrome/Edge: **Phát dữ liệu → Nhãn chi tiết · quét mòn → Về máy CNC → Cắt trái tim → Thay phôi mới**. Cuộn xuống xem công thức, nguồn đầu vào và so sánh trước/sau. HTML có manifest SHA256, không chứa waveform thô. Đây là tệp offline, chưa phải website được triển khai.

ZIP `artifacts/cnc-formulas-heart-learning.zip` chứa mã, báo cáo, checkpoint/scaler và cache nhỏ; không raw. Khôi phục theo README rồi chạy `scripts/export_comparison.py`, `scripts/export_3d.py` hoặc Streamlit. Tải đúng archive mirror để audit lại raw; MD5 mirror/SHA256 tự tính không chứng minh trùng archive chính thức. Xem docs10/11 và PHM_EXPERIMENT.md để thuyết trình đầy đủ.
