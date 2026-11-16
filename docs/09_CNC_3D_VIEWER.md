# Khung cảnh CNC 3D cho học tập

Người dùng yêu cầu thêm không gian CNC 3D sau MVP bảng theo dõi. Đây là mở rộng giao diện; không đổi dataset, target, split, model hoặc quy trình đánh giá trong docs/01–08.

## Dùng để làm gì?

Quan sát máy, chọn dao/phôi/cảm biến, mở thông số lực và xem trạng thái mòn theo cut. Kéo/zoom để hiểu vị trí tương đối. Phát dữ liệu theo số cut khác với nút quay dao minh họa. Các hình khối/animation không đo được từ PHM nên không tuyên bố tái dựng quỹ đạo gia công thực.

## Nguồn hình và dữ liệu

- Hình học do mã dự án tạo bằng các mesh cơ bản: không cần tải CAD, không sao chép hình học máy hãng.
- Renderer Three.js 0.160.1, MIT; gói npm đã kiểm SHA512 SRI. LICENSE/provenance trong web/vendor/. HTML tự chứa thư viện, không gọi CDN khi xem.
- Dữ liệu: PHM Society 2010 qua mirror do người dùng cho phép. Bundle MD5 khớp, SHA256 tự tính trong reports/data_audit_summary.json. Đây không phải checksum xác nhận đồng nhất archive PHM gốc.
- Mọi lực hiển thị là số đo hoặc thống kê từ ba cột Fx/Fy/Fz (N) đã audit. Cột khác vẫn thuộc 7 kênh gốc; không thêm Fxy vào 49 đầu vào AI.

## Phân biệt đại lượng

Fx/Fy/Fz có mean/RMS/min/max trên toàn cut. Waveform cloud lấy tối đa 1200 mẫu tại các hàng thật, chỉ phục vụ quan sát; trục ngang là sample_index trong cut, không phải quỹ đạo hoặc thời gian giữa cut.

Fxy từng mẫu = sqrt(Fx²+Fy²). Thống kê mean/min/max Fxy phải tính từ từng mẫu, không suy từ mean/min/max từng trục. Riêng RMS(Fxy)=sqrt(RMS(Fx)²+RMS(Fy)²) nên offline có thể tính đúng từ cache; thống kê khác chưa có sẽ hiện “—”.

AI ước tính và mòn đo tham chiếu hiển thị riêng. Tham chiếu không vào Event/Predictor. Chín cut đầu warmup. HTML có thể phát kết quả AI đã tính bằng checkpoint đóng băng; đó không phải huấn luyện trong trình duyệt.

## Giới hạn

Không live CNC, không camera, không lực tiếp xúc mô phỏng/FEM, không removal vật liệu được kiểm chứng. Kích thước tương đối/animation chỉ giúp thuyết trình; không dùng làm bản vẽ hoặc thông số vận hành. Không suy hiệu quả kinh tế/tuổi thọ dao.

LSTM được chọn bằng C4 nhưng test C6 kém Ridge; giữ kết quả đó trong báo cáo. Không đổi tham số hoặc chọn lại theo test để làm cảnh 3D có số đẹp.
