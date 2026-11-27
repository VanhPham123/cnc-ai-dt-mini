# Bối cảnh tiếp tục — CNC AI-enhanced Digital Twin mini

## Người dùng và cách làm việc

Người dùng là sinh viên cơ khí, cần chương trình chạy được để thuyết trình và hiểu phương pháp. Trao đổi bằng tiếng Việt, giải thích ngắn, ưu tiên làm việc cụ thể. Người dùng không muốn lặp lại các cảnh báo dài hoặc thêm tính năng ngoài yêu cầu. Giữ các phân biệt khoa học cần thiết trong mã/báo cáo, không bịa số liệu để có giao diện đẹp.

Repository đúng: **VanhPham123/cnc-ai-dt-mini**. Đã ngừng hoàn toàn dự án Invitation từ đầu; tên chat cũ “Set up Invitation-” không phải repository đang làm. Nhánh sản phẩm mới nhất trước bàn giao: **feature/light-synced-replay**, commit **934d19e0f7da571a462b3411d276f4e7d46b1377**, đã push và đối chiếu remote trong phiên24/11. Gói có thêm commit tài liệu bàn giao ngày27/11; xem Git bundle và báo cáo bàn giao để biết HEAD đóng gói.

## Mục tiêu đã thực hiện

1. Sắp xếp đặc tả vào docs, PDF/SOURCES vào references, script vào scripts, mini.json vào configs; cài cloud bằng `bash scripts/cloud_install.sh`.
2. Tải PHM thật, audit rồi tạo baseline/LSTM; smoke2epoch đo thời gian trước lượt dài; lưu checkpoint/resume.
3. Phát lại tín hiệu theo cut, AI ước tính mòn, Digital Twin lưu trạng thái riêng của dao. Không kết nối/điều khiển CNC thật.
4. Giao diện tiếng Việt: CNC3D tự dựng, popup Fx/Fy/Fz/Fxy, đồ thị dự đoán–tham chiếu, MAE/RMSE.
5. Công thức từ PDF tiếng Việt do người dùng gửi; PDF này trùng byte bản `references/Ban_dich_va_giai_thich_AI_DT_mon_dao.pdf`.
6. Nút “Nhãn chi tiết · quét mòn”: mở hình dao phóng to, hiệu ứng quét; click tiến1/5/10cut mặc định10. Hình biến dạng theo reference ưu tiên, thiếu mới dùng AI; cả hai số hiển thị riêng; hệ số4× chỉ là hình vẽ, không camera đo mới.
7. Cắt rãnh biên dạng trái tim bằng hạ ô phôi52×38, có pause/reset/thay phôi sau hoàn tất. Chưa cắt rời hoặc mô phỏng vật lý.
8. Phần đầu vào: bảy kênh/đơn vị/split/provenance; bảng điều kiện A–J của bài Springer; đồ thị LSTM epoch0 và sau học trên cùng PHM.
9. Người dùng muốn đổi nền tối sang mẫu nền sáng trắng/hồng nhạt/kem, điểm nhấn đỏ hồng. Đã làm toàn UI, đồ thị, popup và nền WebGL.
10. Người dùng muốn bấm Cắt trái tim thì đồ thị315cut được vẽ cùng; giữ thanh mốc để phân tích lúc thuyết trình. Đã đồng bộ một timeline, tốc độ mặc định20cut/s, chọn1/2/4/10/20/40. Pause/seek tiến lùi/step/resume đổi cả hình học và đồ thị, đến315 tự dừng; thay phôi/reset đặt lại.

## Thành phẩm cần mở trước

**`artifacts/cnc3d-light-synced.html`** là bản mới nhất: mở Chrome/Edge hỗ trợ WebGL, không cần mạng hoặc Python. Tự chứa Three.js/số liệu;315cut/306prediction. Thao tác: Cắt trái tim → Tạm dừng → kéo thanh mốc → Phát dữ liệu. Bản HTML không chạy huấn luyện trong trình duyệt.

Các bản `cnc3d-formulas-heart-learning.html`, `cnc3d-offline.html`, `cnc3d-heart-*.html` là mốc trước; không nhầm là bản cuối. Ảnh thật của giao diện ở `artifacts/preview/light-synced.png`. Các tệp có “fixture” là kiểm thử tổng hợp, không là PHM.

Mã phân lớp: `web/cnc_scene.html` layout/màu; `cnc_scene.js` mesh/WebGL/popup; `cnc_sequence.js` bộ phát/đồ thị; `cnc_process.js` rãnh/mòn; `cnc_integration.js` nối timeline; `cnc_quantitative.js` công thức; `cnc_dataset.js` đầu vào/so sánh. `src/cncdt/scene.py` đóng HTML tự chứa; `scripts/export_3d.py` xuất từ cache/kết quả đóng băng.

## Dữ liệu và kết quả thật

