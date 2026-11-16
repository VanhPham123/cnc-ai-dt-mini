# Thứ tự triển khai và chạy dài
M0: kiểm kê Python, CPU/RAM/disk, backend ML; tạo .venv; ghi versions. CPU-only là đường chuẩn. Kiểm tra tài nguyên cloud; không giả định có GPU. Đọc CLOUD_SETUP.md; đo smoke test trước khi phân bổ ngân sách chạy.
M1: tải/audit C1,C4,C6; báo nguồn, tệp, nhãn, số cut thực. Nếu nguồn lỗi giữ chương trình nhận dữ liệu thủ công và ghi blocker. Không giả vờ tải thành công.
M2: feature cache và baseline; chứng minh units/split đúng.
M3: một LSTM smoke run 2 epochs trên subset train, không báo kết quả như thí nghiệm hoàn chỉnh. Đo runtime/RAM rồi dự toán full run.
M4: ba cấu hình, lựa chọn bằng val; đóng băng checkpoint; test; CSV/plots/report.
M5: state store + replay + UI; kiểm tra nhân quả và giống kết quả offline.
M6: hướng dẫn chạy cloud và phục hồi ở phiên mới, các lệnh chạy, báo cáo và giới hạn.

Cấu hình budget được đặt trước trong JSON. Lượt dài chạy độc lập từ terminal, stdout/log file, lưu checkpoint best/last. Resume cần model+optimizer+epoch+RNG+scaler+config+split+data hash. Khi hash khác, từ chối resume để tránh trộn thí nghiệm. Viết checkpoint atomic.
Không cần gọi LLM trong training loop. Giữ app UI tách training worker. Không để đóng tab UI gây mất job đang chạy. Không cam kết sống qua reboot; checkpoint giúp tiếp tục. Hướng dẫn giữ máy bật, không sleep khi user chủ động chạy qua đêm.

Thư viện dự kiến: numpy,pandas,scipy,scikit-learn,torch,streamlit,plotly,pytest. Agent chọn phiên bản tương thích thực tế, cài và khóa phiên bản sau kiểm tra. Không cần API key cho huấn luyện hoặc replay.
