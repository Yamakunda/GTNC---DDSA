# Kịch bản video gói A · Bài toán và nền tảng (~5 phút)

Thứ tự chung và quy định quay ở [goi/VIDEO.md](../VIDEO.md). Số liệu lấy từ mục "Tóm tắt kết quả" của [README.md](README.md).

## Trước khi quay

```bash
make smoke JOBS=4       # chạy trước một lần để terminal không chờ lâu khi quay
make figures            # cần figures/main/problems.pdf
```

## Các bước

| Bước | Hiện gì | Nói gì |
|---|---|---|
| 1 | Slide tiêu đề, tên nhóm | Chủ đề 1: informed & batch sampling-based planning |
| 2 | Ảnh tay máy / UAV | Ý nghĩa thực tế: robot cần đường đi ngắn, tìm nhanh; MoveIt dùng OMPL làm planner mặc định |
| 3 | Định nghĩa hình thức | Input, output, hàm mục tiêu; PSPACE-hard, 3D NP-hard, 2D đa thức bằng visibility graph |
| 4 | `figures/main/problems.pdf` | 3 lớp bài toán, c\* của từng bài |
| 5 | Sơ đồ kiến trúc | Mọi planner dùng chung một collision checker có bộ đếm, nên so sánh công bằng giữa Python và C++ |
| 6 | Terminal: `make smoke` | Một lệnh chạy lại toàn bộ; kết quả ghi kèm cấu hình máy |

## Nếu bị hỏi

- **So Python với OMPL viết bằng C++ có công bằng không?** Thời gian tuyệt đối thì không. Vì vậy hai bên dùng chung bộ kiểm tra va chạm và luôn báo cáo kèm số lần kiểm tra.
- **Vì sao vật cản là phần trong mở?** Đường tối ưu đi sát cạnh hộp. Nếu coi biên là vật cản thì không có đường nào đạt đúng c\*.
- **Đo bộ nhớ đỉnh thế nào?** Mỗi lần chạy một tiến trình mới, lấy đỉnh RAM do hệ điều hành ghi, trừ đỉnh ngay trước khi planner chạy.
- **Chạy lại có ra đúng số trong báo cáo không?** Lệch nhẹ, vì ngân sách tính bằng giây. Bản dùng trong báo cáo được chốt bằng SHA-256.

## Nếu có sự cố

| Triệu chứng | Xử lý |
|---|---|
| `make smoke` chạy chậm khi đang quay | Dừng, chiếu lại `figures/smoke/` của lần chạy trước |
