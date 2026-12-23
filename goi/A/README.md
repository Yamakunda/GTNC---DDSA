# Gói A · Nền tảng, tích hợp, tái lập, mở rộng – Nguyễn Trường Sơn (2670360)

| Phần | Việc | Câu hỏi trả lời |
|---|---|---|
| `src/ipp/geometry/world.py` | Không gian cấu hình hộp trong R^d, kiểm tra va chạm chính xác | Một trạng thái / một cạnh có va chạm không? Tốn bao nhiêu lần kiểm tra? |
| `src/ipp/problems/` | 3 lớp bài toán P1–P3 có seed | Planner được thử trên những tình huống nào, c* là bao nhiêu? |
| `src/ipp/planners/ompl_bridge.py` | Chạy planner OMPL trên cùng bài toán, cùng collision checker | So với baseline RRT-Connect và bản C++ của OMPL thế nào? |
| `src/ipp/bench/run.py`, `configs/` | Chạy song song N lần, ghi kết quả và cấu hình máy | Kết quả có tái lập được không? |
| `configs/extension.yaml` | Mở rộng: BIT\*, SORRT\*, RRT\* của OMPL | Planner batch/informed khác so với bản tự cài thế nào? |

Việc trên đường găng: **A1** (tối ngày 1), **A2** (tối ngày 2), **A3** chạy `make main` (trưa ngày 3), **A5** tái lập + nộp (ngày 5). **A4** (mở rộng) bỏ được nếu trễ.

## Tóm tắt kết quả

> Số của `results/main` là **bản tạm** ngày 21/12/2026: 20 lần/planner, chạy bằng pin và bật Low Power Mode. Dùng để dựng bảng, hình và viết trước. **Không dùng để kết luận.** Thay bằng bản chốt 50 lần sau A3.

- `make tune`: 250 lần chạy, không giá trị `eta_frac` hay `goal_bias` nào tốt hơn mặc định có ý nghĩa thống kê (p sau Holm nhỏ nhất của chi phí cuối là 0,12).
- c*: P1 (seed 100) 1,3098; P2 (w = 0,02) 1,4482; bẫy chữ U 0,9384; P3 (mọi d) 0,9602.
- `results/main` (bản tạm): 900 lần chạy trong 24 phút với 4 tiến trình trên Apple M5 (4 lõi nhanh + 6 lõi tiết kiệm điện), RAM 24 GB. Tất cả đều tìm được đường, 100% đường đi hợp lệ, không có chi phí nào nhỏ hơn c\*.
- Số của Informed RRT\* tự cài trong bản tạm chạy với cách tỉa cây cũ (theo chi phí hiện tại). Gói C đã đổi mặc định sang Alg. 7 của T-RO 2018, nên các số này không còn ứng với mã hiện tại; bản chốt sẽ chạy bằng mã mới. Tập chỉnh `tune` chỉ gồm RRT\* nên không bị ảnh hưởng.
- Gap median ở P3, d = 4 sau 15 s (bản tạm): Informed RRT\* tự cài 1,95%, Informed RRT\* (OMPL) 2,18%, BIT\* (OMPL) 8,13%, RRT\* 8,54%.
- Bộ nhớ tăng thêm khi giải P3, d = 4 (median, bản tạm): RRT\* 31,8 MB, Informed RRT\* 11,8 MB, RRT-Connect (OMPL) 0,75 MB. Số bộ nhớ của P1 trong bản tạm bị thấp hơn thật, vì tiến trình con còn tính lại c\*; mã đã sửa, bản chốt sẽ đúng.
- Mở rộng: <BIT\*, SORRT\* so với Informed RRT\* tự cài>.

## Quyết định đã chốt

