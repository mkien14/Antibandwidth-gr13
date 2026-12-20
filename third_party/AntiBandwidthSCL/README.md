# SCL tham chiếu cho bài toán Antibandwidth

Thư mục này chứa các file C++ cần để sinh CNF bằng `LadderEncoder` của nhóm tác giả. Năm cặp file nguồn và header trong `src/` cùng giấy phép `LICENSE`
được lấy nguyên từ [AntiBandwidthSCL, commit `6a4f144`](https://github.com/TruongXuanHieu-H/AntiBandwidthSCL/tree/6a4f144336e89fa28f6dd8863f174fa20fa95eec).
Mã hóa SCL được trình bày trong [bài báo ICAART 2025](https://doi.org/10.5220/0013124600003890).
`glucose_bridge.cpp` xuất các mệnh đề do lớp gốc sinh ra để Python nạp vào PySAT.

## Chạy với Glucose3 qua benchmark

Biên dịch chương trình xuất mệnh đề bằng `g++` trên Windows hoặc Linux.

```bash
python third_party/AntiBandwidthSCL/build_glucose.py
```

Trong runner, chọn `METHODS = ["scamo", "scamo_reference"]` và đặt
`OUTPUT` riêng. `scamo_reference` gọi trực tiếp lớp `LadderEncoder` của
tác giả để sinh CNF, rồi nạp các mệnh đề vào một Glucose3 mới ở mỗi ngưỡng.
Phiên bản upstream này dùng cấu hình Product và bộ đếm tuần tự cho ràng
buộc mỗi nhãn thuộc về đúng một đỉnh. Cầu nối giữ nguyên cấu hình đó.

Bản Glucose3 dùng cận trên theo bậc và quy tắc thử `k* + 1` sau một nghiệm
khả thi, như bản incremental của nhóm. Nghiệm đầu là phép gán nhãn theo thứ
tự đỉnh. Thời gian mã hóa gồm cả việc truyền mệnh đề từ C++ sang PySAT.

Đối chiếu toàn bộ chương trình ABP và cách chọn ngưỡng của tác giả tại
[AntiBandwidthSCL](https://github.com/TruongXuanHieu-H/AntiBandwidthSCL/tree/6a4f144336e89fa28f6dd8863f174fa20fa95eec).
