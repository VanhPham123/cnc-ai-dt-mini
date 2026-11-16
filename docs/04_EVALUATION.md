# Đánh giá trung thực
MVP split đề xuất cố định: train C1, validation C4, test C6. Đây là thiết kế giáo dục có dữ liệu ít, không phải chứng minh khái quát hóa rộng. Ghi split trước khi nhìn kết quả test.

Không random split cửa sổ cùng cutter. Không fit scaler trên toàn dataset. Không dùng wear, số đo tương lai, nội suy từ tương lai làm input. Không tăng cường val/test. Không chọn cấu hình, seed, ngưỡng hay smoothing dựa vào test.

MAE = mean(abs(pred-y)); RMSE = sqrt(mean((pred-y)^2)), đơn vị µm. R² tùy chọn, chỉ tính khi target có variance > 0. Cần bảng n_samples, MAE, RMSE; predictions.csv gồm cutter_id,cut_id,y_true_um,y_pred_um,model_id,split. Chấm Ridge, constant và LSTM trên cùng tập cut.

Sau khi chọn cấu hình bằng val, test C6 một lần cho báo cáo chính. Nếu sửa mô hình sau xem test, phải ghi kết quả exploratory và không gọi test độc lập nữa.

Mở rộng tùy tài nguyên: predeclare ba outer folds, mỗi cutter làm test một lần; trong hai cutter còn lại, một train/một val theo bảng cố định. Không dùng outer test để chọn thiết kế chung. Báo từng fold và số cutter chỉ là 3; không suy diễn hàng trăm cut thành hàng trăm thí nghiệm độc lập.

Không so trực tiếp RMSE nhóm với 33.17/119.36 µm để kết luận vượt bài gốc: dataset, target, chế độ, sampling và protocol khác. Không quy RMSE thành phần trăm accuracy.
Không gọi latency replay là độ trễ toàn hệ thống CNC thật. Tách inference_ms, processing_ms, replay display speed; có warmup và thống kê trên phần cứng đã đo.

Kết quả tốt hay kém đều lưu. Báo giới hạn: ít cutter, điều kiện cụ thể, target sau lượt cắt, chưa RUL, chưa live closed-loop.
