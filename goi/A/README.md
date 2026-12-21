# Gói A · Nền tảng, tích hợp, tái lập – <người nhận>

| Phần | Việc | Câu hỏi trả lời |
|---|---|---|
| `src/ipp/geometry/world.py` | Không gian cấu hình hộp trong R^d, kiểm tra va chạm chính xác | Một trạng thái / một cạnh có va chạm không? Tốn bao nhiêu lần kiểm tra? |
| `src/ipp/problems/` | 3 lớp bài toán P1–P3 có seed | Planner được thử trên những tình huống nào, c* là bao nhiêu? |
| `src/ipp/planners/ompl_bridge.py` | Chạy planner OMPL trên cùng bài toán, cùng collision checker | So với baseline RRT-Connect và bản C++ của OMPL thế nào? |
| `src/ipp/bench/run.py`, `configs/` | Chạy song song N lần, ghi kết quả và cấu hình máy | Kết quả có tái lập được không? |

Việc trên đường găng: **A1** (tối ngày 1), **A2** (tối ngày 2), **A3** chạy `make main` (trưa ngày 3), **A5** tái lập + nộp (ngày 5).

## Tóm tắt kết quả

> Số dưới đây là **lần chạy thử** (`make smoke`: 3 lần/planner, 1 s, máy 2 lõi). Thay bằng số từ `results/main` sau A3.

- `make smoke`: 60 job (4 bài toán × 5 planner × 3 lần) xong trong 25 s, mọi đường đi trả về đều hợp lệ khi kiểm tra lại.
- c*: P1 (seed 100) 1,3098; P2 (w = 0,02) 1,4482; bẫy chữ U 0,9384; P3 (mọi d) 0,9602.
- `results/main`: <số dòng runs.parquet> dòng, chạy trong <thời gian> trên <CPU, số lõi>.

## Quyết định đã chốt

| Chủ đề | Quyết định | Lý do |
|---|---|---|
| Vật cản | Phần trong **mở** của hộp; điểm trên mặt hộp là tự do | Đường tối ưu đi sát cạnh hộp; nếu coi biên là vật cản thì c* không đạt được |
| Kiểm tra cạnh | Slab test chính xác, không rời rạc hóa | Không có tham số độ phân giải, không "cắt góc", nên gap luôn ≥ 0 |
| Hộp chạm biên miền | Kéo dài ra ngoài miền 0,1 | Nếu không, planner lách được dọc biên miền |
| Goal | Một điểm, không phải vùng | c* nhất quán giữa planner tự cài và OMPL |
| OMPL | Dùng chung checker qua `StateValidityChecker` + lớp con `MotionValidator`; gọi `solve()` theo bước 0,005 s tới lời giải đầu rồi 0,05 s | So sánh công bằng; vẫn lấy được đường cost–time |
| Chia sẻ kết quả | Gói A chạy `make main` một lần, ghi `scripts/results.manifest`; các gói khác phân tích đúng bản đó | Kết quả phụ thuộc thời gian, chạy lại không ra cùng byte |
| Seed | Tập báo cáo seed = 100 + lần chạy; tập chỉnh seed 0–9 | Quy chuẩn 3.3 của đề |
| Ngân sách | 5 s (R²), 15 s (R³, R⁴); 50 lần/planner | Chạy xong `make main` trong ngày 3 |
| Planner OMPL bị loại | AORRTC (treo khi dùng MotionValidator Python); AIT\*/EIT\* chưa có trong bản pip | Đã thử với ompl 2.0.3 |
| Tái lập OMPL | Seed chỉ đặt được một lần mỗi tiến trình | Giới hạn của OMPL; ghi rõ trong báo cáo |

## Các file

| File | Dùng để |
|---|---|
| `src/ipp/geometry/world.py` | `BoxWorld`: `is_valid`, `segment_valid`, `segments_valid` (theo lô), bộ đếm `state_checks`, `edge_checks`, `cc_time` |
| `src/ipp/problems/generators.py` | `clutter_2d`, `wall_gap_2d`, `bugtrap_2d`, `single_box_nd`, `make_problem` |
| `src/ipp/planners/base.py` | `Event`, `PlanResult`, `Planner`, `steer` |
| `src/ipp/planners/ompl_bridge.py` | `OMPLPlanner` |
| `src/ipp/bench/run.py` | Runner song song, ghi `runs.parquet`, `events.parquet`, `problems.json`, `meta.json` |
| `configs/smoke.yaml`, `tune.yaml`, `main.yaml` | Chạy thử, chỉnh tham số, thực nghiệm chính |
| `src/ipp/bench/check.py` | `make check-results`, `make manifest`: kiểm tra và chốt bản kết quả |
| `tests/goi_a/` | Test collision checker và OMPL bridge |
| `report/chapters/01_introduction.tex`, `02_problem.tex` | Chương 1–2 |
| `VIDEO.md` | Kịch bản video của gói |

## Chạy

```bash
make test GOI=a
make smoke JOBS=4                          # G2: chạy trọn luồng
make tune JOBS=4                           # chọn eta_frac, goal_bias trên seed 0-9
git tag g3-config && git push --tags       # đóng băng config trước A3
caffeinate -i make main JOBS=7             # A3 (macOS; Linux bỏ caffeinate -i)
make check-results DIRS=results/main       # phải đạt trước khi chia sẻ
make manifest && git add scripts/results.manifest   # chốt bản kết quả cho cả nhóm
```

## Còn thiếu so với đề

Mục 3.3 của đề yêu cầu ghi **bộ nhớ đỉnh**, nhưng `bench/run.py` chưa đo. Cần bổ sung trước khi gắn tag `g3-config`, nếu không phải chạy lại `make main`.

## Tiến độ

| Việc | Trạng thái |
|---|---|
| A1. Khung chung, bài toán, kiểm tra va chạm | Có mã và test |
| A2. Runner và cầu nối OMPL | Có mã và test |
| A3. Chạy `make main`, chốt manifest | Chưa chạy |
| A5. Tái lập trên máy sạch, nộp bài | Chưa làm |
