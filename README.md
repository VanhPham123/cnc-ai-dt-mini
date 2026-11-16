# CNC 3D · AI-enhanced Digital Twin mini

## Xem máy CNC 3D và thông số lực

Khung cảnh CNC tự dựng có bàn, phôi, trục chính/dao và cảm biến. Kéo để xoay, cuộn để zoom, bấm dao/phôi/cảm biến mở popup. Fx/Fy/Fz lấy từ PHM; Fxy tính từ lực, không là cảm biến thứ tư. Chọn thống kê mean/RMS/min/max. Hình học, kích thước tương đối và chuyển động **chỉ minh họa**, không là quỹ đạo máy đo được hoặc mô phỏng vật lý cắt gọt.

- Mã mới: `feature/cnc-3d-viewer`, kế thừa `feature/cnc-replay`.
- Chạy cloud: `python -m streamlit run app.py --server.headless true --server.port 8501`.
- Bản HTML offline: `artifacts/cnc3d-offline.html`, tải và mở bằng Chrome/Edge hỗ trợ WebGL; không cần Python để xem.
- Offline chỉ chứa thống kê đã audit/kết quả AI đã đóng băng, không raw waveform. Ứng dụng cloud đọc raw để hiển thị waveform lấy mẫu thưa.
- Nguồn hình 3D: geometry do mã dự án dựng bằng Three.js 0.160.1; không dùng CAD ngoài. LICENSE và npm SHA512 SRI trong `web/vendor/`.

Đã tải/audit PHM thật: mỗi C1/C4/C6 có 315 cut. Chọn LSTM medium bằng C4 trước test. C6 RMSE LSTM **69,3576 µm**, Ridge **7,5009 µm**; LSTM khái quát kém hơn Ridge trong lần thử này, không điều chỉnh sau xem test. Xem [báo cáo thực nghiệm](reports/PHM_EXPERIMENT.md) và [thiết kế 3D](docs/09_CNC_3D_VIEWER.md).

AI ước tính độ mòn từ tín hiệu gia công; Digital Twin nhận từng cut theo thứ tự và cập nhật trạng thái riêng của dao. Đây là **recorded data replay**, không kết nối/điều khiển CNC thật, không camera đo trực tiếp và không học online.

## Trạng thái và mục đích

Mã hiện ở `feature/cnc-3d-viewer`. Pipeline, checkpoint/resume, dữ liệu PHM đã audit, mô hình và giao diện 3D đã có; kết quả thực tế ở [PROJECT_STATE.md](PROJECT_STATE.md), [reports/PHM_EXPERIMENT.md](reports/PHM_EXPERIMENT.md), [reports/source_access.json](reports/source_access.json).

Không có dữ liệu/mô hình thì CLI phải báo lỗi và UI hiển thị cách khắc phục; không tự sinh dữ liệu thay thế. **Fixture tổng hợp chỉ kiểm thử phần mềm, không là PHM hoặc kết quả nghiên cứu.** Không dùng thời gian fixture để dự toán huấn luyện PHM.

## Cài và kiểm tra môi trường

Tại thư mục gốc repository:

```bash
bash scripts/cloud_install.sh
source .venv/bin/activate
python scripts/check_environment.py
python -m pip check
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 MPLCONFIGDIR=/tmp/cnc-mpl \
  python -m pytest -q --junitxml=reports/software_tests.xml
```

Đã kiểm tra Python 3.12.14, Linux x86_64, PyTorch 2.15.0+cpu. Lock: `requirements.cloud.lock.txt`. Installer không tải dữ liệu/huấn luyện. Dùng 2 thread PyTorch trong quota cloud 4 CPU, RAM 32 GiB, không giả định GPU.

## Dữ liệu thật và provenance

```bash
python scripts/cnc.py source
python scripts/cnc.py download
python scripts/cnc.py prepare
```

