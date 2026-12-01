# Chạy thí nghiệm 1800 giây trên Kaggle

Chạy cả 7 phương pháp (Pairwise, Order, SCAMO, CPLEX CP, CPLEX MIP, Gurobi,
CP-SAT) trên 24 đồ thị Harwell–Boeing, mỗi lượt tối đa 1800 giây và 24 GiB,
một worker.

Tổng cộng có 24 × 7 = 168 lượt. Phần lớn lượt chạy hết 1800 giây, nên chạy
tuần tự sẽ mất hơn 50 giờ, trong khi một phiên Kaggle chỉ được tối đa 12 giờ.
Vì vậy thí nghiệm được chia thành 8 đợt, mỗi đợt 3 đồ thị và chạy trong một
version riêng để các đợt chạy song song. Mỗi phiên chỉ chạy một lượt tại một
thời điểm: giới hạn 24 GiB không cho chạy hai tiến trình cùng lúc, và chạy
song song trong một phiên cũng làm sai lệch thời gian đo.

**Trạng thái:** đã chạy xong ngày 30/11/2026. Huy chạy các đợt 0–4, Kiên
chạy các đợt 5–7; cả 8 đợt dùng cùng một dataset nguồn và cùng cấu hình.
Kết quả ghép nằm ở `experiments/results/kaggle/abp_kaggle_1800s_24g_all/`
(168/168 lượt, không có lượt `Error`). Các bước dưới đây giữ lại để chạy lại
hoặc bổ sung một đợt.

| Đợt | Đồ thị | Lượt không tối ưu | Tổng thời gian chạy |
|---|---|---|---|
| 0 | 494_bus, 662_bus, 685_bus | 18 | 9,0 giờ |
| 1 | ash85, bcspwr01, bcspwr02 | 11 | 5,5 giờ |
| 2 | bcspwr03, bcsstk01, bcsstk06 | 12 | 6,1 giờ |
| 3 | bcsstk07, can__445, can__715 | 21 | 9,9 giờ |
| 4 | curtis54, dwt__234, dwt__503 | 15 | 7,7 giờ |
| 5 | dwt__592, ibm32, impcol_b | 8 | 5,0 giờ |
| 6 | impcol_d, nos4, nos6 | 21 | 10,2 giờ |
| 7 | pores_1, sherman4, will57 | 10 | 5,7 giờ |

Lượt không tối ưu gồm cả `Timeout` và `MemoryLimit`. Tổng thời gian là tổng
`time_s` của 21 lượt trong đợt, chưa tính khoảng 15 phút cài đặt. Đợt dài
nhất vẫn dưới 12 giờ; một đợt tối đa có thể mất 21 × 1800 s = 10,5 giờ.

## Bước 1. Lấy mã nguồn mới nhất

```powershell
git pull
python experiments/benchmark/kaggle/test_kaggle.py -q
python experiments/benchmark/kaggle/sync_notebook.py --check
```

Hai lệnh kiểm tra phải báo `OK`. Dataset mã nguồn trên Kaggle là gói
`experiments/benchmark/kaggle/abp_kaggle_source.zip`; notebook nhận gói này
theo SHA-256 của `scamo_encoding.py`.

## Bước 2. Đưa notebook lên Kaggle

1. Mở hoặc tạo notebook trên Kaggle và bấm **Edit**.
2. Thay toàn bộ cell bằng bản trong repo. Có hai cách:
   - **File → Import Notebook**, chọn `experiments/benchmark/kaggle/abp_kaggle.ipynb`;
   - hoặc chạy `python experiments/benchmark/kaggle/sync_notebook.py --export`
     rồi dán từng cell từ `cells_to_copy.txt` (file này không được commit).
3. Kiểm tra cột bên phải của notebook:
   - **Input** có dataset mã nguồn ABP và bộ cài CPLEX `*CPLEX*LIN.bin`;
   - **Add-ons → Secrets** đã gắn ba secret `WLSACCESSID`, `WLSSECRET`,
     `LICENSEID` cho notebook này;
   - **Settings**: Accelerator = None, Internet = On.
4. Kiểm tra cell 1:

   ```python
   EXPERIMENT = "abp_kaggle_1800s_24g_all"
   TIME_LIMIT = 1800
   MEMORY_LIMIT_MB = 24576
   BATCH_SIZE = 3
   RESTORE_FROM = None
   ```

   Đổi giới hạn hoặc phương pháp thì đặt `EXPERIMENT` mới; không khôi phục
   checkpoint của một cấu hình khác vì `experiment.json` sẽ không khớp.

## Bước 3. Kiểm tra giới hạn trước khi chạy hàng loạt

- **Số phiên đồng thời trên Kaggle.** Kaggle giới hạn số phiên CPU chạy cùng
  lúc trên mỗi tài khoản và sẽ báo khi vượt giới hạn. Nếu không chạy được đủ
  8 phiên, chia cho hai tài khoản (lần chạy 30/11 chia đợt 0–4 và 5–7). Tài
  khoản thứ hai cũng cần dataset mã nguồn, bộ cài CPLEX và secret Gurobi như
  ở bước 2, và phải dùng cùng phiên bản Python của Kaggle: kiểm tra bằng
  `!python --version` ở cả hai tài khoản trước khi chạy, vì script ghép từ
  chối các checkpoint có `experiment.json` khác nhau.
