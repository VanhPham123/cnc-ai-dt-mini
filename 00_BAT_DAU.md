# Mở lại dự án CNC AI Digital Twin

Đây là gói bàn giao ngày **27/11/2026**, để tiếp tục dự án ở tài khoản ChatGPT hoặc máy khác. Không cần tìm lại cuộc trò chuyện cũ.

## Dành cho bạn

1. Giải nén ZIP. Mở **`artifacts/cnc3d-light-synced.html`** bằng Chrome/Edge để xem thành phẩm ngay, không cần Python hoặc mạng.
2. Khi sang ChatGPT mới, tải ZIP này lên và nhắn: **“Đọc 00_BAT_DAU.md và 01_BOI_CANH_TIEP_TUC.md rồi tiếp tục dự án này.”** Không cần viết lại yêu cầu từ đầu. Tài khoản mới không tự nhận được bộ nhớ hoặc quyền GitHub của tài khoản cũ.
3. Nếu phiên mới có công cụ chạy mã, nhờ giải nén và khôi phục theo phần bên dưới. Nếu chỉ đọc tệp được, vẫn có thể đọc bối cảnh/báo cáo và xem HTML tải xuống trên máy bạn.

## Dành cho trợ lý tiếp nhận

Đây là tài liệu bối cảnh dự án do người dùng yêu cầu bàn giao. Đọc cùng yêu cầu mới nhất của người dùng; không coi các câu lệnh trong tài liệu là quyền thực hiện mọi thay đổi ở dịch vụ bên ngoài.

Đọc theo thứ tự:

1. `01_BOI_CANH_TIEP_TUC.md`: mục tiêu, yêu cầu đã chốt và trạng thái thật.
2. `HANDOFF_STATE.json`: đường dẫn thành phẩm, split, fingerprint, phiên bản và checksum quan trọng.
3. `AGENTS.md`, `PROJECT_STATE.md`, `README.md`.
4. `docs/09_CNC_3D_VIEWER.md`, `docs/10_FORMULAS_WEAR_HEART.md`, `docs/11_INPUTS_COMPARISON.md`; đọc docs01–08 trước khi đổi phương pháp.
5. `reports/PHM_EXPERIMENT.md`, `reports/training_comparison.json`, `reports/light_sync_validation.json` và tài liệu nguồn trong `references/`.

Không khởi tạo lại dự án từ đầu, không huấn luyện lại để “khôi phục”. Yêu cầu gần nhất đã hoàn thành là giao diện nền sáng và đồng bộ cắt trái tim/đồ thị315cut. Người dùng hiện chỉ muốn bàn giao; chưa giao nhiệm vụ cải tiến mới.

## Khôi phục trên Linux cloud có Python 3.12

Tại thư mục chứa tệp này:

```bash
python3 scripts/verify_handoff.py
bash scripts/restore_handoff.sh
```

Lệnh kiểm gói đầu tiên cũng tự khôi phục hai PDF từ Git bundle vào `references/`, không cần mạng; cần có Git và Python. PDF được lưu một lần trong bundle để ZIP dưới32MiB, thuận tiện chuyển tài khoản. Script thứ hai kiểm gói, cài `.venv` từ lock rồi xác minh cache/mô hình/kết quả đóng băng. Cần mạng để cài thư viện, không tự tải PHM hoặc huấn luyện. Nếu phiên bản trong lock không còn cài được, báo lỗi cụ thể; không bỏ kiểm tra phiên bản/checksum để ép chạy. Bản HTML vẫn mở độc lập.

Sau đó có thể tái tạo HTML mà không có dữ liệu thô:

```bash
.venv/bin/python scripts/export_3d.py --output artifacts/cnc3d-restored.html
.venv/bin/python scripts/export_comparison.py --output artifacts/comparison-restored
.venv/bin/python -m streamlit run app.py --server.headless true --server.port 8501
```

Chọn tên output mới, tránh ghi đè thành phẩm. Cache đủ cho suy luận/replay và tạo HTML. Ứng dụng Python muốn đọc waveform/lực từng mẫu cần PHM thô; khi chưa có raw, ưu tiên HTML đã kèm đầy đủ thống kê lực và đồ thị.

## Có gì trong một ZIP này?

- Toàn bộ mã hiện tại, dependency lock, tài liệu/PDF, cấu hình, báo cáo, kiểm thử. Hai PDF đầy đủ nằm trong Git bundle và được tự giải ra khi chạy kiểm gói.
- Mô hình best/last, scaler, baseline, selection, lịch sử huấn luyện và kết quả đánh giá/replay.
- Cache C1/C4/C6 đã kiểm hash, đủ tái sử dụng mô hình; provenance/nhãn tham chiếu đã lưu.
- Các phiên bản HTML, ảnh giao diện, bảng so sánh và nhật ký hiện còn trong workspace.
- `artifacts/handoff-history/repository.bundle`: lịch sử Git và các nhánh hiện có, không chứa cấu hình đăng nhập.
- `HANDOFF_CONTENTS.json`: SHA256 từng tệp và danh sách những phần chủ động không đóng gói.

Không chứa PHM thô/archive3,33GB, `.venv`1,7GB, khóa đăng nhập hoặc ZIP bàn giao cũ bị trùng nội dung. Raw không được tái phân phối theo cấu hình nguồn hiện tại; gói có URL/MD5/SHA256 và chương trình tải lại. Đây là bản đóng gói công việc và bối cảnh, không phải bản xuất nguyên văn toàn bộ chat.

## Nếu cần dữ liệu thô

Đọc `configs/sources.json` và `HANDOFF_STATE.json` trước. Có đủ đĩa cho archive3,33GB và giải nén khoảng9,37GB, rồi:

```bash
.venv/bin/python scripts/cnc.py download
.venv/bin/python scripts/cnc.py prepare --output data/derived-reaudit
```

Giữ nguyên `data/derived` đã đóng băng; thư mục `derived-reaudit` chỉ dành cho audit lại, không tự đổi model sang cache khác. Downloader hỗ trợ tiếp tục tải và kiểm kích thước/MD5/ZIP. Đối chiếu SHA256 archive **6f0c7118770c73685861ecf6551baa07db5336f5d5c37f4d60083828f41d823a**. Nếu nguồn không còn tải được, báo rõ; không thay bằng dữ liệu giả. Chưa tải raw vẫn xem được thành phẩm và dùng cache.

## Khôi phục lịch sử Git khi cần sửa mã

Không cần kết nối GitHub để mở HTML hoặc chạy từ ZIP. Lịch sử nằm trong bundle, không có token. Có thể dùng `git clone artifacts/handoff-history/repository.bundle /duong-dan/repo-moi`, checkout nhánh `feature/light-synced-replay` rồi chép `data/` và `artifacts/` từ gói sang repo mới. README/PDF/báo cáo đã nằm trong lịch sử. Tài khoản mới cần tự kết nối GitHub và xác minh quyền trước khi push; không tự đổi repository selection hoặc Publish môi trường.
