# Gói B · RRT\* và kd-tree – Nguyễn Hoàng Ân (2670247)

| Phần | Việc | Câu hỏi trả lời |
|---|---|---|
| `src/ipp/spatial/kdtree.py` | Kd-tree tăng dần có bucket ở lá | Tìm láng giềng nhanh hơn brute force từ bao nhiêu điểm? |
| `src/ipp/planners/rrt_star.py` | RRT\* tự cài, kiểm tra bất biến I1–I4 | RRT\* hội tụ về c\* nhanh tới đâu? |
| `src/ipp/analysis/scaling.py` | Log–log và profiling | Độ phức tạp đo được có khớp O(n log n)? Thời gian đi đâu? |

Việc trên đường găng: **B1** kd-tree (tối ngày 1), **B2** RRT\* (trưa ngày 2; gói C kế thừa lớp này).

## Tóm tắt kết quả

> Số chạy thử (`scaling --quick`, máy 2 lõi). Thay bằng số từ `make scaling`.

- Kd-tree nhanh hơn brute force từ khoảng 2.000 điểm ở 2D (nearest 9 µs so với 39 µs ở n = 8.000); ở 4D gần hòa tại 8.000 điểm.
- Profiling RRT\* trên P1: nearest-neighbour ~30%, collision checking ~29%, sampling ~10%, phần còn lại ~31%.
- Smoke P3 d = 4: gap median RRT\* 8,8% sau 1 s.
- Độ dốc log–log: <kd-tree>, <brute force> (lý thuyết ~1 và ~2 cho tổng thời gian N vòng).

## Quyết định đã chốt

| Chủ đề | Quyết định | Lý do |
|---|---|---|
| Lá kd-tree | 16 điểm, tách tại trung vị theo chiều trải rộng nhất | Khoảng cách trong lá tính một lần bằng NumPy; hằng số Python nhỏ |
| Truy vấn bán kính | Gom chỉ số các lá giao hình cầu, tính khoảng cách một lần | Nhanh gần gấp đôi số vòng/giây của RRT\* so với tính từng lá |
| Bán kính | r_n = min(γ(log n / n)^(1/d), η), γ = 1,1 γ\* (Karaman & Frazzoli) | Trên ngưỡng AO; biến thể số mũ 1/(d+1) theo Solovey et al. có trong ablation |
| Bước steer η | 0,2 × đường chéo miền | Giống mặc định của OMPL, so sánh công bằng |
| Goal bias | 5%, chỉ trước khi có lời giải | Sau khi goal đã vào cây, lấy mẫu goal là lãng phí |
| ChooseParent | Sắp ứng viên theo chi phí, dừng ở cạnh hợp lệ đầu tiên | Ít lần kiểm tra va chạm nhất |

## Các file

| File | Dùng để |
|---|---|
| `src/ipp/spatial/kdtree.py`, `bruteforce.py` | `KDTree`, `BruteForceNN` cùng giao diện `add/nearest/radius/knn/rebuild` |
| `src/ipp/planners/rrt_star.py` | `RRTStar.solve`, `check_invariants` |
| `src/ipp/analysis/scaling.py` | `nn_query`, `rrt_total`, `profile_breakdown`, `cprofile_top` |
| `tests/goi_b/` | So kd-tree với brute force (hypothesis), độ sâu cây; bất biến I1–I4 và tái lập theo seed của RRT\* |
| `report/chapters/03_algorithms.tex` (3.1, 3.2, 3.5), `04_analysis.tex` (4.1, 4.4), `05_experiments.tex` (5.7) | Phần viết của gói B |
| `VIDEO.md` | Kịch bản video của gói |

## Chạy

```bash
make test GOI=b
make scaling                                   # results/scaling/*.pdf, cprofile_top.txt
python -m ipp.viz.animate --planner rrt --problem clutter --out video/rrt_clutter.mp4
```

## Tiến độ

| Việc | Trạng thái |
|---|---|
| B1. Kd-tree | Có mã và test |
| B2. RRT\* | Có mã và test |
| Rà mã RRT\* và kd-tree | Xong trong 23/12, trước khi gói A chạy bản chốt |
| Chạy `make scaling` đầy đủ | Chưa chạy |
| Viết báo cáo: 3.1, 3.2, 3.5, 4.1, 4.4, 5.7 | 3.x và 4.x có bản nháp, cần đọc và kiểm chứng; 5.7 chờ `make scaling` |
