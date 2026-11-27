# Trạng thái hiện tại — Công thức, quét mòn, trái tim và dữ liệu đầu vào

## Phạm vi
Repository VanhPham123/cnc-ai-dt-mini; nhánh feature/light-synced-replay, kế thừa feature/formulas-wear-heart/4d50070 và feature/cnc-3d-viewer/1135fa0 và feature/cnc-replay/d761930. Giao diện có CNC3D, lực, công thức, quét dao minh họa, cắt rãnh trái tim/thay phôi và so sánh trước/sau học trọng số. Geometry tự dựng. Không thay phương pháp/split/target hoặc checkpoint đã đóng băng. Không Publish môi trường.

## M0 — cloud
Python3.12.14, PyTorch2.15.0+cpu, quota4CPU/RAM32GiB. Sau Publish, filedn.eu đã được phép và actual range GET trả206/applicationzip/ZIPsignature. Không cần GitHub token/API key mới. Không Publish tự động.

## M1 — dữ liệu thực đã tải và audit
- PHM10_train.zip từ mirror được người dùng cho phép, 3329224892 byte.
- MD5 khớp mirror 663f0980b9058a2c83a6bf110054215c.
- SHA256 tự tính 6f0c7118770c73685861ecf6551baa07db5336f5d5c37f4d60083828f41d823a.
- Không coi checksum mirror là bằng chứng đồng nhất archive PHM gốc.
- ZIP957entry, expanded9372417429byte; CRC đọc toàn bộ đạt. Raw read-only/hardlink, không sửa.
- C1/C4/C6 mỗi315cut,315nhãn; 7cột số hữu hạn, tổng208659000hàng, không thiếu/trùng hoặc join theofilesystem.
- Nhãn cut/flute_1/flute_2/flute_3; target mean3răng,10^-3mm=µm, không nhân1000. Mapping vật lý Fx/Fy/Fz(N),ax/ay/az(g),AE-RMS(V),50kHz theo PHM; không tự suy đơn vị từ số.
- Bằng chứng reports/data_audit_summary.json, source_access.json. Raw data/raw và cache data/derived không Git.

## M2–M4 — baseline, smoke, full và test đã chạy thật
- Lệnh: python scripts/cnc.py download; prepare; baseline; smoke; train; evaluate; replay (đều dùng .venv/bin/python tại rootrepo).
- C1train/C4validation/C6test;49feature,window10,scalerC1. Eligible306endpoint/cutter.
- Smoke small2epoch: wall4.3818s,peak~381MiB; technicalonly,khôngkếtquảcuối. Projection13.73s đủbudget600/trial1800total.
- Full3config: wall10.0415s; earlystop50/42/39epoch. Chọn medium bằng C4MAE9.8532µm trước mởC6.
- Final C6 cùng306cut: constant MAE31.8761/RMSE44.3146; Ridge MAE5.7666/RMSE7.5009; LSTMmedium MAE44.4419/RMSE69.3576µm.
- LSTM kém Ridge trênC6; KHÔNG tune/chọn lại sau test. Không tuyên bố Ridge được chọn bằng test cho thí nghiệm chính. UI cho so sánh frozen predictors.
- Predictions918rows, cut10..315; referenceđúngmean3răng; recompute metricskhớp1e-12. Replay315rows,first9warmup;306predictionLSTM khớp offline chính xác.
- Xem reports/PHM_EXPERIMENT.md, smoke_actual.json, experiment_actual.json. Mô hình/checkpoint/evaluation trong artifacts/phm2010, không Git.
- Giữ common.py/training.py/model.py/features.py byte-identical với contract đã huấn luyện; không train/evaluate mới để sửa số.

## M5 — CNC3D và lực
- app.py tích hợp renderer offline. Mesh máy/bàn/phôi/spindle/dao/cảm biến tự dựng; orbit/zoom/chọn popup; quay dao chỉ minh họa.
- src/cncdt/telemetry.py kiểm raw SHA, chọn hàng thật cho waveform, Fx/Fy/Fz summary từ cache đã hash; Fxy tính từngsample. Không thêm telemetry/y vào AI.
- Bản offline không chứa raw waveform; dùng summary/cached frozenpredictions và reference theo cut. FxyRMS tính từRMSFx/Fy; không bịa mean/min/max thiếu.
- Đã kiểm native WebGL scenePHM C6cut10, popup/RMS/spin; FxRMS4.689N,FxyRMS8.506N; zeroJSerrors/zeroexternalrequests.
- Main Streamlit đã chạy10cut thật và popup lực, không JSerror. Cloud preview tools không được cung cấp; dùng HTML offline tải xuống.
- Scene/telemetry tests và toàn suite phải đọc kết quả mới nhất reports/software_tests.xml; fixtures luôn được gắn nhãn riêng, không là thí nghiệmPHM.

## M6 — bàn giao và giới hạn
README.md/docs09 có cách xem và nguồn; web/vendor lưu Three.jsMIT/SRI. reports/index.html là báo cáo thật, sẽ tái tạo từ frozen metrics; ảnh3D/HTML/gói artifacts không raw sẽ xuất để tải xuống. Không Git raw/.venv/checkpoint/secrets.
Chưa liveCNC/camera/closedloop/FEM/RUL; không tái lập chính xác bài Springer hoặc dùng33.17/119.36µm làm kếtquảnhóm. Geometry/motion/relative dimensions chỉ minh họa, không thông số vận hành.

