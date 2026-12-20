# Trực quan hóa kết quả ABP

Mở [abp_visualization.ipynb](abp_visualization.ipynb) từ bản checkout của dự án và chạy **Run All**.
```bash
python -m pip install notebook cnsplots==0.8.0 python-sat==1.9.dev15
python -m jupyter notebook experiments/visualize/abp_visualization.ipynb
```

Notebook đọc [CSV tổng hợp](../results/kaggle/results_all_methods.csv) của 216 lượt chạy trên 24 đồ thị với giới hạn 1.800 giây và 24 GiB. Hình 2–5 dùng dữ liệu của năm phương pháp SAT. Hình phân bổ thời gian đọc thêm [chẩn đoán đợt gốc](../results/kaggle/abp_kaggle_1800s_24g_all/sat-diagnostics.csv) và [chẩn đoán đợt bổ sung](../results/kaggle/sat_variants_1800s_24g/sat-diagnostics.csv). [hb_bounds.csv](hb_bounds.csv) cung cấp kích thước đồ thị và các cận công bố. [encoding_size.csv](encoding_size.csv) ghi 120 dòng đếm số biến và mệnh đề ở ngưỡng tham chiếu chung. Các cột `active_variables` và `active_clauses` giả sử xét liên tiếp các ngưỡng đối với bản incremental. Việc dựng hình không cần chạy lại bộ giải.

Mỗi hình được lưu dưới dạng PDF và PNG trong [figures/](figures/).

| Hình | Tên tệp |
| --- | --- |
| Hình minh họa hai phép gán nhãn trên đồ thị lưới | `abp_grid_labelings` |
| Thời gian chạy, trạng thái dừng và độ chênh so với cận trên của năm phương pháp SAT | `sat_runtime`, `sat_best_k` |
| Kích thước công thức và phân bổ thời gian của năm phương pháp SAT | `encoding_size`, `encoding_time_share` |
| Trạng thái dừng, đồ thị cactus và bộ nhớ đỉnh của năm phương pháp | `optimal_timeout_memorylimit_comparison`, `cactus_runtime_comparison`, `memory_comparison` |
| Hồ sơ tỷ lệ RSS đỉnh của năm phương pháp | `memory_performance_profile` |
| Biểu đồ chỉ hiển thị hai trạng thái Optimal và Timeout | `optimal_timeout_comparison` |
| Số nghiệm đã chứng minh tối ưu và đồ thị cactus của cả bảy phương pháp | `optimal_count_all_methods`, `cactus_runtime_all_methods` |

Đồ thị cactus chỉ dùng các lượt đã chứng minh tối ưu. Biểu đồ bộ nhớ dùng RSS đỉnh quan sát được lúc chạy, tính bằng MiB. Hồ sơ tỷ lệ lấy RSS của mỗi phương pháp chia cho RSS thấp nhất ghi nhận trên cùng đồ thị. Khi cập nhật báo cáo, dùng các PDF tương ứng trong `figures/`.

## Hai bản SAT mới

Sau khi ghép [10 đợt Order và SCL tham chiếu](../benchmark/kaggle/README.md#order-và-scl-tham-chiếu),
chạy cell cuối. Cell đọc `results/kaggle/sat_variants_1800s_24g/results.csv`
trong `experiments/` và xuất hình `termination` và `instance_comparison`
vào `figures/sat_variants/`.
