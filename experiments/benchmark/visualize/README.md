# Trực quan hóa kết quả

`thu.ipynb` là notebook làm việc cục bộ và được Git bỏ qua. CSV được chọn cho báo cáo nằm ở `experiments/results/kaggle/report_scl_nsc/results.csv`. Các hình được tạo bởi notebook nằm trong `figures/`; kiểm tra nội dung notebook và các hình trước khi đưa vào báo cáo.

Yêu cầu bài tập sử dụng `cnsplots`. Cài thư viện vào Python kernel của notebook theo [hướng dẫn cài đặt](https://cnsplots.farid.one/latest/installation.html). Đối với báo cáo LaTeX, có thể xuất PDF vector; PNG phù hợp để xem nhanh.

Khi phân tích, phân biệt `Optimal` với `Timeout`: `best_k` trên lượt Timeout là nghiệm tốt nhất được ghi nhận, chưa chứng minh tối ưu. CSV hiện tại không có số biến hay số mệnh đề, nên cần thu thập thêm nếu vẽ so sánh các chỉ số đó.

`plot_sat_comparison.py` tạo bảng và hai hình cho mục 4.2 của báo cáo từ CSV tổng hợp. Với `cnsplots` 0.8.0 đã cài trong môi trường Python, chạy từ thư mục gốc:

```powershell
python experiments/benchmark/visualize/plot_sat_comparison.py
```

Script ghi PDF và PNG vào `report/figures/`, đồng thời tạo các hàng LaTeX tại `report/sections/sat_results_table.tex`. Chỉ sửa dữ liệu đầu vào hoặc script nếu muốn tái sinh bảng; không chỉnh trực tiếp file hàng bảng đã sinh.

`plot_abp_comparison.py` tạo ba hình cho mục 4.3 từ cùng CSV: số lượt tối ưu/timeout, cactus plot và bộ nhớ RSS trung bình. Chạy `python experiments/benchmark/visualize/plot_abp_comparison.py` để tái tạo các hình trong `report/figures/`.

`plot_encoding_size.py` tạo bảng và hai hình cho mục 4.3 (kích thước công thức và phân chia thời gian encode/giải của ba mã hóa SAT). Thời gian lấy từ `sat-diagnostics.csv` của thí nghiệm v3 (Pairwise, Order) và log trong checkpoint `report_scl_nsc` (SCAMO); số biến/mệnh đề được đếm cục bộ, không gọi SAT solver, tại ngưỡng `k_ref` là `best_k` lớn nhất trong bảy phương pháp. Script tự kiểm tra công thức đếm với encoder trên đồ thị nhỏ và đối chiếu `best_k`, số biến với log. Chạy `python experiments/benchmark/visualize/plot_encoding_size.py`; script ghi `report/figures/encoding_size.*`, `report/figures/encoding_time_share.*`, `report/sections/encoding_size_table.tex` và `experiments/benchmark/visualize/encoding_size.csv`.

`ub_gap_tables.py` tạo bảng mô tả tập dữ liệu (`report/sections/dataset_table.tex`) và bảng tóm tắt $\mathrm{Gap}_{UB}=(UB-k)/UB$ của bảy phương pháp (`report/sections/ub_gap_table.tex`). LB/UB nằm trong `hb_bounds.csv`, chép từ Table 2 của Truong et al. (ICAART 2025), các cận này do Fazekas et al. (2020) công bố. Script kiểm tra số đỉnh/cạnh của từng file với bảng đó, kiểm tra không có giá trị nào vượt UB và mọi nghiệm tối ưu nằm trong [LB, UB]. `plot_sat_comparison.py` dùng cùng file cận để tô màu Hình `sat_best_k` theo $\mathrm{Gap}_{UB}$.
