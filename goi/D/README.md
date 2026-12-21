# Gói D · Thực nghiệm, thống kê, mở rộng – <người nhận>

| Phần | Việc | Câu hỏi trả lời |
|---|---|---|
| `src/ipp/reference/visibility.py` | c\* chính xác bằng visibility graph (2D) và công thức (P3) | Planner còn cách tối ưu bao xa (optimality gap)? |
| `src/ipp/analysis/stats.py` | Median + CI, Mann–Whitney, Holm, A12 | Kết luận "A tốt hơn B" có ý nghĩa thống kê không? |
| `src/ipp/analysis/make_figures.py` | Mọi bảng và đồ thị cho chương 5 | – |
| `configs/extension.yaml` | Mở rộng: BIT\*, SORRT\*, RRT\* của OMPL | Planner batch/informed khác so với bản tự cài thế nào? |

Việc trên đường găng: **D4** bảng, đồ thị, kiểm định từ `results/main` (trưa ngày 4). D3 (mở rộng) bỏ được nếu trễ.

## Tóm tắt kết quả

> Số chạy thử (`make smoke`). Thay bằng số từ `results/main`.

- Smoke P3 d = 4, gap median sau 1 s: Informed RRT\* (OMPL) 3,5%, Informed RRT\* tự cài 3,9%, RRT\* 8,8%, BIT\* (OMPL) 10,5%, RRT-Connect 54,5% (không tối ưu).
- Kiểm định trên `results/main`: <số cặp có ý nghĩa sau Holm>, <A12 tiêu biểu>.
- Mở rộng: <BIT\*, SORRT\* so với Informed RRT\* tự cài>.

## Quyết định đã chốt

| Chủ đề | Quyết định | Lý do |
|---|---|---|
| c\* cho P1, P2 | Visibility graph + Dijkstra trên góc hộp | Đường ngắn nhất giữa đa giác chỉ rẽ tại đỉnh vật cản (Lozano-Pérez & Wesley 1979) |
| c\* cho P3 | Công thức giải tích, kiểm lại bằng visibility graph ở d = 2 | Đường tối ưu chỉ lệch theo một tọa độ |
| Thống kê tóm tắt | Median + CI 95% của median theo thống kê thứ tự | Xử lý được lần chạy chưa giải (chi phí = ∞) |
| Kiểm định | Mann–Whitney U hai phía, hiệu chỉnh Holm theo từng bài toán, effect size A12 | Phân phối lệch, có ∞; đề yêu cầu kiểm định phi tham số |
| Lần chạy chưa giải | Xếp tệ nhất khi kiểm định | Không loại bỏ, tránh thiên lệch |
| Chỉ số theo d | Thời gian để chi phí ≤ 1,05·c\* | Thể hiện lợi ích của informed sampling khi d tăng |

## Các file

| File | Dùng để |
|---|---|
| `src/ipp/reference/visibility.py` | `c_star_2d`, `single_box_c_star`, `visibility_graph_2d`, `dijkstra` |
| `src/ipp/analysis/stats.py` | `median_ci`, `curve_summary`, `summary_table`, `pairwise_tests`, `time_to_within` |
| `src/ipp/analysis/make_figures.py` | Sinh `summary.tex`, `tests_*.csv`, `cost_time_*.pdf`, `success_vs_w.pdf`, `within5_vs_d.pdf`, `problems.pdf` |
| `configs/extension.yaml` | Thí nghiệm mở rộng |
| `tests/goi_d/` | c\* đúng trên các trường hợp biết trước, `summary.tex` chèn được vào báo cáo |
| `report/chapters/05_experiments.tex`, `06_extensions.tex`, `07_conclusion.tex` | Phần viết của gói D |
| `VIDEO.md` | Kịch bản video của gói |

## Chạy

```bash
make test GOI=d
python -m ipp.analysis.make_figures results/smoke        # làm quen với đầu ra (ngày 1)
make extension JOBS=4 && python -m ipp.analysis.make_figures results/extension   # D3, tối đa 3 giờ
make check-results DIRS=results/main                      # D4: phải đạt (đúng bản gói A đã chốt)
python -m ipp.analysis.make_figures results/main          # D4, sáng ngày 4
```

## Tiến độ

| Việc | Trạng thái |
|---|---|
| c\*, thống kê, sinh đồ thị | Có mã; c\* có test, `stats.py` chưa có test riêng |
| D4. Bảng, đồ thị, kiểm định từ `results/main` | Chờ A3 |
| D3. Thí nghiệm mở rộng | Chưa chạy |
