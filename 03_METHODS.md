# Thuật toán MVP — quyết định thiết kế của nhóm
## 1. Biểu diễn mỗi lượt cắt
MVP dùng một feature vector cho toàn bộ tín hiệu mỗi lượt cắt, dự đoán wear đo sau lượt đó. Đây là khác biệt có chủ ý với cửa sổ nửa giây của bài gốc; tránh tự nội suy nhãn wear chưa được nguồn hỗ trợ.
Đọc từng cut, kiểm tra dữ liệu. Ban đầu dùng toàn bộ record cut hợp lệ, chưa tự chọn ngưỡng loại vùng cắt. Nếu thêm segmentation phải kiểm tra tín hiệu và ghi quy tắc; ngưỡng học từ train, không chỉnh theo test.

Với từng kênh x gồm N mẫu:
mean = sum(x)/N; std = sqrt(mean((x-mean)^2)); RMS = sqrt(mean(x^2)); max; min; P2P=max-min; crest=max(abs(x))/(RMS+epsilon).
MVP: 7 features x 7 channels = 49 features. Quy ước crest dùng trị tuyệt đối là thiết kế nhóm, khác max/RMS ở bảng bài gốc. Nêu rõ ddof=0. Không thêm spectral kurtosis ở MVP; có thể mở rộng sau bằng nguồn S6, không sao chép lỗi phương trình (10) bài gốc.

## 2. Scaling và chuỗi
Fit StandardScaler chỉ trên các cut của cutter train. Cache theo source hash + feature version. Cửa sổ L=10 cut liên tiếp (đề xuất, không phải bài gốc): X[t-L+1:t], target y[t]. Không vượt ranh giới cutter, không dùng cut tương lai. Cần L cut mới có dự đoán; UI ghi warming up cho L-1 cut đầu. Đánh giá mọi baseline trên cùng các cut đủ history.

## 3. Baseline và LSTM
Baseline 1: constant mean wear của tập train. Baseline 2: Ridge trên feature vector cut hiện tại, alpha=1 cố định, dùng scaler train.
LSTM: input [batch,L,49], một lớp một chiều; output hidden bước cuối → Linear(hidden,fc) → ReLU → explicit Dropout(p) → Linear(fc,1). Đây là kiến trúc nhóm, không tuyên bố giống hoàn toàn bài báo.
Chú ý torch.nn.LSTM(dropout=p) không áp dụng dropout giữa lớp khi chỉ có một lớp; dùng nn.Dropout ở head theo đặc tả.

Cơ chế tham chiếu S3:
i=sigmoid(W_i x+U_i h_prev+b_i); f=sigmoid(...); g=tanh(...); o=sigmoid(...)
c=f*c_prev+i*g; h=o*tanh(c). Dấu * là nhân từng phần tử.
Huấn luyện cập nhật trọng số; suy luận chỉ cập nhật tính toán trạng thái. MVP dùng cửa sổ cố định, reset hidden cho từng window và recompute causal window; không tiếp tục hidden giữa các window chồng lấn để tránh đếm lại dữ liệu. Replay phải cho kết quả giống batch inference trên cùng window.

Adam lr=0.001, MAE loss, tối đa 80 epochs, early stopping val MAE patience=10, restore best. Chọn CPU mặc định; seed=42. Không clip độ mòn dự đoán về 0 khi chấm điểm mà không công bố; báo giá trị âm nếu xuất hiện.

## 4. Chọn cấu hình
Ba cấu hình định trước trong configs/mini.json. Đây là so sánh nhỏ, không gọi là Bayesian optimization. Chỉ sau MVP có thể thêm Optuna TPE (không gọi là GP của bài) hoặc GP-based Bayesian optimization nếu có lý do. Không bắt buộc 150 vòng.

## 5. Pseudocode
load and audit raw → define labels → freeze cutter split → extract per-cut features
fit scaler(train) → build causal windows separately per cutter
for each fixed config: train on train; early stop/select on validation
freeze chosen checkpoint → evaluate test once → save predictions and metrics
replay heldout features in order → predict causal window → update ToolTwin
reference labels flow only to evaluator/UI comparison panel.
