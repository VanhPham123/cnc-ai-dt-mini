# Công thức, quan sát mòn và cắt phôi minh họa

Phần mở rộng này giúp thuyết trình ba việc khác nhau: đọc tín hiệu gia công, AI ước tính độ mòn, rồi Digital Twin cập nhật cách biểu diễn trạng thái dao. Các con số PHM và dự đoán đã đóng băng là dữ liệu thực; hình dao biến dạng, hiệu ứng quét và hoạt cảnh cắt trái tim là minh họa do dự án dựng. Không đổi thí nghiệm, target, split hoặc checkpoint vì phần giao diện này.

## Mở bản xem

Tải `artifacts/cnc3d-formulas-heart-learning.html`, mở bằng Chrome/Edge hỗ trợ WebGL. Tệp tự chứa Three.js, mã giao diện và số liệu; không cần cài Python, mở GitHub hay truy cập CDN. Đây là tệp xem offline, chưa là website được triển khai công khai.

**Phát dữ liệu** chạy lần lượt 315 cut C6. **Từng cut**, thanh chọn và **Đặt lại dữ liệu** điều khiển mốc phát. AI đã tính trước bằng checkpoint đóng băng; trình duyệt không huấn luyện. Cut 1–9 chưa đủ cửa sổ 10 cut nên ước tính AI để trống. Đồ thị và sai số mặc định chỉ dùng phần đến mốc đang phát.

## Công thức và giá trị trên giao diện

Căn cứ là bản dịch PDF do người dùng gửi, trùng byte với `references/Ban_dich_va_giai_thich_AI_DT_mon_dao.pdf`, SHA256 `cc56349a76911244dfa7afa5ea19a43ddc7cf05dc408a4a54067126711202266`. Số trang dưới đây là trang PDF, không phải số trang tạp chí.

Với tín hiệu lực x có N mẫu trong một cut, giao diện có thể chọn Fx, Fy hoặc Fz. Thống kê được lấy từ cache đã kiểm hash, tính trên toàn bộ mẫu của cut, không chỉ những điểm lấy thưa để vẽ waveform.

| Đại lượng | Công thức | Nguồn và cách dùng |
| --- | --- | --- |
| Trung bình | μ = Σxᵢ/N | Tr.18, Eq2; N |
| Độ lệch chuẩn | σ = √[Σ(xᵢ−μ)²/N] | Tr.18, Eq3; ddof=0; N |
| RMS | RMS = √(Σxᵢ²/N) | Tr.18, Eq7; N |
| Peak-to-peak | P2P = max(x) − min(x) | Tr.18, Eq6; N |
| Lực tổng hợp XY | Fxyᵢ = √(Fxᵢ² + Fyᵢ²) | Tr.29, Eq19; N |
| Crest tuyệt đối của dự án | CFabs = max\|x\|/(RMS+10⁻¹²) | Biến thể dự án; không đơn vị. Eq8 bài gốc dùng max(x)/RMS |
| MAE | MAE = Σ\|ŷᵢ−yᵢ\|/M | Tr.32, Eq20; µm |
| RMSE | RMSE = √[Σ(ŷᵢ−yᵢ)²/M] | Tr.33, Eq21; µm |

M là số cut có đủ cả dự đoán và nhãn tham chiếu đến mốc phát hiện tại; loại cut warmup hoặc giá trị thiếu. Sai số hiện tại là AI trừ tham chiếu. Không chuyển RMSE thành “accuracy %”. Các công thức thống kê không tự suy ra mòn dao: mạng đã học mới ánh xạ chuỗi đặc trưng sang wear.

Trong bản offline không có waveform thô, vẫn tính được:

`RMS(Fxy) = sqrt(RMS(Fx)^2 + RMS(Fy)^2)`.

Đẳng thức này đúng khi Fx/Fy cùng các mẫu của cut. Không suy mean/min/max Fxy bằng công thức tương tự trên mean/min/max từng trục; những giá trị chưa có sẽ hiện “—”. Trong cloud, khi đọc raw thành công, Fxy từng mẫu được tính từ cặp Fx/Fy tương ứng. Nếu summary cũ thiếu std, có thể suy `sqrt(max(RMS²−μ²,0))` với chú thích sai số làm tròn; cache mới cung cấp std trực tiếp.

Mục mở rộng trên giao diện trình bày các cổng LSTM theo tr.20–21, Eq11–17: quên, ghi và xuất trạng thái. Đây là giải thích lý thuyết, không phải số đo các cổng đang chạy trong trình duyệt. Mô hình dự án có `Linear → ReLU → Dropout → Linear` sau hidden cuối; hidden không trực tiếp mang đơn vị µm. Nhãn đo ba lưỡi dao chỉ là mục tiêu/tham chiếu, không đi vào đầu vào dự đoán.

Không xuất số skew/kurt từ summary thiếu moment bậc 3/4, không dùng ký hiệu STFT bất thường trong Eq10 để tạo số liệu. Target PHM của dự án là trung bình ba nhãn răng, khác VBmax trong bài báo.

## Bấm nhãn để xem dao mòn dần

Bấm **Nhãn chi tiết · quét mòn** sẽ tạm dừng phát dữ liệu và mở hình dao phóng to. Mỗi click chuyển tới mốc đã ghi tiếp theo theo bước chọn 1/5/10 cut, mặc định 10 cut; tới cuối thì giữ cut cuối. Hiệu ứng vệt quét và số snapshot chỉ biểu diễn thao tác quan sát. Không tạo ảnh camera, nhãn mới hoặc phép đo mới.

