# BTL CO5115 – Informed & batch sampling-based planning

Nhóm: Nguyễn Duy (2670274) · Nguyễn Lê Thành Đạt (2670267) · Nguyễn Trường Sơn (2670360) · Nguyễn Hoàng Ân (2670247)

Tự cài **RRT\*** và **Informed RRT\*** (Python), so với **RRT-Connect, Informed RRT\*, BIT\*** của OMPL trên 3 lớp bài toán trong R²–R⁴, đủ metric và quy chuẩn thống kê của đề.

## 1. Cài đặt (một lần)

Yêu cầu: Python 3.10–3.13 (khuyến nghị 3.12), Linux hoặc macOS 15+. Windows: dùng WSL2 (OMPL không có wheel Windows).

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,ompl]"
make test            # 25 test phải qua (~2-3 phút)
```

## 2. Chạy lại toàn bộ kết quả

| Lệnh | Việc | Thời gian ước tính (8 lõi) |
| --- | --- | --- |
| `make smoke JOBS=4` | Chạy thử toàn pipeline, 3 lần/planner | 1 phút |
| `make tune` | Chỉnh tham số trên seed 0–9 (tách khỏi tập báo cáo) | 10 phút |
| `make main JOBS=8` | Thực nghiệm chính: 9 bài toán × 5 planner × 50 lần | ~30 phút |
| `make ablation JOBS=8` | Ablation lấy mẫu, tỉa cây, bán kính γ | ~30 phút |
| `make extension JOBS=8` | Mở rộng A-lite (BIT*, SORRT*, RRT* của OMPL) | ~15 phút |
| `make scaling` | Log–log kd-tree/brute force + profiling | ~10 phút |
| `make phs` | Kiểm chứng công thức informed sampling | 1 phút |
| `make figures` | Bảng + đồ thị cho báo cáo (`figures/…`) | 1 phút |
| `make anim` | Animation MP4 cho video (cần ffmpeg) | 2 phút |

`make all` chạy tất cả theo thứ tự. Kết quả thô nằm trong `results/<tên>/` (`runs.parquet`, `events.parquet`, `meta.json` ghi cấu hình máy và phiên bản thư viện).

## 3. Cấu trúc và gói việc

Mỗi người tự nhận một gói A–D (xem tài liệu kế hoạch, mục 7); ghi tên người nhận vào phụ lục A của báo cáo.


| Đường dẫn | Nội dung | Gói |
| --- | --- | --- |
| `src/ipp/geometry/world.py` | Hộp vật cản trong R^d, kiểm tra trạng thái/cạnh chính xác (slab test), bộ đếm | A |
| `src/ipp/problems/` | P1 clutter, P2 tường có khe + bẫy chữ U, P3 một hộp trong R^d | A |
| `src/ipp/planners/base.py`, `ompl_bridge.py` | Giao diện chung, bọc OMPL dùng chung collision checker | A |
| `src/ipp/bench/run.py`, `configs/`, `Makefile`, CI | Chạy benchmark song song, ghi metadata | A |
| `src/ipp/spatial/` | Kd-tree tăng dần (bucket), brute force | B |
| `src/ipp/planners/rrt_star.py` | RRT* + kiểm tra bất biến I1–I4 | B |
| `src/ipp/analysis/scaling.py` | Log–log, profiling | B |
| `src/ipp/sampling/informed.py` | Lấy mẫu trực tiếp/loại bỏ trong PHS | C |
| `src/ipp/planners/informed_rrt_star.py` | Informed RRT* + tỉa cây | C |
| `src/ipp/analysis/phs_check.py`, `src/ipp/viz/animate.py`, `configs/ablation.yaml` | Kiểm chứng lý thuyết, animation, ablation | C |
| `src/ipp/reference/visibility.py` | c* chính xác bằng visibility graph + Dijkstra | D |
| `src/ipp/analysis/stats.py`, `make_figures.py`, `configs/extension.yaml` | Thống kê, kiểm định, đồ thị, mở rộng | D |
| `tests/` | Mỗi file test ghi người phụ trách ở dòng đầu | theo module |
| `report/` | Khung LaTeX báo cáo, mỗi chương ghi người viết | cả nhóm |

## 4. Quy ước làm việc với Git

1. Người nhận gói A tạo repo GitHub, push khung chung (`pyproject.toml`, `Makefile`, `configs/`, `src/ipp/geometry`, `problems`, `planners/base.py`, `bench`, README).
2. Mỗi người tạo branch riêng (`goi-b`, `goi-c`, `goi-d`), commit các file mình phụ trách **bằng tài khoản của mình**, mở pull request; review chéo gói B ↔ C, A ↔ D.
3. Mọi PR phải qua `make test`. Lịch sử commit được dùng để đối chiếu bảng đóng góp.

## 5. Quy ước kỹ thuật (nêu trong báo cáo)

- Vật cản là phần trong **mở** của hộp; kiểm tra cạnh chính xác nên không có tham số độ phân giải và không "cắt góc". OMPL dùng chung hàm này qua `StateValidityChecker` và `MotionValidator`.
- Goal là một điểm; planner tự cài đưa goal vào cây qua goal bias 5% (chỉ trước khi có lời giải).
- Bán kính RRT*: `r_n = min(γ (log n / n)^(1/d), η)`, `γ = 1.1 γ*`, `η = 0.2 ×` đường chéo miền (giống OMPL).
- Thời gian chạy phụ thuộc máy; luôn báo cáo kèm số collision check (đại lượng độc lập ngôn ngữ).
- OMPL chỉ cho đặt seed một lần mỗi tiến trình, nên kết quả OMPL tái lập theo tiến trình, không theo từng lần chạy.
- AIT\*/EIT\* chưa có trong Python bindings bản pip (ompl 2.0.3); AORRTC bị treo khi dùng MotionValidator Python. Phần mở rộng dùng BIT\*, SORRT\*, RRT\* của OMPL.

## 6. Khai báo sử dụng AI (bắt buộc theo mục 5.4 của đề)

Bộ mã khởi đầu được soạn với sự hỗ trợ của Claude (Anthropic). Mỗi thành viên phải đọc, chạy test, chỉnh sửa và giải thích được phần mình phụ trách; ghi rõ phạm vi sử dụng AI trong phụ lục B của báo cáo.
