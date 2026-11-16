# Báo cáo triển khai mini CNC AI-enhanced Digital Twin

## Kết quả thực tế

Đã có mã chạy được cho tải/audit dữ liệu, feature streaming, đối chứng mean/Ridge, LSTM có checkpoint/resume, đánh giá test riêng, replay và giao diện tiếng Việt. Môi trường cloud đã khôi phục thành công: Python 3.12.14, PyTorch CPU, quota 4 CPU/32 GiB. Kiểm thử phần mềm: **44 đạt**, gồm lỗi crash giữa last/best checkpoint, rò rỉ test, resume, đơn vị/schema, event sai thứ tự và export không raw.

Giao diện đã mở trong Chromium nội bộ. Kiểm thử bằng fixture tổng hợp có cảnh báo xác nhận Phát tự động, Tạm dừng, Từng cut và Đặt lại hoạt động. Đây là kiểm thử phần mềm; không là dữ liệu hoặc kết quả PHM. Chưa xác minh hosting/link public.

**Chưa có kết quả huấn luyện hoặc MAE/RMSE trên PHM thật.** Trang PHM đọc được nhưng các link CDN trả HTML đỗ tên miền. Người dùng cho phép mirror PHM10_train.zip; metadata GitHub khớp URL, MD5 663f0980b9058a2c83a6bf110054215c và kích thước mong đợi 3.329.224.892 byte. Runtime hiện chặn filedn.eu bằng proxy 403. Miền đã lưu trong draft, chưa áp dụng runtime; không Publish.

Chưa có archive đầy đủ nên chưa tính SHA256 archive, chưa audit layout thực C1/C4/C6 và chưa chạy baseline/smoke/full/test thật. Bằng chứng: source_access.json, software_validation.json và software_tests.xml. Không thay bằng dữ liệu giả rồi trình bày như kết quả nghiên cứu.

## AI làm gì, Digital Twin làm gì?

AI học quan hệ tín hiệu–mòn dao: mỗi cut tạo 49 đặc trưng lực/rung/AE, ghép cửa sổ 10 cut cùng dao, rồi ước tính wear sau cut. Target dự án là mean ba răng, đơn vị µm theo nguồn PHM; không nhân thêm 1000. Scaler chỉ fit C1.

Digital Twin quản lý trạng thái từng dao: cutter_id, cut_id, nguồn, model_id, ước tính, trạng thái warmup và thời điểm phần mềm xử lý. Nó nhận cut theo thứ tự, từ chối trùng/thiếu/sai thứ tự, reset history khi đổi dao và giữ log cũ theo run_id. Chín cut đầu chưa đủ history nên chưa ước tính. Nhãn đo được ghép riêng sau AI để đánh giá, không làm input.

## Thí nghiệm đã định trước và bước tiếp

1. Áp dụng quyền mạng filedn.eu; tải có resume, kiểm size/MD5 mirror/ZIP/CRC, tính SHA256 và ghi rõ nguồn mirror. Checksum mirror không chứng minh trùng archive PHM gốc.
2. Audit cut_id, 7 cột tín hiệu, nhãn ba răng, µm, NaN/Inf, hash và nguồn. Không đúng thì dừng, không đoán.
3. Chạy đối chứng C1→C4 trước; smoke LSTM small 2 epoch, đo thời gian thật rồi mới quyết định chạy ba cấu hình.
4. Chọn bằng C4 validation MAE; đóng băng model trước khi mở C6. Báo MAE/RMSE µm trên cùng các cut đủ history, không clip dự đoán âm hoặc chỉnh thiết kế bằng test.
5. Xuất checkpoint/cache/predictions/metrics thật, replay, HTML/hình và cập nhật báo cáo.

Mã lệnh đầy đủ trong README.md. Raw, .venv, secrets và checkpoint không commit Git; artifact cần thiết xuất ZIP riêng kèm SHA256. Gói hiện tại chỉ có source/báo cáo, không giả tạo model PHM.

## Giới hạn để thuyết trình trung thực

Đây là nguyên mẫu phát lại dữ liệu, chưa live CNC, chưa điều khiển vòng kín, chưa RUL hoặc kiểm chứng hiệu quả kinh tế/tuổi thọ dao. Ba cutter hạn chế khả năng khái quát. Thời điểm xử lý/tốc độ replay không phải thời gian/tốc độ máy, inference_ms không là độ trễ toàn CNC.

Bài Springer S1 là tham khảo phương pháp, dùng dữ liệu/thí nghiệm khác; không tuyên bố tái lập và không nhận 33.17/119.36 µm làm kết quả nhóm. Trích dẫn nguồn gốc PHM Society; ghi rõ mirror. PDF/bản dịch giữ nguyên.
