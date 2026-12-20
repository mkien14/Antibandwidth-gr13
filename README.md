# SAT Encodings for the Antibandwidth Problem

Nghiên cứu bài toán Antibandwidth (ABP) với ba mã hóa SAT incremental và bốn phương pháp tối ưu trực tiếp.

| Thư mục | Nội dung |
| --- | --- |
| `src/` | Các bộ giải Pairwise, Order, SCAMO SCL/NSC, CPLEX CP, CPLEX MIP, Gurobi, CP-SAT và đọc đồ thị. |
| `third_party/AntiBandwidthSCL/` | Mã SCL tham chiếu của tác giả và chương trình xuất mệnh đề cho Glucose3. |
| `data/hb/` | 24 đồ thị Harwell–Boeing dùng trong benchmark. |
| `experiments/benchmark/` | Runner, kiểm tra, audit SCAMO và notebook Kaggle. |
| `experiments/results/kaggle/` | Kết quả, checkpoint và metadata thực nghiệm. |
| `experiments/visualize/` | Notebook dựng hình, dữ liệu phụ và hình xuất ra. |
| `tests/` | Kiểm tra các phương pháp. |

## Kết quả thực nghiệm

[`experiments/results/kaggle/abp_kaggle_1800s_24g_all/results.csv`](experiments/results/kaggle/abp_kaggle_1800s_24g_all/results.csv)
chứa kết quả của bảy phương pháp trên 24 đồ thị, với giới hạn 1.800 giây và 24 GiB cho mỗi lượt. Nguồn, cấu hình và checksum được ghi trong [README thực nghiệm](experiments/README.md). Giá trị `best_k` ở trạng thái `Timeout` hoặc `MemoryLimit` là cận dưới khả thi.

## Thực nghiệm và hình vẽ

- [`experiments/benchmark/kaggle/abp_kaggle.ipynb`](experiments/benchmark/kaggle/abp_kaggle.ipynb) là notebook benchmark chính. 
- Chạy [abp_visualization.ipynb](experiments/visualize/abp_visualization.ipynb) để dựng các hình từ kết quả đã lưu. Các bản PDF và PNG nằm trong [experiments/visualize/figures/](experiments/visualize/figures/). Xem [hướng dẫn dựng hình](experiments/visualize/README.md) để cài môi trường và chạy notebook.
- `experiments/benchmark/sat_vs_ilp_cp.csv` và `experiments/benchmark/logs/` là output của runner cục bộ, không phải CSV tổng hợp dùng cho báo cáo.