- PHM Society2010 là thí nghiệm khác bài Springer. Link CDN gốc đã trả HTML đỗ tên miền; người dùng cung cấp mirror trong `configs/sources.json`. Đã tải/audit, không phải dữ liệu giả.
- Archive3329224892byte; MD5 mirror663f0980b9058a2c83a6bf110054215c; SHA2566f0c7118770c73685861ecf6551baa07db5336f5d5c37f4d60083828f41d823a. MD5/SHA256 xác định bản mirror đã dùng, không chứng minh trùng archive gốc.
- ZIP957entry, CRC toàn bộ đạt; C1/C4/C6 mỗi315cut; tổng208659000hàng tín hiệu hữu hạn; bảy cột. Ghép nhãn theo cut_id, không theo thứ tự filesystem.
- Kênh Fx/Fy/Fz(N), ax/ay/az(g), AE-RMS(V),50kHz theo nguồn. Nhãn mòn ba lưỡi dao đơn vị10^-3mm=µm, không nhân1000. Target trung bình ba răng, khác VBmax bài Springer.
- 49features=7thống kê×7kênh; cửa sổ10cut causal; cut1–9warmup. C1train/C4validation/C6test. Scaler chỉ fitC1, nhãn không vào inference.
- Smoke2epoch thực wall4.3818s; full3cấu hình wall10.0415s. Chọn medium bằng C4MAE9.8532 trước mởC6; bestepoch32. Dừng50/42/39epoch theo earlystopping cho small/medium/regularized.

| C6, cùng306cửa sổ cut10–315 | MAE µm | RMSE µm |
| --- | ---: | ---: |
| Constant | 31.8761 | 44.3146 |
| Ridge | 5.7666 | 7.5009 |
| LSTM medium | 44.4419 | 69.3576 |

LSTM kém Ridge trênC6 dù chọn tốt hơn trênC4. Đây là kết quả thật đã chốt; không tune lại/chọn seed/mô hình để làm đẹp test. Không coi Ridge là mô hình đã được chọn bằng test cho thí nghiệm chính. Replay đã kiểm khớp dự đoán offline.

So sánh epoch0 bổ sung sau khi C6 đã mở: MAE132.4985/RMSE137.9116µm, có3prediction âm giữ nguyên. Dùng cùng kiến trúc và scalerC1 cố định, chưa tối ưu trọng số. Đồ thị trước/sau là minh họa hồi cứu, không test độc lập mới hoặc hệ thống “chưa đọc dữ liệu nào”. Không fit/train C6.

## Bài báo, A–J và công thức

DOI **10.1007/s10845-025-02606-4**. PDF gốc và bản dịch nằm trong references; bảng3 trang tạp chí1502 có10hàng A–J, đã đối chiếu bảng người dùng gửi. Chưa có tín hiệu thô/nhãn A–J, nên chưa huấn luyện hoặc tạo kết quả A–J. Bảng tham số không biến thành tín hiệu lực PHM. 33.17/119.36µm của bài không phải trước/sau hay kết quả dự án.

Công thức PDF: mean/std/RMS/P2P ở tr18; Fxy=sqrt(Fx²+Fy²) Eq19 tr29; MAE/RMSE Eq20/21 tr32/33. Offline chỉ suy RMS(Fxy)=sqrt(RMSFx²+RMSFy²), không suy mean/min/max từ thống kê trục. Crest dự án dùng maxabs/(RMS+epsilon), khác max(x)/RMS của bài. Công thức thống kê không tự cho ra wear; LSTM thực hiện ánh xạ đã học. Hình mòn/trái tim là minh họa, không luật mòn theo click hoặc CAD máy thật.

## Bảo toàn khi tiếp tục

- Không sửa `src/cncdt/common.py`, `training.py`, `model.py`, `features.py` nếu muốn dùng checkpoint hiện tại: fingerprint đóng băng gắn byte của bốn tệp này. Đã giữ nguyên từ d761930.
- Checkpoint đã chọn SHA256 **99c4b749a81639183bd0d30fa000fc23f4b39f62575e1b9ff77cf27e7d4511ff**; predictions **68ba769a083cbde1ec284a3f19f8c5591bf54270f2adabb8f11e5df0eb4d186d**.
- Cache fingerprint **2cc61993f08ff092f2a70494dc816b121a20b15c00d8c479e3ecccaeb9aa80c1**.
- Python3.12.14, torch2.15.0+cpu, numpy trong lock; guard phiên bản bắt buộc. Cài lại từ `requirements.cloud.lock.txt`, không copy `.venv` giữa tài khoản.
- `last.pt` có optimizer/RNG/cursor để resume, `best.pt` dùng kết quả đã chọn. Không chạy `baseline/smoke/train` lên thư mục đóng băng khi chỉ cần khôi phục. Thí nghiệm mới cần thư mục/config/split mới và không tái sử dụng testC6 làm validation.
- Không commit raw/checkpoint/.venv/secrets vào Git. Gói ZIP cá nhân có checkpoint/cache; Git chứa mã/báo cáo nhỏ.
- Không tự Publish cloud, không đổi saved repo selection. Gói không chứa token/quyền đăng nhập; tài khoản mới tự xác minh GitHub trước khi push khi được yêu cầu.

## Kiểm thử và bước tiếp theo

Mốc sản phẩm cuối: **74 kiểm thử đạt**, kiểm native Chromium theme sáng, sync play/pause, seek tiến/lùi, đổi tốc độ, kết thúc cut315, thay phôi/reset, mobile600px không tràn ngang, không lỗiJS/request ngoài. Báo cáo lưu trong reports. Kiểm tra khôi phục của ZIP này được ghi riêng trong `reports/handoff_validation.json`.

Hiện không có hạng mục triển khai dở được người dùng giao. Nhiệm vụ mới nhất chỉ là đóng gói để rời tài khoản. Khi tiếp nhận, xác minh gói và tóm tắt đã khôi phục; tiếp tục theo yêu cầu mới của người dùng, không tự đổi thuật toán/huấn luyện/camera hoặc thêm cảnh báo dài.