- **Gurobi WLS.** Xem giới hạn số phiên đồng thời của license trên Gurobi
  portal. Nếu nhiều version khởi động Gurobi cùng lúc vượt giới hạn, các lượt
  Gurobi sẽ bị ghi `Error` (xem cách xử lý ở bước 7).

## Bước 4. Khởi chạy 8 version

Lần lượt với `BATCH_INDEX` = **6, 3, 0, 4, 2, 7, 1, 5** (các đợt dài chạy trước):

1. Sửa `BATCH_INDEX = <số>` trong cell 1.
2. Bấm **Save Version**, chọn **Save & Run All (Commit)**, đặt tên version
   (ví dụ `batch-0`), rồi bấm **Save**.
3. Không cần đợi version chạy xong. Sửa sang số tiếp theo và lặp lại.

Mỗi version chạy trên bản notebook được chụp lại lúc commit, nên sửa
`BATCH_INDEX` sau đó không ảnh hưởng tới các version đang chạy. Chế độ commit
chạy nền tối đa 12 giờ, không cần mở trình duyệt. Notebook sẽ báo lỗi ngay từ
đầu nếu một đợt có thể vượt 11,5 giờ.

## Bước 5. Theo dõi

Khoảng 30 phút sau khi bắt đầu, mở log của từng version. Version ổn khi log
đã in:

- `pairwise: OK` … `cp_sat: OK` (phần 6, preflight trên chu trình 5 đỉnh);
- dòng `[1/21] ... | pairwise | run 1` (phần 7 đã bắt đầu).

Nếu version dừng ở bước cài CPLEX, license Gurobi hoặc khi tìm nguồn theo
SHA-256, sửa lỗi rồi Save Version lại với đúng `BATCH_INDEX` đó. Thời gian
mỗi đợt xem ở bảng trên: từ khoảng 5 giờ (đợt 5) đến khoảng 10 giờ (đợt 3, 6).

## Bước 6. Tải kết quả

1. Với mỗi version, mở tab **Output** và tải
   `checkpoint-abp_kaggle_1800s_24g_all.zip`.
2. Tám file trùng tên, nên đổi tên ngay khi tải: `checkpoint-batch0.zip` …
   `checkpoint-batch7.zip`.
3. Đặt cả 8 file vào một thư mục tạm ngoài repo, ví dụ `abp1800/`.

## Bước 7. Ghép kết quả

```powershell
python experiments/benchmark/kaggle/merge_checkpoints.py abp1800/checkpoint-batch0.zip abp1800/checkpoint-batch1.zip abp1800/checkpoint-batch2.zip abp1800/checkpoint-batch3.zip abp1800/checkpoint-batch4.zip abp1800/checkpoint-batch5.zip abp1800/checkpoint-batch6.zip abp1800/checkpoint-batch7.zip --output experiments/results/kaggle/abp_kaggle_1800s_24g_all
```

Ghép đúng thì script in `Đã ghép 168/168 lượt` cùng số lượt theo từng trạng
thái. Script dừng và báo lỗi khi:

- thiếu lượt nào trong 24 × 7 (dùng `--allow-incomplete` nếu vẫn muốn ghi);
- một lượt có mặt trong hai checkpoint;
- `experiment.json` của các checkpoint khác nhau (giới hạn, mã nguồn hoặc
  phiên bản thư viện);
- file ZIP chứa đường dẫn không hợp lệ.

Thư mục kết quả gồm `results.csv`, `experiment.json`, `logs/results/`, các
file `environment-*.json`, `sat-diagnostics.csv` và `merge-sources.json` (tên,
SHA-256 và số dòng lấy từ mỗi checkpoint). Trước khi commit, thêm
`.gitattributes` với nội dung `* -text whitespace=cr-at-eol` để Git giữ
nguyên byte, và tạo `SHA256SUMS.txt`:

```bash
cd experiments/results/kaggle/abp_kaggle_1800s_24g_all
find . -type f ! -name SHA256SUMS.txt ! -name .gitattributes | sed 's|^\./||' | LC_ALL=C sort | xargs -d '\n' sha256sum | sed 's/ \*/  /' > SHA256SUMS.txt
sha256sum -c --quiet SHA256SUMS.txt
```

**Nếu có lượt `Error`** (thường do license Gurobi):

1. Tạo một version mới với `EXPERIMENT = "abp_kaggle_1800s_24g_rerun"`,
   `METHODS = ["gurobi"]` và `BATCH_INDEX` của đợt bị lỗi.
2. Tải checkpoint của version đó về.
3. Chạy lại lệnh ghép vào một thư mục `--output` mới, thêm checkpoint vừa tải
   vào cuối danh sách và thêm cờ `--replace-errors`. Lượt không lỗi sẽ thay
   cho lượt `Error`.

## Bước 8. Cập nhật báo cáo

1. Xem log của các lượt `MemoryLimit` (Pairwise 5, Order 1, SCAMO 1).
2. Trỏ các script trong `experiments/benchmark/visualize/` sang
   `experiments/results/kaggle/abp_kaggle_1800s_24g_all/results.csv`, rồi vẽ
   lại hình và bảng.
3. Cập nhật giới hạn thời gian và các con số trong Abstract, mục 4 và Kết
   luận của báo cáo.

Một lượt `Timeout` có `best_k` là cận dưới khả thi, không phải tối ưu đã
chứng minh. Mỗi cặp chỉ chạy một lần nên không đánh giá được độ dao động.