Nguồn gốc: [PHM Society 2010](https://phmsociety.org/phm_competition/2010-phm-society-conference-data-challenge/). Trang mô tả đọc được; các link CDN C1/C4/C6 đã trả HTML đỗ tên miền khi kiểm tra.

Bản mirror được người dùng cho phép ghi trong [configs/sources.json](configs/sources.json), đối chiếu [metadata mirror](https://github.com/JialingRichard/phmds/blob/main/datasets/phm10.md):

- `PHM10_train.zip`, kích thước mong đợi 3.329.224.892 byte.
- MD5 mirror: `663f0980b9058a2c83a6bf110054215c`.
- Tính SHA256 toàn tệp, lưu URL/thời điểm/provenance và giữ trích dẫn PHM Society.
- MD5 chỉ xác nhận đúng bản mirror công bố, **không chứng minh đồng nhất với archive PHM gốc**. Mirror ghi CC BY 4.0; chưa xác minh độc lập quyền tái phân phối raw, nên raw không được đưa vào Git/ZIP.

Nếu proxy chặn `filedn.eu`, lưu bổ sung miền này trong Environment settings rồi chạy lại `download`; không tắt TLS. Giữ `.part` để resume bằng Range/ETag hoặc checksum khóa. Từ chối nối khi server không xác nhận offset; kiểm kích thước, MD5, ZIP, disk và đường dẫn trước giải nén. CRC được kiểm khi đọc đầy đủ từng entry. Không ghi đè raw.

Bundle tải thủ công từ cùng nguồn được phép:

```bash
python scripts/cnc.py import --archive /duong-dan/PHM10_train.zip
python scripts/cnc.py prepare
```

Phải có C1/C4/C6, tên tín hiệu như `c_1_001.csv` hoặc `c1_001.csv`, và mỗi record có một file `c1_wear.csv` / `c4_wear.csv` / `c6_wear.csv`. Nhãn: `cut,flute_1,flute_2,flute_3`; khác schema thì dừng xác minh, không đoán.

Audit ghép theo **cut_id**, không theo filesystem; từ chối thiếu/trùng, sai cột, NaN/Inf, nhãn không khớp/đơn vị chưa rõ. Raw giữ read-only; hardlink tránh sao chép lần hai. Đọc mỗi cut theo chunk 50.000 hàng.

Kênh theo PHM: Fx/Fy/Fz (N), ax/ay/az (g), AE-RMS (V), 50 kHz/kênh. Raw số không tự chứng minh ý nghĩa vật lý; mapping được truy nguồn theo mô tả PHM và layout archive audit. Wear sau cut: `10^-3 mm = µm`; **không nhân 1000**. Target dự án: mean ba răng, khác target/thí nghiệm Springer.

Đầu ra local: `data/archives/`, `data/extracted/`, `data/raw/c1,c4,c6/`, `data/provenance.json`, `data/derived/audit.csv`, `feature_manifest.json` và `c1.npz,c4.npz,c6.npz`. Không commit dữ liệu này.

## Phương pháp

Tóm tắt mỗi cut bằng 7 thống kê/kênh: mean, std (`ddof=0`), RMS, max, min, P2P, crest tuyệt đối → **49 features**. RMS = `sqrt(mean(x²))`; crest = `max(abs(x))/(RMS+1e-12)`. Wear/cut_id/dao_id không vào features.

Scaler chỉ fit C1. Cửa sổ 10 cut cùng dao kết thúc tại cut cần dự đoán; không tương lai, không nối qua cut thiếu/dao khác. Chín cut đầu warmup. Split cố định: train C1 / validation C4 / test C6.

Đối chứng: mean train và Ridge alpha=1, fit trên cùng endpoint đủ history như LSTM. LSTM một lớp một chiều → hidden cuối → Linear → ReLU → Dropout riêng ở head → Linear; Adam, MAE. Reset hidden cho từng cửa sổ, không đếm lại history từ cửa sổ chồng lấn.

## Smoke trước, lượt dài sau

Đối chứng trước LSTM: fit mean/Ridge bằng C1, kiểm pipeline trên C4, chưa đọc C6.

```bash
python scripts/cnc.py baseline --run-dir artifacts/phm2010
python scripts/cnc.py smoke --run-dir artifacts/phm2010
# Đọc smoke_summary.json: thời gian epoch thật và dự toán.
python scripts/cnc.py train --run-dir artifacts/phm2010
```

Smoke small **2 epoch**, chỉ đọc C1/C4, chưa phải kết quả cuối. Dự toán ba cấu hình × tối đa 80 epoch lấy từ smoke thật cùng dữ liệu. Config/ngân sách: `configs/mini.json`; 600 giây/trial và 1800 giây training/stage. Có thể vượt chút thời gian batch/checkpoint đang kết thúc. Early stopping validation MAE, patience=10, giữ best.

Chọn ba cấu hình định trước bằng C4, không Bayesian search. Đóng băng `selection.json`/hash trước mở C6. Trial incomplete không so như hoàn tất. Lệnh chạy độc lập trong terminal, checkpoint/log trên đĩa; UI không huấn luyện. Không hứa tiến trình sống qua reboot.

```bash
python scripts/cnc.py smoke --run-dir artifacts/phm2010 --resume
python scripts/cnc.py train --run-dir artifacts/phm2010 --resume
```

Checkpoint atomic last/best chứa model, Adam, epoch/batch cursor, permutation, RNG Python/NumPy/Torch, scaler, split, config, phiên bản và fingerprint dữ liệu/mã. Đổi các điều kiện này thì từ chối resume. CPU float32 có sai số làm tròn: kiểm thử resume dùng `rtol=atol=1e-6` và kiểm RNG; không hứa bit-for-bit mọi backend.

## Test cuối, replay, báo cáo và UI

```bash
python scripts/cnc.py evaluate
python scripts/cnc.py replay --cutter c6
MPLCONFIGDIR=/tmp/cnc-mpl python scripts/cnc.py report
python -m streamlit run app.py --server.headless true --server.port 8501
```

Test chỉ sau selection. Intent test bất biến; gọi lại cùng selection dùng kết quả cached/hash, không chấm lại. Đổi model/selection sau test bị từ chối. Chấm ba model trên cùng cut đủ history, MAE/RMSE µm; không clip âm hoặc đổi RMSE thành “accuracy %”.

Event chỉ mang features/cut_id/nguồn, không wear. AI dự đoán trước; reference ghép riêng sau để đánh giá. Twin từ chối duplicate/gap/out-of-order, đổi dao/reset xóa history hiện tại nhưng giữ log cũ theo run_id. Replay phải khớp suy luận offline trên cùng cửa sổ.

UI tiếng Việt: Phát/Tạm dừng/Từng cut/Đặt lại, trạng thái, đồ thị, MAE/RMSE chỉ phần đã phát, không tương lai. C6 chỉ replay sau test cuối. Thời điểm xử lý phần mềm/tốc độ replay không phải thời gian/tốc độ máy.

`CNC_DT_SOFTWARE_TEST=1` chỉ dành cho test UI, luôn cảnh báo tổng hợp; mặc định không chấp nhận fixture như PHM. Chưa xác minh hosting/link public. Báo cáo `reports/index.html` tải độc lập; chạy server nội bộ không đồng nghĩa website đã triển khai.

## Xuất và khôi phục

Sau khi track mã trong Git:

```bash
python scripts/cnc.py export --output artifacts/cnc-deliverable.zip
```

ZIP chứa source/báo cáo, run/checkpoint và cache đặc trưng nhỏ nếu có; không raw, .venv, secrets. Kiểm CRC và ghi sidecar SHA256. Smoke/incomplete checkpoint chỉ cho resume, không là mô hình kết quả cuối. Khi chưa có dữ liệu, không tự tạo model để đưa vào gói.

```bash
unzip cnc-deliverable.zip -d restored
cd restored/source
bash scripts/cloud_install.sh
mkdir -p artifacts/phm2010 data/derived
# Chỉ copy khi các thư mục thực sự có trong ZIP:
cp -a ../run/. artifacts/phm2010/
cp -a ../prepared/. data/derived/
source .venv/bin/activate
python scripts/cnc.py replay
```

Kiểm SHA256 sidecar trước dùng. Fingerprint/cache hash được kiểm lại. Audit raw cần tải đúng archive; ZIP bàn giao không thay raw archive. Không giả định tệp/tiến trình còn ở task mới.

## Giới hạn

Chỉ ba cutter, điều kiện cụ thể; dự đoán wear sau cut, chưa RUL. Không chứng minh live connection, closed-loop, độ trễ CNC, tăng tuổi thọ dao hay hiệu quả kinh tế. PHM khác thí nghiệm A–J; không tái lập chính xác hoặc nhận 33.17/119.36 µm làm kết quả nhóm.

Chi tiết phương pháp: [docs/](docs/), [references/SOURCES.md](references/SOURCES.md). PDF gốc/bản dịch giữ nguyên. `setup_validation.json` là biên bản thiết lập ban đầu; trạng thái mới ở PROJECT_STATE.md.

---
## Bộ bàn giao ban đầu (lưu lịch sử)
Ngày: 16/11/2026. Đây là đặc tả và tài liệu triển khai, chưa phải hệ thống đã huấn luyện.

## Cách dùng
1. Giải nén. Đưa NỘI DUNG thư mục CNC_AI_DT_HANDOFF lên thư mục gốc của một repository GitHub riêng dành cho dự án.
2. Chọn repository đó trong môi trường Codex Cloud; đọc CLOUD_SETUP.md. Không cần VS Code hay Python trên PC.
3. Sau khi thiết lập và Publish môi trường, mở nhiệm vụ mới rồi sao chép PROMPT_START.md vào cuộc chat mới.
4. Codex đọc AGENTS.md và docs trước khi triển khai. Bắt đầu bằng kiểm tra dữ liệu và một lượt chạy nhỏ.

## Có trong gói
- Bài báo gốc đầy đủ hình/bảng/công thức, giấy phép CC BY 4.0.
- Bản dịch và hướng dẫn đọc tiếng Việt, có phân biệt giải thích bổ sung.
- Nguồn, kế hoạch dữ liệu, thuật toán, kiến trúc, đánh giá, tiêu chí nghiệm thu.
- Cấu hình thí nghiệm đề xuất, prompt khởi động và tiếp tục, script kiểm tra phần cứng cơ bản.

## Chưa có
Dữ liệu thô PHM 2010 (dung lượng lớn), dữ liệu A–J của bài gốc, mô hình đã học, kết quả RMSE của nhóm. Codex phải tải/kiểm tra dữ liệu trước khi tuyên bố chạy thành công. Không tái tạo dữ liệu bằng cách đoán từ ảnh đồ thị.

Đọc nhanh: docs/01_SCOPE.md → 02_DATA.md → 03_METHODS.md → 04_EVALUATION.md → 05_ARCHITECTURE.md → 06_IMPLEMENTATION.md.
