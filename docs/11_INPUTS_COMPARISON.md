# Dữ liệu đầu vào và minh họa LSTM trước/sau học trọng số

Mục này giúp giải thích vì sao mô hình cần học từ dữ liệu và vì sao học xong vẫn có thể sai trên dao khác. Giao diện có hai nguồn thông tin riêng: dữ liệu PHM thực đang phát lại và điều kiện A–J trong bài báo. Đổi lựa chọn nguồn chỉ đổi bảng thông tin, không đổi dữ liệu đưa vào AI.

## Dữ liệu thực của chương trình

PHM Society 2010 gồm C1/C4/C6, mỗi dao 315 cut. Mỗi tệp tín hiệu có bảy cột: lực Fx/Fy/Fz (N), gia tốc ax/ay/az (g), AE-RMS (V), lấy mẫu 50 kHz theo tài liệu nguồn. Nhãn là mòn ba lưỡi dao (µm), ghép cùng `cut_id`; mục tiêu dự án là trung bình ba nhãn. Từng cut được rút thành 49 đặc trưng (7 thống kê × 7 kênh), dùng cửa sổ 10 cut liên tiếp để ước tính mòn ở cut cuối. Chín cut đầu chưa đủ cửa sổ. Nhãn đo không nằm trong đầu vào AI.

Scaler chỉ fit trên C1 và được giữ nguyên. C1 dùng huấn luyện trọng số, C4 dùng chọn cấu hình, C6 chỉ đánh giá sau đóng băng. Đây không phải thí nghiệm A–J trong bài báo. Mô hình chỉ dùng đặc trưng tín hiệu, không nhận các cột điều kiện cắt A–J.

Dữ liệu đã tải từ mirror người dùng cung cấp, kiểm MD5 mirror và CRC ZIP, tính SHA256 archive `6f0c7118770c73685861ecf6551baa07db5336f5d5c37f4d60083828f41d823a`. Checksum này xác định bản dữ liệu đã dùng, không chứng minh đồng nhất với archive chính thức. Giữ trích dẫn [PHM Society](https://phmsociety.org/phm_competition/2010-phm-society-conference-data-challenge/) và dấu vết mirror trong manifest. Không đưa dữ liệu thô vào Git.

## Hai trạng thái trọng số

1. **Epoch 0:** tạo lại đúng kiến trúc của cấu hình đã chọn và seed 42, chưa thực hiện bước tối ưu trọng số; dùng cùng scaler C1 và cùng cửa sổ đặc trưng.
2. **Sau học:** dùng các dự đoán C6 đã lưu và kiểm hash của checkpoint đóng băng, được học trên C1 và chọn trên C4. Không huấn luyện thêm hoặc chọn lại bằng C6.

Epoch 0 không có nghĩa toàn hệ thống chưa từng đọc dữ liệu: scaler và kiến trúc đã có. Đây là minh họa tác động của trọng số học được với tiền xử lý cố định. Đầu ra ngẫu nhiên có thể âm; chương trình không cắt về 0 để tạo vẻ hợp lý. Sai số MAE/RMSE tính bằng µm, cùng 306 cut 10–315. Đồ thị và bảng sai số mặc định chỉ hiện các cut đến mốc phát lại; bảng tổng C6 nằm trong mục mở rộng có nhãn rõ.

**C6 đã được mở trong lần đánh giá trước khi thêm tính năng này.** So sánh epoch 0 là phân tích hồi cứu bổ sung, không phải một lần test độc lập mới; không dùng nó để điều chỉnh seed, kiến trúc, tham số hoặc chọn lại mô hình. Kết quả cuối của thí nghiệm ban đầu được giữ nguyên. Việc LSTM cải thiện so với epoch 0 không chứng minh LSTM là lựa chọn tốt nhất: Ridge đối chứng có thể tổng quát tốt hơn. Bảng toàn C6 có cả Ridge để tránh kết luận sai này.

Số liệu đã xuất từ dữ liệu PHM thật, cùng 306 cửa sổ C6 (cut 10–315):

| Trạng thái/mô hình | MAE (µm) | RMSE (µm) |
| --- | ---: | ---: |
| LSTM epoch 0, seed 42, scaler C1 cố định | 132,4985 | 137,9116 |
| LSTM medium đã học trên C1, chọn trên C4 | 44,4419 | 69,3576 |
| Ridge đối chứng đã đóng băng | 5,7666 | 7,5009 |

LSTM epoch 0 có ba dự đoán âm. Checkpoint đã học có MAE thấp hơn epoch 0 nhưng vẫn kém Ridge rõ rệt trên C6. Không đổi lựa chọn/checkpoint dựa trên bảng này. Mô hình medium có best epoch 32; thời điểm dừng của lượt huấn luyện và best epoch là hai khái niệm khác nhau. Hash checkpoint được giữ nguyên: `99c4b749a81639183bd0d30fa000fc23f4b39f62575e1b9ff77cf27e7d4511ff`.

Tạo artifact bằng:

```bash
.venv/bin/python scripts/export_comparison.py \
  --prepared data/derived --run-dir artifacts/phm2010 \
  --output artifacts/comparison
```

Thư mục xuất chứa `comparison.json` (metadata, dự đoán, binding hash), `predictions.csv`, `metrics.json` và `checksums.json`. Đây là số liệu suy luận/nhãn tham chiếu từng cut, không có tín hiệu thô hoặc checkpoint. Hàm `build_comparison()` chỉ tạo trọng số epoch 0, tính dự đoán và đọc kết quả mô hình đã đóng băng; không ghi đè kết quả đánh giá ban đầu.

## Bảng điều kiện A–J

[Bài báo Springer](https://link.springer.com/article/10.1007/s10845-025-02606-4), bảng 3, trang tạp chí 1502, liệt kê Vc (m/phút), fz (mm/răng), n (vòng/phút), Vf (mm/phút), ae/ap (mm). Giá trị trong `configs/paper_aj.json` đã đối chiếu PDF gốc `references/Original_Springer_AI_DT.pdf`, SHA256 `071823f5dc0b26a8b0ebc9fb62b87eaa809ab394c11d973f6efef7b23f40af4c`, và bảng người dùng cung cấp. Truy cập trực tiếp Springer bị proxy trả HTTP 403 trong phiên này; bảng PDF cục bộ là bằng chứng kiểm tra.

**Chưa có tín hiệu thô và nhãn mòn từng lượt A–J.** Không thể huấn luyện LSTM hoặc tính đường trước/sau từ chỉ 10 hàng điều kiện cắt. Các con số 33,17 và 119,36 µm của bài báo thuộc các kịch bản đánh giá khác nhau; không phải hai trạng thái trước/sau trong dự án này. Chương trình không chép chúng làm kết quả của mình. Nếu có dữ liệu A–J thực trong tương lai, cần xác minh schema/đơn vị/cách chia tập và tạo thí nghiệm mới trước khi huấn luyện.