| Chủ đề | Quyết định | Lý do |
|---|---|---|
| Vật cản | Phần trong **mở** của hộp; điểm trên mặt hộp là tự do | Đường tối ưu đi sát cạnh hộp; nếu coi biên là vật cản thì c* không đạt được |
| Kiểm tra cạnh | Slab test chính xác, không rời rạc hóa | Không có tham số độ phân giải, không "cắt góc", nên gap luôn ≥ 0 |
| Hộp chạm biên miền | Kéo dài ra ngoài miền 0,1 | Nếu không, planner lách được dọc biên miền |
| Goal | Một điểm, không phải vùng | c* nhất quán giữa planner tự cài và OMPL |
| OMPL | Dùng chung checker qua `StateValidityChecker` + lớp con `MotionValidator`; gọi `solve()` theo bước 0,005 s tới lời giải đầu rồi 0,05 s | So sánh công bằng; vẫn lấy được đường cost–time |
| Chia sẻ kết quả | Gói A chạy `make main` một lần, ghi `scripts/results.manifest`; các gói khác phân tích đúng bản đó | Kết quả phụ thuộc thời gian, chạy lại không ra cùng byte |
| Bộ nhớ đỉnh | Đỉnh RAM do hệ điều hành ghi; mỗi lần chạy một tiến trình mới. So planner bằng `mem_solve_mb` (phần tăng khi chạy) | Tính được cả phần C++ của OMPL; `tracemalloc` chỉ thấy Python và làm chậm |
| `eta_frac`, `goal_bias` | Giữ mặc định 0,2 và 5% | Quy tắc định trước: chỉ đổi khi tốt hơn có ý nghĩa sau Holm ở ít nhất một bài toán và không kém hơn ở bài toán nào |
| Số tiến trình song song | 4, bằng số lõi nhanh | Chạy 9 tiến trình làm RRT\* mất 35–40% số vòng lặp |
| Thứ tự chạy | Xáo trộn, seed cố định | Máy nóng lên hoặc bận giữa chừng không dồn vào một planner |
| Seed | Tập báo cáo seed = 100 + lần chạy; tập chỉnh seed 0–9 | Quy chuẩn 3.3 của đề |
| Ngân sách | 5 s (R²), 15 s (R³, R⁴); 50 lần/planner | Chạy xong `make main` trong ngày 3 |
| Planner OMPL bị loại | AORRTC (treo khi dùng MotionValidator Python); AIT\*/EIT\* chưa có trong bản pip | Đã thử với ompl 2.0.3 |
| Tái lập OMPL | Mỗi lần chạy một tiến trình nên có seed riêng | OMPL chỉ cho đặt seed một lần mỗi tiến trình. RRT-Connect ra đúng cùng chi phí; planner tối ưu vẫn lệch vì dừng theo giây |

## Các file

| File | Dùng để |
|---|---|
| `src/ipp/geometry/world.py` | `BoxWorld`: `is_valid`, `segment_valid`, `segments_valid` (theo lô), bộ đếm `state_checks`, `edge_checks`, `cc_time` |
| `src/ipp/problems/generators.py` | `clutter_2d`, `wall_gap_2d`, `bugtrap_2d`, `single_box_nd`, `make_problem` |
| `src/ipp/planners/base.py` | `Event`, `PlanResult`, `Planner`, `steer` |
| `src/ipp/planners/ompl_bridge.py` | `OMPLPlanner` |
| `src/ipp/bench/run.py` | Runner song song, ghi `runs.parquet`, `events.parquet`, `problems.json`, `meta.json`; đo bộ nhớ đỉnh |
| `configs/smoke.yaml`, `tune.yaml`, `main.yaml` | Chạy thử, chỉnh tham số, thực nghiệm chính |
| `configs/extension.yaml` | Thí nghiệm mở rộng |
| `src/ipp/bench/check.py` | `make check-results`, `make manifest`: kiểm tra và chốt bản kết quả |
| `tests/goi_a/` | Test collision checker, OMPL bridge, runner, bộ nhớ đỉnh và kiểm tra kết quả |
| `report/chapters/01_introduction.tex`, `02_problem.tex`, `05_experiments.tex` (5.1–5.3), `06_extensions.tex` | Phần viết của gói A |
| `VIDEO.md` | Kịch bản video của gói |

## Chạy

```bash
make test GOI=a
make smoke JOBS=4                          # G2: chạy trọn luồng
make tune JOBS=4                           # chọn eta_frac, goal_bias trên seed 0-9
git tag g3-config && git push --tags       # đóng băng config trước A3
caffeinate -i make main JOBS=4             # A3, ~70 phút; cắm sạc, tắt Low Power Mode (Linux bỏ caffeinate -i)
make check-results DIRS=results/main       # phải đạt trước khi chia sẻ
make extension JOBS=4 && python -m ipp.analysis.make_figures results/extension   # A4, ~15 phút, sau make main
make manifest && git add scripts/results.manifest   # chốt bản kết quả cho cả nhóm
```

## Trước khi chạy bản chốt

1. Gói B và C rà xong mã thuật toán. Sửa mã sau `make main` thì phải chạy lại.
2. Mọi thay đổi đã nằm trên `main`; gắn tag `g3-config`.
3. Cắm sạc, tắt Low Power Mode, đóng ứng dụng nặng, không gập máy.
4. Chạy đủ 50 lần, rồi `make check-results` và `make manifest`.

## Tiến độ

| Việc | Trạng thái |
|---|---|
| A1. Khung chung, bài toán, kiểm tra va chạm | Có mã và test |
| A2. Runner, bộ nhớ đỉnh và cầu nối OMPL | Có mã và test |
| Chỉnh tham số (`make tune`) | Xong, giữ mặc định |
| A3. Chạy `make main`, chốt manifest | Có bản tạm 20 lần; bản chốt 50 lần chờ B, C rà mã |
| A4. Thí nghiệm mở rộng (nhận từ gói D) | Chưa chạy |
| Viết báo cáo: Chương 1–2, mục 5.1–5.3, Chương 6 | Chương 1–2 và 5.1–5.3 có bản nháp; Chương 6 chờ A4 |
| A5. Tái lập trên máy sạch, nộp bài | Chưa làm |
