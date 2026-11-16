Hãy triển khai bộ khung mini CNC AI-enhanced Digital Twin trong thư mục này. Đọc AGENTS.md, README.md và toàn bộ docs trước. Tôi là sinh viên cơ khí, cần hiểu mục đích từng bước để thuyết trình.

Dùng bài gốc làm cơ sở phương pháp, ưu tiên dữ liệu thực PHM 2010 C1/C4/C6 sau khi kiểm tra nguồn, tệp và nhãn. Đây là nguyên mẫu DT dùng dữ liệu phát lại, không phải bản tái lập đầy đủ thí nghiệm A–J.

Hãy kiểm tra môi trường PC và dữ liệu trước, triển khai bằng Python/PyTorch/Streamlit theo từng mốc. Chạy baseline, một LSTM nhỏ, sau đó mới thử các cấu hình còn lại nếu lượt nhỏ thành công. Áp dụng phân chia dữ liệu và chống rò rỉ theo docs/04_EVALUATION.md. Cần mã huấn luyện có checkpoint/resume, giao diện replay, biểu đồ đo–dự đoán, RMSE/MAE và tài liệu tiếng Việt. Không bịa kết quả, không thay dữ liệu thật bằng giả lập khi không tải được dữ liệu.

Hãy thực hiện chứ không chỉ đưa kế hoạch. Nếu một khâu bị chặn, ghi rõ nguyên nhân, hoàn thành các khâu độc lập còn lại và chỉ hỏi thông tin thực sự thiếu. Trước lượt tối ưu dài, đo thời gian một lượt nhỏ và báo dự toán có căn cứ. Luôn cập nhật PROJECT_STATE.md để tôi có thể tiếp tục ở phiên sau.
