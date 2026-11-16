# Trạng thái dự án CNC AI-enhanced DT mini

**Hiện tại: mã pipeline/UI đã triển khai và 44 kiểm thử phần mềm đạt; thí nghiệm PHM thật chưa chạy.**
Nguồn mirror do người dùng cho phép bị proxy 403 vì runtime chưa cho phép filedn.eu.
Đã lưu miền mới vào draft, không Publish; cần lưu thay đổi mạng trong Environment settings để tiếp tục.
Không có baseline/LSTM/MAE/RMSE thực nghiệm để báo cáo. Fixture chỉ dùng trong tests, không xuất như mô hình PHM.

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
1. Áp dụng miền filedn.eu cho runtime; kiểm tra kết nối mới rồi chạy lệnh download.
2. Kiểm MD5 mirror 663f0980b9058a2c83a6bf110054215c, kích thước 3329224892 byte, ZIP/CRC và SHA256 tự tính; không coi MD5 mirror là checksum PHM gốc.
3. Audit C1/C4/C6, schema/units/cut join; nếu đúng mới chạy smoke PHM 2 epoch, đo thời gian và quyết định lượt đầy đủ.
4. Chọn bằng C4; đóng băng trước đánh giá C6; xuất predictions/metrics/checkpoint/cache và cập nhật báo cáo.

## M1 — mirror đã kiểm tra metadata; tải thực đang bị chặn
- Người dùng cho phép mirror file PHM10_train.zip trên filedn.eu; nguồn metadata JialingRichard/phmds/datasets/phm10.md trên GitHub đã đọc và khớp URL/MD5.
- Lệnh: .venv/bin/python scripts/cnc.py download; exit 2, lỗi Tunnel connection failed: 403 Forbidden.
- Bằng chứng và hash trang nguồn/metadata: reports/source_access.json; URL/checksum đã khóa: configs/sources.json.
- Hiện chưa có ZIP đầy đủ nên chưa thể tính SHA256 archive, xác nhận nội dung C1/C4/C6 hoặc huấn luyện.
- Code hỗ trợ resume .part, đối chiếu MD5/size, ZIP path/symlink/CRC, raw read-only, provenance và import bundle thủ công. Không tải nội dung HTML đỗ tên miền như ZIP.

## M2–M4 — phần mềm đã có; dữ liệu/thí nghiệm thật chưa thực hiện
- src/cncdt/data.py: streaming audit, join bằng cut_id, schema ba răng, đơn vị µm, hash từng tín hiệu/nhãn/cache.
- features.py: 49 đặc trưng, std ddof=0, crest_abs; scaler fit C1, cửa sổ causal 10 cut riêng cutter.
- model.py/training.py: mean/Ridge/LSTM một lớp, Dropout riêng head, Adam/MAE, validation C4, checkpoint atomic best/last và resume đến batch/permutation/RNG.
- Chỉ load C1/C4 khi train/select; chặn C6 bằng kiểm thử. Full stage yêu cầu smoke 2 epoch đã hoàn tất cùng fingerprint; ngân sách và trial incomplete được ghi rõ.
- evaluation.py: intent test bất biến, đóng băng model trước mở C6; metrics/predictions cùng endpoint, không clip âm; cached result kiểm hash.
- 44 tests đạt (bản mới nhất: reports/software_tests.xml). Có tests 2 epoch và resume trên fixture tổng hợp rất nhỏ, không phải smoke PHM và không dùng thời gian đó để dự toán PHM.
- Phát hiện roundoff CPU float32 ngay giữa hai lượt khởi tạo chạy cùng seed: delta tham số tối đa khoảng 3.28e-7 trên fixture khi điều tra; RNG tiếp tục trùng. Resume được kiểm trong tolerance 1e-6, không hứa bit-for-bit mọi backend.

## M5 — replay/UI đã kiểm thử
- twin.py: Event không có wear; warmup, duplicate/gap/out-of-order, reset/đổi dao, log theo run_id. Kết quả replay khớp offline cùng cửa sổ.
- app.py tiếng Việt: Phát/Tạm dừng/Từng cut/Đặt lại; đồ thị và MAE/RMSE chỉ phần đã phát; C6 chỉ mở sau final evaluation.
- AppTest kiểm tra state thiếu dữ liệu và luồng fixture có cảnh báo rõ; không có chỉ số giả ở chế độ thật.
- Server đã chạy thực bằng .venv/bin/python -m streamlit run app.py --server.headless true --server.port 8501 --server.address 127.0.0.1.
- Health HTTP trả ok; Chromium mở được UI, báo thiếu dữ liệu đúng và không có lỗi JavaScript. Ảnh: reports/ui_missing_data.png.
- Chưa xác minh link public/hosting. Không tuyên bố website đã triển khai.

## M6 — bàn giao và khôi phục
- README.md có lệnh từng bước, mục đích AI/DT, nguồn, split, checkpoint/resume, hạn chế và khôi phục ZIP.
- Báo cáo HTML độc lập: reports/index.html; chỉ dựng đồ thị/số liệu thực khi có final evaluation PHM hợp lệ.
- scripts/cnc.py export: ZIP source và artifact hợp lệ nếu có, CRC/SHA256, không raw/.venv/secrets; không tự tạo model khi thiếu dữ liệu.
- Lệnh kiểm thử: OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 MPLCONFIGDIR=/tmp/cnc-mpl .venv/bin/python -m pytest -q --junitxml=reports/software_tests.xml.
- Không raw data, checkpoint, mô hình hoặc .venv nào được stage vào Git.
- Push M0 (0acf3e2) và milestone triển khai (d735212) đã thành công trên feature/cnc-replay. Các sửa chữa qua rà soát độc lập đã push thành công ở 764baa8; remote SHA đã kiểm khớp local. Bằng chứng: reports/git_persistence.json.

## Rà soát độc lập trước thí nghiệm thật
- last.pt giữ best_snapshot (weights/epoch/score) trong cùng atomic write; resume phục hồi best.pt ngay cả khi crash giữa hai lần ghi.
- Inference/cached result kiểm hash mã và phiên bản, intent–selection, SHA256 predictions; report/export không dùng kết quả cũ hoặc bị thay đổi.
- Lệnh baseline fit C1, kiểm C4 trước smoke; không đọc C6 hoặc fit lại baseline sau full.
- Dataset/target không hỗ trợ bị từ chối. Fingerprint nội dung bỏ timestamp để re-prepare raw byte-identical vẫn phục hồi được; metadata thời điểm vẫn được lưu.
- Export dùng whitelist artifact, loại raw dưới run_dir, xác minh checkpoint trước khi báo frozen; vẫn giữ checkpoint interrupted cho resume.
- Event sai thứ tự từ cutter mới không làm mất state/history/run_id dao hiện tại.
- Kiểm chứng độc lập native browser bằng fixture: Play tự động, Pause, từng cut, Reset đạt, không lỗi JS; ảnh có cảnh báo tổng hợp nằm ngoài Git tại /workspace/scratch/cnc-ui-review.
