# Gói C · Informed RRT\* và lý thuyết – Nguyễn Lê Thành Đạt (2670267)

| Phần | Việc | Câu hỏi trả lời |
|---|---|---|
| `src/ipp/sampling/informed.py` | Lấy mẫu trực tiếp trong prolate hyperspheroid (PHS) | Lấy mẫu đều trong tập informed thế nào, tốn bao nhiêu? |
| `src/ipp/planners/informed_rrt_star.py` | Informed RRT\* + tỉa cây | Informed sampling giúp hội tụ nhanh hơn RRT\* bao nhiêu, theo số chiều d? |
| `src/ipp/analysis/phs_check.py`, `configs/ablation.yaml` | Kiểm chứng công thức, ablation | Lý thuyết có khớp đo đạc? Thành phần nào tạo ra lợi ích? |

Việc trên đường găng: **C1** sampler PHS (tối ngày 1), **C2** Informed RRT\* (tối ngày 2, cần B2).

## Tóm tắt kết quả

> Số từ `make phs` (chạy 22/12/2026 trên i7-10875H, Windows 11) và từ `results/ablation`, `results/ablation_iters` của bản chốt (24/12/2026, Apple M5, cắm sạc, commit `7b535ce` với kd-tree lá 64, cùng máy với `make main`). Gap là median của 30 lần chạy, seed 100–129. Chi tiết và kiểm định: mục 5.8 của báo cáo. `ablation_iters` chạy trên cả hai máy cho gap trùng nhau ở cả 35 ô.

- Tỉ lệ chấp nhận khi lấy mẫu loại bỏ trong hộp bao PHS = ζ_d/2^d: 0,785 (d = 2), 0,308 (d = 4), 0,0159 (d = 8); Monte Carlo 200.000 mẫu lệch nhiều nhất 0,0014 với d từ 2 đến 10.
- Với c_best = 1,05 c_min trong [0,1]^d, xác suất mẫu đều rơi vào PHS: 0,169 (d = 2), 0,0044 (d = 4).
- Lấy mẫu trực tiếp tốn 25–30 µs mỗi mẫu ở mọi d từ 2 đến 10. Lấy mẫu loại bỏ tốn 96 µs (PHS song song trục) tới 263 µs (PHS chéo) ở d = 4.
- Informed RRT\* so với RRT\*, cùng thời gian, P3 d = 2 / 3 / 4: gap 0,17 / 0,80 / 2,22% so với 0,46 / 3,17 / 8,87% (p < 0,001). Cùng 3.000 vòng: 0,49 / 2,27 / 4,11% so với 1,31 / 6,77 / 13,97%.
- Lợi ích đến từ lấy mẫu informed: thay bằng lấy mẫu đều (vẫn tỉa cây) làm gap tăng 2,2–3,1 lần (cùng thời gian). Trực tiếp và loại bỏ không khác có ý nghĩa.
- Tắt tỉa cây, hoặc tỉa theo chi phí hiện tại: chi phí cuối không khác có ý nghĩa theo kiểm định chính. Khi ghép cặp theo seed, tắt tỉa cây kém hơn ở P3 d = 4 với cùng số vòng (4,43% so với 4,11%, p = 0,006) và ở P1 với cùng thời gian (0,28% so với 0,23%, p = 0,022).
- Bán kính theo tập informed: kém hơn 1,7–3,2 lần ở P3 và 1,5 lần ở P1 (p < 0,001), cùng thời gian.
- Kiểm định ghép cặp (Wilcoxon) và kiểm định chính (Mann–Whitney) cùng kết luận ở 71/74 phép so.
- γ = 0,5·γ\*: gap lớn hơn 7–13 lần. γ = 2·γ\*: gap của RRT\* giảm 1,7–2,5 lần ở cả bốn bài toán.

## Quyết định đã chốt

