# Cách dùng trên Codex Cloud
Bản này thay hướng triển khai PC bằng cloud; phương pháp và tài liệu gốc giữ nguyên.

## Repository và thiết lập
- Nên dùng một repository riêng, private, ví dụ cnc-ai-dt-mini. Tên khác vẫn được; phải kiểm tra nội dung trước. Không đưa dự án này đè lên ứng dụng Invitation đang có nếu không liên quan.
- Upload các tệp/thư mục đã giải nén vào root repo, để AGENTS.md và README.md ở root; không chỉ upload một ZIP.
- Description gợi ý: Educational CNC tool-wear AI-enhanced Digital Twin prototype using real PHM data and causal replay. Python/PyTorch/Streamlit, CPU-first, reproducible experiments.
- Package manager domains: bật. Public internet có thể giữ tắt, thêm phmsociety.org và cdn.teamholistic.net cho nguồn dữ liệu; link.springer.com và doi.org cho bài báo. Nếu có redirect sang host khác, kiểm tra host thực rồi bổ sung; danh sách này không bảo đảm mọi tải về đều thành công. Các PDF đã có sẵn trong references.
- HTTP secrets/environment variables: chưa cần cho bản chạy dữ liệu công khai. Không dán khóa API vào chat/repo. Không cần OpenAI API để chạy LSTM.
- Privacy Only me phù hợp. Start skill không bắt buộc.
- Install script: dùng `bash scripts/cloud_install.sh` khi file đã nằm trong repo. Script chỉ cài môi trường, không tải dữ liệu hay huấn luyện. Kiểm thử setup, sửa lỗi nếu có, rồi Publish/republish và kiểm tra trong nhiệm vụ mới.

## Ngân sách và thí nghiệm
Kiểm tra CPU/RAM/disk/network. Cấu hình thời gian trong mini.json chỉ là trần do dự án đề xuất, không phải cam kết thời lượng của cloud. Chạy baseline rồi smoke test 2 epoch với một cấu hình; đo thời gian và memory. Giữ nguyên split khoa học; tập nhỏ chỉ để kiểm thử kỹ thuật, không báo cáo như kết quả đầy đủ. Nếu hết ngân sách giữa trial, đánh dấu incomplete và resume; không so kết quả chưa hoàn tất như trial hoàn tất. Không tự động giảm dữ liệu kiểm tra để tạo kết quả đẹp.

## Lưu bền vững và khôi phục
GitHub: code, dependency lock, cấu hình, nguồn, tiến độ, báo cáo nhỏ và metrics thật. Không raw data/checkpoints/.venv/secrets. Dữ liệu cần nguồn và hash để tải lại. Checkpoint/scaler/features khi được phép lưu: xuất artifact có thể tải xuống hoặc nơi lưu đã được người dùng cấp quyền; xác minh thao tác lưu thành công. Không giả định phiên cloud mới có file hay background process cũ. Commit local chưa đồng nghĩa push thành công. Cung cấp ZIP/patch nếu không push được. Resume phải kiểm tra hash dữ liệu, split, scaler, model/optimizer/RNG state và phiên bản trước khi tiếp tục.

## UI và kết quả
Hoàn thiện UI replay nhưng kiểm tra khả năng preview/forward port của môi trường thực tế. Không có preview thì xuất HTML tĩnh kèm hình và bảng; không hứa link website lâu dài. Triển khai hosting là bước riêng. Không gửi phép đo tham chiếu vào mô hình khi replay.

## Nguồn thiết lập
https://learn.chatgpt.com/docs/environments/cloud-environments
https://learn.chatgpt.com/docs/models
Đọc lại tài liệu hiện hành khi setup. Gói chưa được chạy cài đặt/huấn luyện trong môi trường cloud của người dùng.