Hình dao dùng mòn tham chiếu của cut nếu có; khi thiếu tham chiếu mới dùng ước tính AI. Hai giá trị và nguồn vẫn tách riêng. Nếu cả hai thiếu, giao diện không tự tạo wear. Hình học lưỡi dao, màu và vùng khuyết là biểu diễn khái niệm, không tái dựng biên dạng thật từ ảnh.

Hệ số vẽ **4×** làm thay đổi mức biến dạng trên hình học tương đối, có giới hạn để giữ hình dễ quan sát. Đây không phải tỉ lệ CAD hay kích thước vùng mòn đo bằng µm. PDF không cung cấp luật “mỗi click tăng bao nhiêu wear”; chương trình không ép nhãn tăng đều. Số liệu thật có thể không tăng ở mọi cut.

Bấm **Về máy CNC** hoặc **Góc nhìn gốc** để rời chế độ quan sát. Trong bản Streamlit, nên tạm dừng bộ phát bên ngoài trước khi dùng hoạt cảnh để tránh iframe được tạo lại khi đổi cut.

## Cắt rãnh trái tim và thay phôi

Bấm **Cắt trái tim** để bắt đầu hoạt cảnh khoảng 18 giây; thời gian này là tốc độ trình diễn, không phải thời gian gia công đo được. Bộ phát PHM tạm dừng. Dao di chuyển theo đường cong trái tim và hạ chiều cao các ô phôi trên vùng đi qua. Phôi có 52 × 38 ô; hình học được quản lý bằng một InstancedMesh.

Đường cong bổ sung do dự án chọn:

`x(t) = 16 sin³(t)`

`y(t) = 13 cos(t) − 5 cos(2t) − 2 cos(3t) − cos(4t)`, với `0 ≤ t ≤ 2π`.

Đường được chuẩn hóa và đặt trên mặt phôi minh họa. Các đơn vị hình vẽ không được xem là mm. Ô đã cắt vẫn còn chiều cao dương, tạo **rãnh trái tim**, chưa cắt rời một miếng trái tim. Số ô tác động không phải thể tích bóc vật liệu được đo hoặc dự đoán vật lý.

**Dừng cắt** giữ tiến độ; **Cắt trái tim** tiếp tục. **Đặt lại hoạt cảnh** đưa cùng phôi về ban đầu. **Thay phôi mới** chỉ khả dụng sau khi hoàn tất; thao tác tăng số phôi, ghi lịch sử hoàn tất và tạo lại mặt phôi. Nó không thay dao, không reset dữ liệu PHM, không tăng wear và không phát sinh nhãn huấn luyện.

Hoạt cảnh không dùng thông số cắt A–J để tính lực, rung, nhiệt hoặc mòn; không có FEM, tiếp xúc vật liệu hay mô hình tuổi thọ dao. Không lấy quỹ đạo minh họa làm lệnh điều khiển CNC thật.

## Dữ liệu đầu vào và LSTM trước/sau học

Phần thông tin dữ liệu phân biệt PHM đang được phát lại với bảng điều kiện A–J của bài báo. Chưa có tín hiệu thô và nhãn mòn A–J nên chưa thể huấn luyện hoặc tạo đường dự đoán A–J từ bảng điều kiện cắt.

So sánh LSTM epoch 0 với checkpoint đã học dùng cùng scaler fit C1, kiến trúc đã chọn và cùng cửa sổ C6. RMSE lần lượt **137,9116 µm** và **69,3576 µm**; Ridge đối chứng **7,5009 µm**. C6 đã được mở trong đánh giá trước đó; đây là minh họa hồi cứu, không phải test độc lập mới. Không huấn luyện bằng test hoặc chọn lại tham số sau so sánh. Xem [11_INPUTS_COMPARISON.md](11_INPUTS_COMPARISON.md) để đọc nguồn, bảng A–J và cách diễn giải đầy đủ.

## Xuất lại và khôi phục

Khi đã có cache cùng thí nghiệm đóng băng trong repository:

```bash
.venv/bin/python scripts/export_comparison.py --output artifacts/comparison
.venv/bin/python scripts/export_3d.py --output artifacts/cnc3d-formulas-heart-learning.html
```

Các lệnh từ chối ghi đè đích có sẵn; chỉ thêm `--overwrite` khi muốn tái tạo có chủ ý. Export đọc kết quả đã kiểm hash và tạo suy luận epoch 0, không huấn luyện hoặc chấm lại checkpoint trên test.

Gói `artifacts/cnc-formulas-heart-learning.zip` dùng để khôi phục mã, cache nhỏ và checkpoint theo hướng dẫn README. Kiểm sidecar SHA256 trước khi giải nén. Raw PHM và `.venv` không nằm trong gói; audit lại waveform cần tải đúng archive theo provenance. Không giả định tiến trình cloud hoặc tệp còn tồn tại trong nhiệm vụ mới.


## Bản giao diện sáng ngày 24/11/2026

Bản `artifacts/cnc3d-light-synced.html` thay hoạt cảnh độc lập bằng timeline chung khi có chuỗi315cut. Bấm Cắt trái tim bắt đầu từ cut1; mặc định20cut/s. Tạm dừng, kéo thanh chọn mốc tiến/lùi, Từng cut hoặc đổi tốc độ đều điều khiển đồ thị và tiến độ rãnh. Kéo lùi tái dựng bề mặt theo mốc mới. Đặt lại hoạt cảnh/Thay phôi mới đặt lại cả hai. Trường hợp chỉ có snapshot vẫn dùng hoạt cảnh độc lập18s. Nền sáng trắng/hồng/kem và đồ thị được đổi màu tương ứng. Các số liệu/mô hình giữ nguyên. Quy trình thao tác mới này thay phần hướng dẫn hoạt cảnh18s cho bản HTML trước.
