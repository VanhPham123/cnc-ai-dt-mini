# Dữ liệu và provenance
Ưu tiên nguồn chính thức S2. Trang PHM mô tả C1/C4/C6 có wear labels; khoảng 300 tệp lượt cắt mỗi record. Bảy cột: Fx,Fy,Fz (N), ax,ay,az (g), AE-RMS (V). Nhãn wear sau mỗi lượt, đơn vị 10^-3 mm = µm; không nhân thêm 1000 nếu số đã ở đơn vị này. Sampling 50 kHz theo nguồn.

Agent phải mở trang nguồn và lấy link cutter 1/4/6 hiện tại. Chưa tải dữ liệu trong gói này, chưa xác minh các tệp tải. Không giả định archive format chỉ dựa đuôi tệp. Kiểm tra dung lượng đĩa, tải có thể tiếp tục, checksum SHA256 tự tính (không gọi là checksum nhà phát hành), giải nén an toàn không path traversal. Kiểm tra điều kiện sử dụng trước tái phân phối; không đưa raw data vào git/ZIP kết quả.

Audit thực tế: tên thư mục; số CSV; số cột; header hay không; số hàng; NaN/Inf; tên các cột wear; đúng cut_id; cut thiếu/trùng; đơn vị; có bao nhiêu răng được đo. Không join theo thứ tự filesystem; join bằng cut_id đã parse và sort số.

Target MVP đề xuất: nếu có ba nhãn mòn từng răng, lấy mean của ba giá trị cho mỗi cut, lưu cả nhãn gốc và công thức. Đây là quyết định nhóm, không đồng nhất với average maximum flank wear đo nhiều vị trí của bài Springer. Nếu schema khác, dừng bước tạo target và xác minh tài liệu trước.

Không dùng C2/C3/C5 như có nhãn công khai mặc định; nguồn chính thức cảnh báo wear file của C3 từng phân phối là sai. Không lấy nhãn từ kho không rõ nguồn.

Mỗi record cần metadata: source_url, retrieved_at, archive_sha256, extracted_file_count, schema, units, label_definition, license_notes. Ghi data_manifest.json, audit.csv. Raw read-only; derived feature cache riêng.

Không có dữ liệu A–J gốc trong gói. Không trộn PHM và A–J như cùng điều kiện. Không cần tìm đủ mọi tài liệu tham khảo của bài để bắt đầu MVP.
