# Benchmark

- `run_sat_vs_ilp_cp.py`: chạy các phương pháp theo cấu hình ở đầu file. Lệnh `python experiments/benchmark/run_sat_vs_ilp_cp.py` dùng giới hạn và output được cấu hình trong file; đọc các giá trị trước khi chạy. Runner mặc định ghi CSV và log tại đây.
- Để đối chiếu hai bản Order, đặt `METHODS = ["order", "order_nonincremental"]` và chọn một `OUTPUT` riêng. Cả hai thử ngưỡng theo thứ tự tăng dần. Bản `order_nonincremental` nạp ràng buộc gán nhãn và các cửa sổ của ngưỡng hiện tại vào một Glucose3 mới ở mỗi bước.
- `audit_scamo_structure.py`: audit cấu trúc SCAMO; kết quả không phải số đo thời gian benchmark.
- [SCL tham chiếu](../../third_party/AntiBandwidthSCL/README.md) có mã C++ gốc của nhóm tác giả. Sau khi chạy `python third_party/AntiBandwidthSCL/build_glucose.py`, chọn `scamo_reference` trong runner để giải công thức gốc bằng Glucose3.
- [Order và SCL trên Kaggle](kaggle/README.md#order-và-scl-tham-chiếu) dùng 10 đợt, mỗi đợt chạy hai phương pháp bằng Glucose3.
- `test_benchmark.py`: kiểm tra runner.
- `kaggle/abp_kaggle.ipynb`: nguồn notebook Kaggle. Kiểm tra notebook và hash SCAMO bằng `python experiments/benchmark/kaggle/sync_notebook.py --check`. Để tạo file các cell cục bộ, dùng `--export`; file này được Git bỏ qua.
- `kaggle/abp_kaggle_source.zip`: gói nguồn/dữ liệu Kaggle được giữ với cấu trúc `abp_source/benchmark/` như thí nghiệm đã chạy. Thư mục benchmark trong ZIP khác vị trí của runner local; khi cập nhật gói cho thí nghiệm mới phải đối chiếu hash và cấu hình checkpoint.
- [`../visualize/`](../visualize/README.md): notebook và hình dựng từ CSV kết quả. Có thể chạy notebook riêng sau khi đã có kết quả benchmark.

Khi tiếp tục một thí nghiệm, dùng checkpoint và cấu hình phù hợp với chính thí nghiệm đó.
