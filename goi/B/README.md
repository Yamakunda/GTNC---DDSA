# Gói B · RRT\* và kd-tree – Nguyễn Hoàng Ân (2670247)

| Phần | Việc | Câu hỏi trả lời |
|---|---|---|
| `src/ipp/spatial/kdtree.py` | Kd-tree tăng dần có bucket ở lá | Tìm láng giềng nhanh hơn brute force từ bao nhiêu điểm? |
| `src/ipp/planners/rrt_star.py` | RRT\* tự cài, kiểm tra bất biến I1–I4 | RRT\* hội tụ về c\* nhanh tới đâu? |
| `src/ipp/analysis/rrt_variants.py` | Tắt ChooseParent, Rewire hoặc cả hai | Mỗi bước của RRT\* giúp bao nhiêu? |
| `src/ipp/analysis/scaling.py` | Log–log và profiling | Độ phức tạp đo được có khớp O(n log n)? Thời gian đi đâu? |

Việc trên đường găng: **B1** kd-tree (tối ngày 1), **B2** RRT\* (trưa ngày 2; gói C kế thừa lớp này).

## Tóm tắt kết quả

Chạy ngày 23/12/2026 bằng mã nhánh `hoangan`, máy Ryzen 5 5600H, Windows 11. Số đầy đủ ở mục 5.7 của báo cáo.

- **Độ phức tạp:** độ dốc log–log của tổng thời gian với kd-tree là 1,02 (d = 2) và 1,09 (d = 4), khớp O(N log N). Brute force là 1,75 và 2,31.
- **Kd-tree so với brute force:** nhanh hơn từ khoảng 2.400 vòng (d = 2) và 5.100 vòng (d = 4); ở 64.000 vòng nhanh hơn 4,9 và 5,5 lần.
- **Profiling RRT\*:** P1 tốn nhất ở va chạm (38%), P3 d = 4 tốn nhất ở láng giềng (44%).
- **Tắt từng bước** (gap median sau 8.000 vòng, 30 seed):

| | P1 | P3, d = 2 | P3, d = 4 |
|---|---|---|---|
| RRT\* | 1,92% | 0,84% | 11,92% |
| Tắt ChooseParent | 9,67% | 4,37% | 32,64% |
| Tắt Rewire | 31,47% | 22,85% | 60,17% |
| Tắt cả hai (RRT) | 53,46% | 39,25% | 81,10% |

## Quyết định đã chốt

| Chủ đề | Quyết định | Lý do |
|---|---|---|
| Lá kd-tree | 64 điểm, tách tại trung vị theo chiều trải rộng nhất | Thời gian láng giềng giảm 19–32% so với lá 16, cây RRT\* không đổi |
| Ngưỡng chia khi trung vị trùng giá trị nhỏ nhất | Giá trị lớn hơn kế tiếp | Dùng trung điểm có thể làm `rebuild()` đệ quy vô hạn do làm tròn |
| Truy vấn bán kính | Gom chỉ số các lá giao hình cầu, tính khoảng cách một lần | Tính riêng từng lá chậm hơn 1,6–2,1 lần |
| Bán kính | r_n = min(γ(log n / n)^(1/d), η), γ = 1,1 γ\* (Karaman & Frazzoli) | Trên ngưỡng AO; biến thể số mũ 1/(d+1) theo Solovey et al. có trong ablation |
| Bước steer η | 0,2 × đường chéo miền | Giống mặc định của OMPL, so sánh công bằng |
| Goal bias | 5%, chỉ trước khi có lời giải | Sau khi goal đã vào cây, lấy mẫu goal là lãng phí |
| ChooseParent | Sắp ứng viên theo chi phí, dừng ở cạnh hợp lệ đầu tiên | Mỗi cạnh được kiểm tra tối đa một lần mỗi vòng (mục 4.4) |

## Các file

| File | Dùng để |
|---|---|
| `src/ipp/spatial/kdtree.py`, `bruteforce.py` | `KDTree`, `BruteForceNN` cùng giao diện `add/nearest/radius/knn/rebuild` |
| `src/ipp/planners/rrt_star.py` | `RRTStar.solve`, `check_invariants` |
| `src/ipp/analysis/scaling.py` | `nn_query`, `rrt_total`, `neighbours`, `leaf_study`, `brute_alloc`, `profile_breakdown`, `cprofile_top` |
| `src/ipp/analysis/rrt_variants.py` | Tắt từng bước của RRT\*; `make scaling` gọi luôn file này |
| `tests/goi_b/` | So kd-tree với brute force (hypothesis), điểm trùng, độ sâu cây; bất biến I1–I4, công thức r_n và tái lập theo seed của RRT\* |
| `report/chapters/03_algorithms.tex` (3.1, 3.2, 3.5), `04_analysis.tex` (4.1, 4.4), `05_experiments.tex` (5.7) | Phần viết của gói B |
| `VIDEO.md` | Kịch bản video của gói |

## Chạy

```bash
make test GOI=b
make scaling                                   # results/scaling/*.pdf, *.csv, cprofile_top.txt
python -m ipp.analysis.rrt_variants --jobs 4   # chỉ phần tắt từng bước
python -m ipp.viz.animate --planner rrt --problem clutter --out video/rrt_clutter.mp4
```

## Tiến độ

| Việc | Trạng thái |
|---|---|
| B1. Kd-tree | Xong |
| B2. RRT\* | Xong |
| Rà mã RRT\* và kd-tree | Xong ngày 23/12. Gói A chạy bản chốt sau khi gộp nhánh này |
| Chạy `make scaling` đầy đủ | Xong ngày 23/12 |
| Viết báo cáo: 3.1, 3.2, 3.5, 4.1, 4.4, 5.7 | Đã viết, chờ gói C rà |