## M7 — công thức, quét mòn và phôi trái tim (17/11/2026)
- PDF tải lên trùng byte bản references; SHA256 cc56349a76911244dfa7afa5ea19a43ddc7cf05dc408a4a54067126711202266. Không sửa PDF/tài liệu đặc tả ban đầu.
- Giao diện hiển thị mean/std/RMS/P2P, FxyRMS, crest_abs, MAE/RMSE phần đã phát, N mẫu thực trong cut và số cut đủ prediction/reference. Chỉ dùng thống kê đã audit hoặc raw đã kiểm SHA. Crest tuyệt đối được ghi là biến thể khác Eq8; không suy mean/min/max Fxy từ thống kê từng trục.
- Nút Nhãn chi tiết mở mô hình dao phóng to và hiệu ứng quét; mỗi click tiến 1/5/10 cut đã ghi, mặc định10. Hình dùng reference ưu tiên, thiếu mới dùng AI; hiển thị nguồn. Hệ số4×/biến dạng là minh họa, không camera đo mới hoặc luật mòn theo click.
- Hoạt cảnh18s di chuyển dao theo đường trái tim, hạ ô phôi thành rãnh (không cắt rời);52×38ô,636ô tác động khi hoàn tất. Thay phôi chỉ sau hoàn tất, có lịch sử và không đổi cut/wear PHM.
- Native Chromium/WebGL kiểm pause/resume, kết thúc, chặn thay phôi sớm, thay qua hai chu kỳ; scan cut20→261 cho biến dạng tăng theo wear thực đã ghi. Không JSerror/không request ngoài. Bằng chứng reports/interactive_validation.json, ảnh artifacts/preview/.

## M8 — đầu vào và so sánh trước/sau học
- Bảng kênh/đơn vị/số cut/số mẫu/split/49features/window10/provenance PHM có trong giao diện. Nhãn không là đầu vào dự đoán.
- configs/paper_aj.json chép đúng Bảng3 A–J của bài DOI10.1007/s10845-025-02606-4, đối chiếu PDF gốc trang tạp chí1502. Springer trực tiếp bị proxy403; dùng PDF gốc trong references. Chưa có tín hiệu thô/nhãn A–J. Bảng tham số không được biến thành dữ liệu huấn luyện hoặc lực PHM.
- So sánh hồi cứu cùng306cửa sổ C6: epoch0 seed42, scalerC1 cố định có MAE132.4985/RMSE137.9116µm; LSTM đã học44.4419/69.3576µm; Ridge5.7666/7.5009µm. Giữ3dự đoán âm epoch0, không clip.
- C6 đã được mở trước tính năng mới này: không coi là test độc lập mới, không tune/fit/huấn luyện lại bằng C6. Kiến trúc/scaler đã chọn được giữ nguyên; epoch0 không có nghĩa toàn bộ hệ thống chưa đọc dữ liệu.
- comparison.py cô lập RNG khi tái tạo epoch0; chỉ đọc checkpoint/kết quả đóng băng đã xác minh. Checkpoint99c4b749a81639183bd0d30fa000fc23f4b39f62575e1b9ff77cf27e7d4511ff và predictions68ba769a083cbde1ec284a3f19f8c5591bf54270f2adabb8f11e5df0eb4d186d giữ nguyên.
- Chi tiết docs/10_FORMULAS_WEAR_HEART.md, docs/11_INPUTS_COMPARISON.md, reports/training_comparison.json.

## Kiểm tra và bàn giao mốc mới
- Toàn suite73tests đạt (9.83s); reports/software_tests.xml và software_validation.json. Frozen common.py/training.py/model.py/features.py vẫn byte-identical d761930.
- Native bản HTML đủ315cut/306prediction; cut1 không sai số, cut10 n218978/FxyRMS8.506N, cut315 MAE44.441882/RMSE69.357611µm. Đồ thị trước/sau chỉ hiện đến mốc đang phát; bảng A–J10hàng đúng0.084mm/răng tạiA.
- Lệnh đã chạy: `.venv/bin/python scripts/export_comparison.py --output artifacts/comparison --overwrite`; `.venv/bin/python scripts/export_3d.py --output artifacts/cnc3d-formulas-heart-learning.html`; pytest theo README. Không huấn luyện mới.
- HTML mới artifacts/cnc3d-formulas-heart-learning.html,1263974byte,SHA256 b8b9f7695398693de369c8c319a79146bd4239f76dffa1b804215963debca567, tự chứa thư viện/số liệu; không raw waveform/Python/mạng để xem. Có manifest SHA256. Trong iframe cloud chỉ có snapshot, ô sai số ghi rõ cut hiện tại; lịch sử toàn phần ở bộ phát bên ngoài.
- ZIP khôi phục artifacts/cnc-formulas-heart-learning.zip dùng scripts/cnc.py export sau khi track source; không raw/.venv/secrets. Nguồn Git và dữ liệu/cache/checkpoint là hai phần lưu trữ khác nhau. Tải artifact trước khi kết thúc vì tiến trình/tệp không được bảo đảm sống qua task.
- Mốc dữ liệu48f4aa7 và CNC3D1135fa0 đã push trên nhánh tiền nhiệm. Mốc tính năng e43846358f29c10b723aa7d3b312d26234db42fc đã push thành công lên feature/formulas-wear-heart; git ls-remote khớp SHA. Báo cáo git_persistence.json ghi lại commit triển khai được xác nhận; các cập nhật tài liệu bàn giao theo sau.

