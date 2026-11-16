# Trạng thái hiện tại — CNC 3D / PHM replay

## Phạm vi
Repository VanhPham123/cnc-ai-dt-mini; nhánh feature/cnc-3d-viewer, kế thừa feature/cnc-replay/d761930. Người dùng yêu cầu mở rộng thêm CNC3D và popup Fx/Fy/Fz/Fxy; chưa có CAD nên geometry tự dựng. Không thay phương pháp/split/target hoặc mô phỏng vật lý.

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

## Tiếp theo
Bản offline315cut đã kiểm native Play/Pause/Step/Reset/slider, giữcamera, warmup9cut, kếtthúctựdừng; zeroJSerrors/zeroexternalrequests. Toàn suite65tests đạt. HTML artifacts/cnc3d-offline.html có315cut/306frozenpredictions, khôngrawwaveform, cóSHA256sidecar. Mã/kếtquả trên feature/cnc-3d-viewer; milestonedata48f4aa7 đãpush, milestone3D sẽverifyremoteSHA. Không Publish.
Lệnh tái tạo HTML: .venv/bin/python scripts/export_3d.py (thêm --overwrite khi cố ý thay tệp đã có). ZIPkhôiphục dùng scripts/cnc.py export, khôngraw/.venv/secrets. Các tiến trình không bảo đảm sống qua task; tải artifact trước khi kết thúc.
