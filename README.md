# Bộ bàn giao CNC AI-enhanced DT mini
Ngày: 16/11/2026. Đây là đặc tả và tài liệu triển khai, chưa phải hệ thống đã huấn luyện.

## Cách dùng
1. Giải nén toàn bộ vào một thư mục riêng trên PC Windows.
2. Mở thư mục CNC_AI_DT_HANDOFF làm dự án cục bộ trong Codex.
3. Sao chép PROMPT_START.md vào cuộc chat mới.
4. Codex đọc AGENTS.md và docs trước khi triển khai. Bắt đầu bằng kiểm tra dữ liệu và một lượt chạy nhỏ.

## Có trong gói
- Bài báo gốc đầy đủ hình/bảng/công thức, giấy phép CC BY 4.0.
- Bản dịch và hướng dẫn đọc tiếng Việt, có phân biệt giải thích bổ sung.
- Nguồn, kế hoạch dữ liệu, thuật toán, kiến trúc, đánh giá, tiêu chí nghiệm thu.
- Cấu hình thí nghiệm đề xuất, prompt khởi động và tiếp tục, script kiểm tra phần cứng cơ bản.

## Chưa có
Dữ liệu thô PHM 2010 (dung lượng lớn), dữ liệu A–J của bài gốc, mô hình đã học, kết quả RMSE của nhóm. Codex phải tải/kiểm tra dữ liệu trước khi tuyên bố chạy thành công. Không tái tạo dữ liệu bằng cách đoán từ ảnh đồ thị.

Đọc nhanh: docs/01_SCOPE.md → 02_DATA.md → 03_METHODS.md → 04_EVALUATION.md → 05_ARCHITECTURE.md → 06_IMPLEMENTATION.md.
