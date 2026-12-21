# Kịch bản video (20–25 phút)

Thứ tự: gói A (5 phút) → B (5–6) → C (5–6) → D (5–6). Mỗi đoạn có tên người trình bày ở góc màn hình suốt đoạn. Số liệu nói trong video lấy từ `goi/<X>/README.md` (mục "Tóm tắt kết quả"), không lấy từ trí nhớ.

## Trước khi quay

```bash
make figures            # đủ hình trong figures/main, figures/ablation
make anim               # video/rrt_clutter.mp4, video/irrt_clutter.mp4, video/irrt_wall.mp4
```

Mở sẵn: slide khung (gói A làm), các hình PDF, terminal ở gốc repo đã activate `.venv`.

## Gói A · Bài toán và nền tảng (~5 phút)

| Bước | Hiện gì | Nói gì |
|---|---|---|
| 1 | Slide tiêu đề, tên nhóm | Chủ đề 1: informed & batch sampling-based planning |
| 2 | Ảnh tay máy / UAV | Ý nghĩa thực tế: robot cần đường đi ngắn, tìm nhanh; MoveIt dùng OMPL làm planner mặc định |
| 3 | Định nghĩa hình thức | Input, output, hàm mục tiêu; PSPACE-hard, 3D NP-hard, 2D đa thức bằng visibility graph |
| 4 | `figures/main/problems.pdf` | 3 lớp bài toán, c\* của từng bài |
| 5 | Sơ đồ kiến trúc | Mọi planner dùng chung một collision checker có bộ đếm, nên so sánh công bằng giữa Python và C++ |
| 6 | Terminal: `make smoke` | Một lệnh chạy lại toàn bộ; kết quả ghi kèm cấu hình máy |

## Gói B · RRT\* và kd-tree (~5–6 phút)

| Bước | Hiện gì | Nói gì |
|---|---|---|
| 1 | `video/rrt_clutter.mp4` | Cây RRT\* lớn dần, rewiring làm đường đi ngắn lại |
| 2 | Mã giả RRT\* | ChooseParent, Rewire, bán kính r_n và điều kiện γ > γ\* |
| 3 | Bất biến I1–I4 | Vì sao rewire không tạo chu trình |
| 4 | `loglog_nn_query.pdf`, `loglog_rrt_total.pdf` | Độ dốc đo được so với lý thuyết; điểm giao kd-tree – brute force |
| 5 | `profile_breakdown.pdf` | Thời gian chia cho nearest-neighbour, collision checking, sampling |

## Gói C · Informed RRT\* (~5–6 phút)

| Bước | Hiện gì | Nói gì |
|---|---|---|
| 1 | `video/irrt_clutter.mp4` | Ellipsoid co lại mỗi khi c_best giảm |
| 2 | Bổ đề tập informed | Bất đẳng thức tam giác: điểm ngoài PHS không cải thiện được lời giải |
| 3 | Công thức lấy mẫu trực tiếp | C từ SVD, L theo c_best, c_min |
| 4 | `phs_probability.pdf` | ζ_d/2^d giảm rất nhanh theo d: vì sao cần lấy mẫu trực tiếp |
| 5 | Hình ablation | direct vs rejection vs uniform theo d; ảnh hưởng của γ và tỉa cây |

## Gói D · Kết quả (~5–6 phút)

| Bước | Hiện gì | Nói gì |
|---|---|---|
| 1 | Thiết lập | 9 bài toán × 5 planner × 50 lần, ngân sách 5 s / 15 s, seed tách chỉnh / báo cáo |
| 2 | `cost_time_*.pdf` | Median + CI 95%, success rate theo thời gian |
| 3 | `summary.tex`, `tests_cost.csv` | Chỉ nói "A tốt hơn B" khi có ý nghĩa sau Holm, kèm A12 |
| 4 | `within5_vs_d.pdf` | Lợi ích của informed sampling tăng theo d |
| 5 | Mở rộng | BIT\*, SORRT\* của OMPL so với bản tự cài |
| 6 | Kết luận | 3 kết luận có số; hạn chế (Python, robot điểm, chi phí là độ dài) |

## Nếu bị hỏi

- **RRT vì sao không tối ưu tiệm cận?** Không bao giờ sửa cạnh đã thêm, nên hội tụ về lời giải không tối ưu.
- **So Python với OMPL C++ có công bằng không?** Dùng chung collision checker Python và luôn báo cáo kèm số lần kiểm tra va chạm.
- **Vì sao gap ở d = 4 lớn hơn d = 2?** Thể tích cần phủ tăng theo hàm mũ của d; tỉ lệ mẫu có ích giảm theo ζ_d/2^d.
- **Vì sao kd-tree thua brute force khi n nhỏ?** Vòng lặp Python mỗi nút so với một phép NumPy vector hóa.
