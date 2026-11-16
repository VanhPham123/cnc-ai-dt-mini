# Kết quả hiện tại — CNC 3D và dữ liệu PHM thật

Đã có khung cảnh CNC tương tác: máy/bàn/phôi/dao/cảm biến tự dựng, xoay/zoom, popup lực, phát dữ liệu và so sánh wear AI với reference. Three.js0.160.1 được kiểm npm SRI/MIT, không cần nguồn CAD ngoài. Hình học/kích thước/chuyển động chỉ minh họa; không tái hiện quỹ đạo máy thật hoặc mô phỏng vật lý cắt gọt.

## Nguồn và audit
PHM Society2010 qua mirror do người dùng cho phép; file3329224892byte, MD5 khớp663f0980b9058a2c83a6bf110054215c. SHA256 tự tính6f0c7118770c73685861ecf6551baa07db5336f5d5c37f4d60083828f41d823a. Checksum này không chứng minh trùng archive PHM gốc. MỗiC1/C4/C6 có315cut,315nhãn3răng; tổng208659000hàng/7kênh hữu hạn, join cut_idđúng, rawreadonly.

Fx/Fy/Fz(N),ax/ay/az(g),AE-RMS(V),50kHz theo nguồn PHM. Wear10^-3mm=µm; targetmean3răng không nhân1000. Fxy là đại lượng tính sqrt(Fx²+Fy²), không là cảm biến mới hoặc đầu vào AI bổ sung.

## Thí nghiệm thực đã hoàn tất
Baseline fitC1/kiểmC4 trước smoke2epoch. Smoke wall4.38giây,peak~381MiB; dự toánfull13.73giây đủbudget. Full wall10.04giây,earlystop50/42/39epoch; chọn medium bằng C4MAE9.8532µm, đóng băng trước C6.

FinaltestC6 cùng306cut:

| Model | MAE µm | RMSE µm |
|---|---:|---:|
| Constant |31.8761|44.3146|
| Ridge |5.7666|7.5009|
| LSTM medium |44.4419|69.3576|

LSTM kém Ridge trênC6; giữ kết quả và không tune/chọn lại sau test. Một cutter validation chưa đủ chứng minh khái quát. Replay khớp offline; nhãn không vào AI. Chi tiết/provenance/checksums/lệnh/timing ở PHM_EXPERIMENT.md và các JSON actual.

## Xem bản 3D
Tải artifacts/cnc3d-offline.html và mở Chrome/Edge hỗ trợWebGL. Dữ liệu được tính trước bằng model đóng băng; HTML chỉ phát lại, không huấn luyện. Bản offline không mang rawwaveform; appStreamlit đọc raw để hiển thị waveform lấy mẫu thưa. Popup phân biệt thống kê toàncut, Fxy tính toán, AIestimate và measuredreference. Giá trị thiếu hiện—, không tự sinh tín hiệu.

Mã/model/cache/report được xuất riêng để khôi phục, raw/.venv/secrets không Git. Không mặc định tiến trình hoặc raw sống qua task mới. Hiện không có hosting public được xác minh.

## Giới hạn
Chưa liveCNC, camera, FEM, closedloop, RUL hay kiểm chứng hiệu quảkinhtế/tuổithọdao. Không dùng33.17/119.36µm của bàiSpringer làm kết quả nhóm; PHM khác thí nghiệmA–J. Đây là nguyên mẫu giáo dục dùng dữ liệu ghi sẵn, không là bản tái lập chính xác.