| Chủ đề | Quyết định | Lý do |
|---|---|---|
| Cách lấy mẫu | Trực tiếp: x = C·L·x_ball + tâm, C từ SVD của a1·e1ᵀ | O(d²) mỗi mẫu, không phụ thuộc tỉ lệ chấp nhận ζ_d/2^d |
| PHS lớn hơn miền | Lấy mẫu đều trong miền rồi loại điểm ngoài PHS | Alg. 1 trong Gammell et al. T-RO 2018 |
| Mẫu ra ngoài miền | Lấy lại | Giữ phân phối đều trên PHS ∩ miền |
| Tỉa cây | Khi c_best giảm ≥ 1%: bỏ đỉnh v nếu ‖v − start‖ + ‖goal − v‖ > c_best **và** mọi con cháu của v cũng vậy (`prune_rule="admissible"`) | Alg. 7 trong T-RO 2018. Vế trái là cận dưới của mọi đường qua v, nên không bỏ nhầm đỉnh có ích |
| Tiêu chuẩn tỉa cũ, cost(v) + ‖goal − v‖ > c_best | Không dùng, giữ làm biến thể `prune_rule="cost"` | cost(v) còn giảm được nhờ rewire nên có thể bỏ nhầm đỉnh (T-RO 2018, mục V-B). Trên seed 0–9, hai tiêu chuẩn không khác nhau có ý nghĩa ở cả 5 bài toán (p sau Holm nhỏ nhất 0,13) |
| Bán kính láng giềng | Giữ như RRT\*, tính theo λ(X_free) (`rewire="free"`) | Bán kính theo tập informed (công thức 22, T-RO 2018) kém hơn có ý nghĩa ở 4/5 bài toán trên seed 0–9 |
| Lấy mẫu loại bỏ khi PHS dẹt, nằm chéo | Sau 1.000 lần trượt liên tiếp thì lấy mẫu trực tiếp | Tỉ lệ chấp nhận → 0 khi c_best → c_min; trước đây vòng lặp không dừng, bỏ qua cả ngân sách thời gian |
| start trùng goal | C = I, planner trả về ngay đường có chi phí 0 | c_min = 0 nên không có hướng để xoay |
| Ablation | Mỗi biến thể khác bản mặc định đúng một thành phần, so với một mốc định trước. Hai ngân sách: cùng thời gian và cùng 3.000 vòng lặp | Đề yêu cầu ít nhất một ablation và độ nhạy tham số. So 66 cặp làm hiệu chỉnh Holm quá chặt |

## Các file

| File | Dùng để |
|---|---|
| `src/ipp/sampling/informed.py` | `PHSSampler`, `InformedSampler`, `phs_volume`, `unit_ball_volume` |
| `src/ipp/planners/informed_rrt_star.py` | `InformedRRTStar` (kế thừa `RRTStar`): tùy chọn `sampler`, `prune`, `prune_rule`, `rewire` |
| `src/ipp/analysis/phs_check.py` | Bảng và hình xác suất theo d, thời gian mỗi mẫu |
| `src/ipp/analysis/ablation.py` | Bảng, kiểm định và hình cho mục 5.8 |
| `src/ipp/viz/animate.py` | Animation cây + ellipsoid co lại |
| `configs/ablation.yaml` | Cùng thời gian: 12 biến thể × 4 bài toán × 30 lần |
| `configs/ablation_iters.yaml` | Cùng 3.000 vòng lặp: 7 biến thể × 5 bài toán × 30 lần; kết quả không phụ thuộc tốc độ máy |
| `configs/tune_informed.yaml` | Chọn tiêu chuẩn tỉa và bán kính trên seed 0–9, quy tắc chọn ghi ở đầu file |
| `tests/goi_c/` | Sampler, bất biến, tỉa cây, trường hợp biên, cấu hình ablation, phân tích ablation |
| `report/chapters/03_algorithms.tex` (3.3, 3.4), `04_analysis.tex` (4.2, 4.3), `05_experiments.tex` (5.8) | Phần viết của gói C |
| `VIDEO.md` | Kịch bản video của gói |

## Chạy

```bash
make test GOI=c
make phs
make ablation JOBS=4                                                # ~50 phút với 4 tiến trình
python -m ipp.bench.run configs/ablation_iters.yaml --jobs 4        # ~15 phút
make check-results DIRS="results/ablation results/ablation_iters"
python -m ipp.analysis.ablation results/ablation results/ablation_iters   # bảng, kiểm định, hình mục 5.8
python -m ipp.viz.animate --planner informed --problem clutter --out video/irrt_clutter.mp4
```

## Tiến độ

| Việc | Trạng thái |
|---|---|
| C1. Lấy mẫu PHS | Xong, 46 test |
| C2. Informed RRT\* | Xong, 25 test |
| `make phs` | Đã chạy ngày 22/12/2026, thêm PHS chéo và thời gian mỗi mẫu |
| Rà mã Informed RRT\* | Xong ngày 22/12. Tiêu chuẩn tỉa mặc định đã đổi, nên gói A chạy bản chốt **sau** khi gộp nhánh này |
| Ablation | Chạy lần đầu 22/12 (i7, Windows); bản chốt chạy lại 23/12 cùng máy với `make main`: 1.440 lần cùng thời gian, 1.050 lần cùng số vòng, đều có lời giải hợp lệ |
| Viết báo cáo: 3.3, 3.4, 4.2, 4.3, 5.8 | Đã viết, chờ gói B rà |
