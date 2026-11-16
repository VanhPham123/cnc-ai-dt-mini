# Trạng thái dự án CNC AI-enhanced DT mini

## M0 — đã kiểm chứng trên môi trường khôi phục
- Repository: `VanhPham123/cnc-ai-dt-mini`; nhánh triển khai `feature/cnc-replay`, nền `d9ebed4`.
- Đọc AGENTS.md, README.md, CLOUD_SETUP.md, PROMPT_START.md, docs/, configs/mini.json và references/SOURCES.md.
- Lệnh đã chạy: `.venv/bin/python scripts/check_environment.py`, `.venv/bin/python -m pip check`, `git ls-remote origin HEAD`.
- Python 3.12.14, PyTorch 2.15.0+cpu; pip check đạt. Cloud: quota 4 CPU, RAM 32 GiB, khoảng 64 GB đĩa trống lúc kiểm tra. Chi tiết thật: `reports/environment.json`.
- Chưa có dữ liệu thật, mô hình đã học hoặc chỉ số thực nghiệm. Không dùng tài nguyên PC của người dùng.

## M1 — đang kiểm tra nguồn
- Trang chính thức PHM đọc được khi dùng User-Agent chuẩn; yêu cầu urllib mặc định ban đầu bị HTTP 403.
- Trang xác nhận 7 kênh Fx/Fy/Fz (N), ax/ay/az (g), AE-RMS (V), 50 kHz/kênh, nhãn wear sau lượt cắt theo 10^-3 mm = µm; C1/C4/C6 có nhãn.
- Các URL archive do trang công bố hiện chuyển tới HTML đỗ tên miền ở CDN, không phải ZIP. Chưa chấp nhận hoặc giải nén nội dung này thành dữ liệu.
- Đang tiếp tục xây dựng pipeline nhận dữ liệu thực, kiểm thử phần mềm bằng fixture tổng hợp được gắn nhãn riêng. Fixture không là dữ liệu PHM và không tạo kết quả khoa học.

## Bước tiếp
Lưu provenance và cơ chế tải/audit thất bại rõ; triển khai feature/baseline/LSTM/checkpoint/replay/UI cùng kiểm thử. Chỉ chạy thí nghiệm thực sau khi có nguồn PHM hợp lệ và audit đạt. Lưu mã/báo cáo trên nhánh dự án, không commit raw data/checkpoint/.venv.
