# Dữ liệu thực nghiệm

- `results/kaggle/abp_kaggle_1800s_24g_all/`: thí nghiệm 1800 giây, 24 GiB với cả bảy phương pháp trên 24 đồ thị (168 lượt). Kết quả được ghép từ 8 đợt chạy song song trên Kaggle bằng `benchmark/kaggle/merge_checkpoints.py`; `merge-sources.json` ghi tên, SHA-256 và số dòng của từng checkpoint, `SHA256SUMS.txt` dùng để kiểm tra các file.
- [`benchmark/`](benchmark/README.md): runner, notebook Kaggle và công cụ kiểm tra.
- [`visualize/`](visualize/README.md): notebook đọc kết quả đã hợp nhất và xuất hình PDF, PNG vào `visualize/figures/`.

## Mã nguồn đã chạy

Thí nghiệm chạy ngày 30/11/2026 bằng gói `benchmark/kaggle/abp_kaggle_source.zip`, nên `source_sha256` trong `experiment.json` là `b3b183be…`. Cả 8 đợt đọc cùng một dataset nguồn trên Kaggle, ghi cùng Python 3.13.18 và cùng phiên bản thư viện.

## Tóm tắt

| Phương pháp | Optimal | Timeout | MemoryLimit |
|---|---|---|---|
| Pairwise | 9 | 10 | 5 |
| Order | 11 | 12 | 1 |
| SCAMO | 9 | 14 | 1 |
| CPLEX CP | 9 | 15 | 0 |
| CPLEX MIP | 1 | 23 | 0 |
| Gurobi | 5 | 19 | 0 |
| CP-SAT | 8 | 16 | 0 |

Không có lượt `Error`. `best_k` trong CSV khớp giá trị `ABP SAT k=... valid=True` lớn nhất trong log của cả 168 lượt. `best_k` trên lượt `Timeout` hoặc `MemoryLimit` là cận dưới khả thi, không phải tối ưu đã chứng minh; mỗi cặp chỉ chạy một lần nên không đánh giá được độ dao động.
