# Trực quan hóa kết quả ABP

Mở [abp_visualization.ipynb](abp_visualization.ipynb) từ bản checkout của dự án và chạy **Run All**.
```bash
python -m pip install notebook cnsplots==0.8.0 python-sat==1.9.dev15
python -m jupyter notebook experiments/visualize/abp_visualization.ipynb
```

Notebook đọc [results.csv](../results/kaggle/abp_kaggle_1800s_24g_all/results.csv) của 168 lượt chạy với giới hạn 1.800 giây và 24 GiB. Hình phân bổ thời gian đọc thêm [sat-diagnostics.csv](../results/kaggle/abp_kaggle_1800s_24g_all/sat-diagnostics.csv). [hb_bounds.csv](hb_bounds.csv) cung cấp kích thước đồ thị và các cận công bố. [encoding_size.csv](encoding_size.csv) lưu số biến, số mệnh đề và ngưỡng tham chiếu được tính lại từ các bộ mã hóa. Dựng hình từ dữ liệu đã lưu không cần chạy lại bộ giải.

Mỗi hình được lưu dưới dạng PDF và PNG trong [figures/](figures/).

| Hình | Tên tệp |
| --- | --- |
| Hình minh họa hai phép gán nhãn trên đồ thị lưới | `abp_grid_labelings` |
| Thời gian chạy và độ chênh so với cận trên của ba mã hóa SAT | `sat_runtime`, `sat_best_k` |
| Kích thước công thức và phân bổ thời gian SAT | `encoding_size`, `encoding_time_share` |
| Trạng thái dừng, đồ thị cactus và bộ nhớ đỉnh của năm phương pháp | `optimal_timeout_memorylimit_comparison`, `cactus_runtime_comparison`, `memory_comparison` |
| Hồ sơ tỷ lệ RSS đỉnh của năm phương pháp | `memory_performance_profile` |
| Biểu đồ chỉ hiển thị hai trạng thái Optimal và Timeout | `optimal_timeout_comparison` |
| Số nghiệm đã chứng minh tối ưu và đồ thị cactus của cả bảy phương pháp | `optimal_count_all_methods`, `cactus_runtime_all_methods` |

Đồ thị cactus chỉ dùng các lượt đã chứng minh tối ưu. Biểu đồ bộ nhớ dùng RSS đỉnh quan sát được lúc chạy, tính bằng MiB. Hồ sơ tỷ lệ lấy RSS của mỗi phương pháp chia cho RSS thấp nhất ghi nhận trên cùng đồ thị. Khi cập nhật báo cáo, dùng các PDF tương ứng trong `figures/`.
