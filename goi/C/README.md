# Gói C · Informed RRT\* và lý thuyết – <người nhận>

| Phần | Việc | Câu hỏi trả lời |
|---|---|---|
| `src/ipp/sampling/informed.py` | Lấy mẫu trực tiếp trong prolate hyperspheroid (PHS) | Lấy mẫu đều trong tập informed thế nào, tốn bao nhiêu? |
| `src/ipp/planners/informed_rrt_star.py` | Informed RRT\* + tỉa cây | Informed sampling giúp hội tụ nhanh hơn RRT\* bao nhiêu, theo số chiều d? |
| `src/ipp/analysis/phs_check.py`, `configs/ablation.yaml` | Kiểm chứng công thức, ablation | Lý thuyết có khớp đo đạc? Thành phần nào tạo ra lợi ích? |

Việc trên đường găng: **C1** sampler PHS (tối ngày 1), **C2** Informed RRT\* (tối ngày 2, cần B2).

## Tóm tắt kết quả

> Hai dòng đầu là số thật từ `make phs` (21/12/2026). Hai dòng sau là số chạy thử hoặc còn thiếu, thay bằng số từ `make main` và `make ablation`.

- Tỉ lệ chấp nhận khi lấy mẫu loại bỏ trong hộp bao PHS = ζ_d/2^d: 0,785 (d = 2), 0,308 (d = 4), 0,0159 (d = 8); Monte Carlo 200.000 mẫu lệch nhiều nhất 0,0014 với d từ 2 đến 10.
- Với c_best = 1,05 c_min trong [0,1]^d, xác suất mẫu đều rơi vào PHS: 0,169 (d = 2), 0,0044 (d = 4).
- Smoke P3 d = 4 sau 1 s: gap median Informed RRT\* 3,9% so với RRT\* 8,8%.
- Ablation: <direct / rejection / uniform theo d>, <ảnh hưởng của γ>, <tỉa cây bật / tắt>.

## Quyết định đã chốt

| Chủ đề | Quyết định | Lý do |
|---|---|---|
| Cách lấy mẫu | Trực tiếp: x = C·L·x_ball + tâm, C từ SVD của a1·e1ᵀ | O(d²) mỗi mẫu, không phụ thuộc tỉ lệ chấp nhận ζ_d/2^d |
| PHS lớn hơn miền | Lấy mẫu đều trong miền rồi loại điểm ngoài PHS | Quy tắc trong Gammell et al. T-RO 2018 |
| Mẫu ra ngoài miền | Lấy lại | Giữ phân phối đều trên PHS ∩ miền |
| Tỉa cây | Bỏ đỉnh có cost + ‖v − goal‖ > c_best, khi c_best giảm ≥ 1% | An toàn (không bỏ đỉnh trên đường tốt nhất), không sinh đỉnh mồ côi |
| Ablation chính | direct, rejection, uniform; bật / tắt tỉa cây; γ ∈ {0,5; 1,1; 2; 4}·γ\*; số mũ 1/d và 1/(d+1) | Đề yêu cầu ít nhất một ablation và độ nhạy tham số |

## Các file

| File | Dùng để |
|---|---|
| `src/ipp/sampling/informed.py` | `PHSSampler`, `InformedSampler`, `phs_volume`, `unit_ball_volume` |
| `src/ipp/planners/informed_rrt_star.py` | `InformedRRTStar` (kế thừa `RRTStar`), `_prune` |
| `src/ipp/analysis/phs_check.py` | Bảng và hình xác suất theo d |
| `src/ipp/viz/animate.py` | Animation cây + ellipsoid co lại |
| `configs/ablation.yaml` | 10 biến thể × 4 bài toán × 30 lần |
| `tests/goi_c/` | Kiểm tra sampler, bất biến của Informed RRT\* |
| `report/chapters/03_algorithms.tex` (3.3, 3.4), `04_analysis.tex` (4.2, 4.3), `05_experiments.tex` (5.8) | Phần viết của gói C |
| `VIDEO.md` | Kịch bản video của gói |

## Chạy

```bash
make test GOI=c
make phs
make ablation JOBS=4 && python -m ipp.analysis.make_figures results/ablation
python -m ipp.viz.animate --planner informed --problem clutter --out video/irrt_clutter.mp4
```

## Tiến độ

| Việc | Trạng thái |
|---|---|
| C1. Lấy mẫu PHS | Có mã và test |
| C2. Informed RRT\* | Có mã và test |
| `make phs` | Đã chạy ngày 21/12/2026 |
| Rà mã Informed RRT\* | Xong trong 23/12, trước khi gói A chạy bản chốt |
| `make ablation` | Chưa chạy |
| Viết báo cáo: 3.3, 3.4, 4.2, 4.3, 5.8 | 3.x và 4.x có bản nháp, cần đọc và kiểm chứng; 5.8 chờ `make ablation` |
