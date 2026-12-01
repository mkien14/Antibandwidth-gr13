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

