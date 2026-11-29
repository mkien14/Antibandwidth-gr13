# Dữ liệu thực nghiệm

- `results/kaggle/abp_kaggle_300s_24g_scamo_v3/`: kết quả và checkpoint của thí nghiệm v3; giữ để truy vết dữ liệu gốc của các phương pháp đối chứng.
- `results/kaggle/report_scl_nsc/`: bộ kết quả ghép để phân tích trong báo cáo, kết quả SCAMO mới, checkpoint và metadata nguồn. Xem README trong thư mục đó để phân biệt tập phân tích với thí nghiệm có thể tiếp tục chạy.
- `benchmark/`: runner, notebook Kaggle, công cụ kiểm tra và trực quan hóa; xem README trong thư mục đó.

Các kết quả từ phiên khác nhau cần được nhận diện bằng metadata, giới hạn chạy, phiên bản mã nguồn và nguồn dữ liệu; không tự coi là một thí nghiệm duy nhất.

## Mã nguồn đã chạy

- Kết quả SCAMO trong `report_scl_nsc` lấy từ lần chạy lại `abp_kaggle_300s_24g_scl_nsc_refactor` (chỉ SCAMO, một đợt 24 đồ thị), vì kết quả SCAMO của lần chạy `abp_kaggle_300s_24g_all_scl_nsc` bị mất.
- Gói `benchmark/kaggle/abp_kaggle_source.zip` ở commit `f11315c` cho đúng `source_sha256` của thí nghiệm v3 (`2e2c6e46…`); gói ở commit `320c0c0`, giữ nguyên tới hiện tại, cho đúng `source_sha256` của SCAMO SCL/NSC (`b3b183be…`). Mã trong `src/`, `data/hb/` và runner ở hai commit này giống mã đã chạy, chỉ khác ký tự xuống dòng.
- Sau đó, comment và docstring đã được bỏ khỏi các file Python, trừ `src/scamo_encoding.py`; logic không đổi nhưng mã băm tính từ repo không còn khớp `experiment.json`. Để tái lập, dùng `abp_kaggle_source.zip` hoặc checkout commit `320c0c0`.
