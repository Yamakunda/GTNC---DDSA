# Gói D · Thực nghiệm, thống kê – Nguyễn Duy (2670274)

| Phần | Việc | Câu hỏi trả lời |
|---|---|---|
| `src/ipp/reference/visibility.py` | c\* chính xác bằng visibility graph (2D) và công thức (P3) | Planner còn cách tối ưu bao xa (optimality gap)? |
| `src/ipp/analysis/stats.py` | Median, IQR, CI, Mann–Whitney, Holm, A12, Wilcoxon ghép cặp | Kết luận "A tốt hơn B" có ý nghĩa thống kê không? |
| `src/ipp/analysis/make_figures.py` | Mọi bảng và đồ thị cho chương 5 | – |

Việc trên đường găng: **D4** bảng, đồ thị, kiểm định từ `results/main` (trưa ngày 4). Trước đó dùng bản tạm trong `04_Ket_qua_chia_se/` để dựng bảng, hình và thử kiểm định. Thí nghiệm mở rộng (D3 cũ) đã chuyển sang gói A.

## Tóm tắt kết quả

Bản chốt `results/main` (2.250 lần chạy, 50 lần mỗi cặp; planner OMPL ở commit `529b22d`, RRT\* và Informed RRT\* chạy lại ở `7b535ce` sau khi đổi kd-tree):

- Mọi đường hợp lệ, không chi phí nào dưới c\*. Chỉ 1 lần chưa giải: Informed RRT\* (OMPL), P2 w = 0,01.
- Gap median P3 d = 4 sau 15 s: Informed RRT\* 1,98%, Informed RRT\* (OMPL) 2,21%, RRT\* 8,14%, BIT\* (OMPL) 8,46%, RRT-Connect 70,3%.
- Kiểm định sau Holm: 79/90 phép so chi phí cuối và 54/81 phép so thời gian tới lời giải đầu có ý nghĩa. Informed RRT\* tốt hơn RRT\* ở 9/9 bài toán (P1, P3: A12 ≤ 0,005; P2 hành lang: A12 0,25–0,28).
- Thời gian tới chi phí ≤ 1,05·c\* ở d = 2 / 3 / 4: Informed RRT\* 0,008 / 0,048 / 0,36 s; RRT\* 0,016 / 0,92 s / chưa đạt trong 15 s.

## Quyết định đã chốt

| Chủ đề | Quyết định | Lý do |
|---|---|---|
| c\* cho P1, P2 | Visibility graph + Dijkstra trên góc hộp | Đường ngắn nhất giữa đa giác chỉ rẽ tại đỉnh vật cản (Lozano-Pérez & Wesley 1979) |
| c\* cho P3 | Công thức giải tích, kiểm lại bằng visibility graph ở d = 2 | Đường tối ưu chỉ lệch theo một tọa độ |
| Thống kê tóm tắt | Median, IQR và CI 95% của median theo thống kê thứ tự | Đề yêu cầu median + IQR; xử lý được lần chạy chưa giải (chi phí = ∞) |
| Kiểm định | Mann–Whitney U hai phía, hiệu chỉnh Holm theo từng bài toán, effect size A12 | Phân phối lệch, có ∞; đề yêu cầu kiểm định phi tham số |
| Lần chạy chưa giải | Tính là ∞ trong mọi bảng (thời gian, chi phí, gap), xếp tệ nhất khi kiểm định | Không loại bỏ, tránh thiên lệch: planner chỉ giải được 10/50 lần không được báo gap của riêng 10 lần đó |
| Cặp có cùng lời giải đầu (RRT\* và Informed RRT\* tự cài) | Không kiểm định thời gian tới lời giải đầu. Với chi phí cuối, thêm Wilcoxon ghép cặp theo seed làm phân tích độ nhạy | Cùng seed thì hai planner chạy giống hệt nhau tới lời giải đầu, nên chênh lệch thời gian chỉ là nhiễu đo và hai mẫu không độc lập. Kết luận chính vẫn theo Mann–Whitney |
| So Python với C++ | Thêm đường chi phí theo số lần kiểm tra cạnh. Đường của mỗi planner dừng ở mốc mà mọi lần chạy của nó đều đạt tới | Mục 5.3 của đề yêu cầu đại lượng không phụ thuộc ngôn ngữ; không vẽ kéo dài quá dữ liệu có thật |
| Chỉ số theo d | Thời gian để chi phí ≤ 1,05·c\* | Thể hiện lợi ích của informed sampling khi d tăng |

## Các file

| File | Dùng để |
|---|---|
| `src/ipp/reference/visibility.py` | `c_star_2d`, `single_box_c_star`, `visibility_graph_2d`, `dijkstra` |
| `src/ipp/analysis/stats.py` | `median_ci`, `quartiles`, `curve_summary`, `summary_table`, `pairwise_tests`, `paired_p`, `time_to_within` |
| `src/ipp/analysis/make_figures.py` | Sinh `summary.tex`, `tests_*.csv`, `cost_time_*.pdf`, `cost_checks_*.pdf`, `time_first_box.pdf`, `success_vs_w.pdf`, `time_first_vs_w.pdf`, `within5_vs_d.pdf`, `problems.pdf` |
| `tests/goi_d/` | 24 test: c\* đúng trên các trường hợp biết trước, thống kê khớp cách tính tay và SciPy (kể cả khi có lần chạy chưa giải), mọi bảng và hình sinh được |
| `report/chapters/05_experiments.tex` (5.4–5.6, 5.9), `07_conclusion.tex` | Phần viết của gói D |
| `VIDEO.md` | Kịch bản video của gói |

## Chạy

```bash
make test GOI=d
python -m ipp.analysis.make_figures results/smoke        # làm quen với đầu ra (ngày 1)
make check-results DIRS=results/main                      # D4: phải đạt (đúng bản gói A đã chốt)
python -m ipp.analysis.make_figures results/main          # D4, sáng ngày 4
```

## Tiến độ

| Việc | Trạng thái |
|---|---|
| c\*, thống kê, sinh đồ thị | Có mã và test |
| D4. Bảng, đồ thị, kiểm định từ `results/main` | Đã có từ bản chốt 24/12, gói A chạy; còn đối chiếu lại số với `results/` |
| Viết báo cáo: 5.4–5.6, 5.9, Chương 7 | Có bản nháp do gói A soạn 24/12, đã chỉnh 5.4, 5.5 và phần Hạn chế |
