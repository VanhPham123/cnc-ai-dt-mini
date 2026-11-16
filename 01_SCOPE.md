# Phạm vi và mục tiêu
Câu hỏi: có thể dùng chuỗi tín hiệu gia công để ước tính mòn dao và cập nhật biểu diễn số của từng dao trong một khung phần mềm có thể kiểm tra được không?

Đầu ra MVP: một đối tượng ToolTwin có định danh cutter, số lượt cắt hiện tại, feature summary, estimated_wear_um, model_id, thời điểm xử lý, tình trạng dữ liệu và provenance. Có replay dữ liệu ghi sẵn, suy luận AI, giao diện và đánh giá riêng.

AI cung cấp ước tính mòn. Lớp twin duy trì trạng thái nhất quán của đối tượng và lịch sử cập nhật. Dữ liệu mới đi vào adapter; bộ xử lý tạo feature; LSTM suy luận; state store cập nhật; UI hiển thị. Phần reference wear phục vụ evaluator, không là đầu vào predictor.

Gọi đúng: “Nguyên mẫu AI-enhanced DT giám sát mòn dao được kiểm thử bằng dữ liệu gia công phát lại”. Chưa có đồng bộ trực tiếp hai chiều với máy, kiểm chứng độ trễ trong xưởng, camera tự đo, điều khiển vòng kín hay học online. Không cần dựng CNC 3D ở MVP. Nếu thêm hình 3D chỉ là minh họa, không phải mô phỏng vật lý mòn.

Giữ phần nghiên cứu gốc và phần thực hiện của nhóm tách biệt trong báo cáo. Bài gốc cung cấp lý do chọn phương pháp; dữ liệu PHM cung cấp căn cứ thí nghiệm cho nguyên mẫu.
