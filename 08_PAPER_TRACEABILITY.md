# Đối chiếu với bài Springer S1
Bài gốc: camera đo mòn sau cut; đa cảm biến + dữ liệu NCK; segmentation; features nửa giây; LSTM; augmentation; Bayesian GP; DOE A–J; B validation; mới cùng thông số B chạy live. Số 33.17 µm là validation, 119.36 µm là live new run. Hai số đều dùng AI.

MVP: PHM public data thay nguồn; không camera live; feature mỗi cut và sequence nhiều cut; explicit LSTM head; 3 configs fixed; no augmentation mặc định; replay thay live connection. Tất cả là đề xuất nhóm.

Điểm đọc thận trọng: source Eq10 STFT có số mũ bất thường; không dùng làm code chuẩn. Fig18 axis MSE trong khi mô tả MAE. Test B không được giải thích tiêu chí chọn. Bài không đưa đủ training recipe để tái tạo số chính xác. Bốn network là cấu hình khác, không phải bốn dataset live. Online inference/state update không phải online retraining. Title tool life nhưng output đánh giá là wear, không tự tuyên bố RUL.

Dùng bản gốc PDF làm thẩm quyền khi bản dịch khác. Bản dịch là trợ giúp học tập; các box giải thích không phải nội dung tác giả. Đừng chuyển nhận định thương mại trong introduction thành kết quả nhóm đã đo.