## Tiếp theo
Mở HTML offline để trình diễn; xem README để khôi phục UI Python từ ZIP. Muốn huấn luyện A–J cần thu nhận tín hiệu và nhãn gốc, xác minh schema/đơn vị và thiết kế split mới trước. Muốn mô phỏng cắt vật lý/camera thật cần dữ liệu, hình học và mô hình bổ sung; phần hiện tại chưa xác minh những khả năng đó.


## M9 — nền sáng và đồng bộ cắt/đồ thị (24/11/2026)
- Nhánh feature/light-synced-replay. Nền trắng/hồng nhạt/kem, điểm nhấn đỏ hồng; đổi màu đồ thị, popup và nền WebGL để đọc rõ trên nền sáng.
- Cắt trái tim khởi động từ cut1, đồng bộ tiến độ rãnh với index/314 và đồ thị315cut. Một đồng hồ performance.now điều khiển cả hai; không cộng thêm tiến độ theo renderframe. Tốc độ mặc định20cut/s; giữ1/2/4 và thêm10/20/40.
- Tạm dừng ở bộ phát hoặc Dừng cắt dừng cả hai; kéo thanh tiến/lùi tái dựng rãnh và cập nhật toàn bộ prefix đã chọn. Phát dữ liệu/Cắt trái tim tiếp tục; Đặt lại hoạt cảnh và Thay phôi mới đặt lại timeline. Khi chỉ có snapshot không sequence, hoạt cảnh độc lập18s vẫn dùng được.
- Đây là ánh xạ trình diễn theo cut, không thay lực, nhãn, predictions hoặc thí nghiệm. Không huấn luyện mới; bốn tệp lõi/checkpoint giữ nguyên.
- 74tests đạt (8.89s); native Chromium kiểm theme sáng, play/pause đồng bộ, seek tiến/lùi, đổi tốc độ, kết thúc cut315, thay phôi/reset, viewport600px không tràn ngang. Không lỗiJS/request ngoài. reports/light_sync_validation.json; ảnh artifacts/preview/light-synced.png.
- Đã xuất artifacts/cnc3d-light-synced.html; lệnh `.venv/bin/python scripts/export_3d.py --output artifacts/cnc3d-light-synced.html --overwrite`. Manifest cạnh HTML lưu SHA256. Xuất ZIP khôi phục mới artifacts/cnc-light-synced-project.zip theo README; không ghi đè gói mốc trước.
- Push mốc M9 thành công: 84d823cca2531f64752e4d53f44aaad6e986c252; đã đối chiếu git ls-remote nhánh feature/light-synced-replay. Bản ghi xác minh được lưu trong commit tài liệu theo sau.


## M10 — bàn giao sang tài khoản khác (27/11/2026)
- Nhiệm vụ: một ZIP chứa công việc/bối cảnh để không cần kể lại yêu cầu. Bổ sung 00_BAT_DAU.md, 01_BOI_CANH_TIEP_TUC.md, HANDOFF_STATE.json, verify_handoff.py, restore_handoff.sh và export_handoff.py.
- Gói mới giữ mã hiện tại, PDF/đặc tả, tất cả checkpoint best/last, cache C1/C4/C6, predictions/replay/comparison, HTML/ảnh/log và Git bundle các nhánh. Không kèm raw3.33GB/9.37GB hoặc .venv1.7GB/khóa; có URL/checksum để tải lại, cache đủ dùng mô hình và HTML. Không lồng các ZIP cũ bị trùng.
- File đích artifacts/CNC_AI_DT_HANDOFF_2026-11-27.zip; xem báo cáo xác minh bàn giao đi kèm. Không thay mô hình hoặc huấn luyện mới.
- Đã giải nén thử ở thư mục mới: SHA256 toàn bộ tệp khớp, tự phục hồi2PDF từ bundle và trùng byte bản gốc; clone bundle offline đạt; suy luận cut10 khớp58.25284194946289µm. Tái xuất HTML từ cache/mô hình phục hồi trùng byte bản nền sáng mới nhất. reports/handoff_validation.json lưu bằng chứng.
- PDF chỉ lưu một lần trong Git bundle để ZIP dưới32MiB; verify_handoff.py tự giải ra references, không cần mạng. Sau khôi phục có đủ PDF nguyên bản để đọc. Gói không chuyển bộ nhớ/tài khoản/quyền GitHub; người dùng tải ZIP lên tài khoản mới và nhắn đọc00_BAT_DAU.md.
