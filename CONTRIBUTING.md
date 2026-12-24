# Làm việc chung trên repo

Tài liệu này hướng dẫn cả nhóm: cài đặt lần đầu, làm việc hằng ngày, sửa code ở đâu, và đưa code lên `main`.

## 1. Ai làm ở đâu

Mỗi người tự nhận một gói (ghi tên vào bảng dưới trong buổi khởi động).

| Gói | Người nhận | Thư mục / file của mình | Tài liệu gói |
|---|---|---|---|
| A – Nền tảng, tích hợp, tái lập, mở rộng | Nguyễn Trường Sơn (2670360) | `src/ipp/geometry/` · `src/ipp/problems/` · `src/ipp/planners/base.py` · `src/ipp/planners/ompl_bridge.py` · `src/ipp/bench/` · `configs/main.yaml`, `smoke.yaml`, `tune.yaml`, `extension.yaml` · `tests/goi_a/` | [goi/A](goi/A/README.md) |
| B – RRT\* và kd-tree | Nguyễn Hoàng Ân (2670247) | `src/ipp/spatial/` · `src/ipp/planners/rrt_star.py` · `src/ipp/analysis/scaling.py`, `rrt_variants.py` · `tests/goi_b/` | [goi/B](goi/B/README.md) |
| C – Informed RRT\* và lý thuyết | Nguyễn Lê Thành Đạt (2670267) | `src/ipp/sampling/` · `src/ipp/planners/informed_rrt_star.py` · `src/ipp/analysis/phs_check.py`, `ablation.py` · `src/ipp/viz/` · `configs/ablation.yaml`, `ablation_iters.yaml`, `tune_informed.yaml` · `tests/goi_c/` | [goi/C](goi/C/README.md) |
| D – Thực nghiệm, thống kê | Nguyễn Duy (2670274) | `src/ipp/reference/` · `src/ipp/analysis/stats.py`, `make_figures.py` · `tests/goi_d/` | [goi/D](goi/D/README.md) |

**Phần dùng chung** gồm `pyproject.toml`, `Makefile`, `.github/`, `src/ipp/planners/__init__.py`, `report/main.tex`. Gói A phụ trách phần này. Ai cần sửa thì vẫn được sửa, nhưng mở PR riêng và ghi rõ lý do, vì thay đổi ở đây ảnh hưởng cả nhóm.

Mỗi người viết chương báo cáo của mình trong `report/chapters/` (xem bảng ở `report/README.md`). Chỉ sửa trong file của mình thì gần như không bao giờ bị conflict.

## 2. Cài đặt lần đầu

Cần có: Git, Python 3.10–3.13 (khuyến nghị 3.12), macOS 15+ hoặc Linux (Windows dùng WSL2 vì OMPL không có wheel Windows).

```bash
git clone https://github.com/Yamakunda/GTNC---DDSA.git
cd GTNC---DDSA
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,ompl]"
make test          # phải ra 140 passed
make smoke JOBS=4  # ~1 phút, sinh figures/smoke/*.png
```

Kiểm tra: mở `figures/smoke/cost_time_P3_box_d4.png` thấy 5 đường cost–time là cả pipeline đã thông.

**Gói A (làm một lần):** GitHub → Settings → Branches → thêm rule cho `main`, bật "Require a pull request before merging" và "Require approvals: 1".

## 3. Làm việc hằng ngày

```bash
git switch main && git pull                  # 1. lấy code mới nhất
git switch -c goi-b/kdtree-leaf-size         # 2. tạo nhánh: goi-<x>/<việc-làm>
# ... sửa code, chạy make test ...
git add src/ipp/spatial tests/goi_b
git commit -m "goi-b: chọn leaf_size 16 theo đo log-log"
git push -u origin goi-b/kdtree-leaf-size
# 3. lên GitHub mở Pull Request vào main
```

- **Mỗi nhánh làm một việc nhỏ** (vài giờ đến 1 ngày, vì cả BTL chỉ có 5 ngày).
- **Commit message** bắt đầu bằng tên gói: `goi-a:`, `goi-b:`, `goi-c:`, `goi-d:`. Sửa phần chung thì dùng `chung:`; sửa báo cáo dùng `report:`.
- **Không commit** `results/`, `figures/`, `video/`, `.venv/`. `.gitignore` đã chặn sẵn, nhưng xem lại `git status` trước khi commit.
- **Không push thẳng lên `main`.** Mọi thay đổi đi qua PR.

## 4. Pull Request

1. Mở PR vào `main` và điền theo mẫu (tự hiện khi mở PR).
2. Gán **1 người review**, theo cặp: B ↔ C, A ↔ D. PR sửa phần chung thì gói A review.
3. Review trong vòng **nửa ngày** (lịch chỉ có 5 ngày). Việc trên đường găng (A1, B2, C2, A3, D4) review ngay khi nhận.
4. Bấm **Squash and merge**, xóa nhánh, mọi người `git pull` lại `main`.

Nếu bị conflict: `git switch main && git pull && git switch <nhánh> && git merge main`, sửa conflict, commit rồi push lại.

## 5. Làm một gói từ đầu đến cuối

| Bước | Việc | File | Chạy / kiểm tra |
|---|---|---|---|
| 1. Đọc hiểu | Đọc mã của gói và docstring đầu file | xem cột "Thư mục" ở mục 1 | tự giải thích lại được bằng lời |
| 2. Test | Chạy test của gói, thêm ít nhất 1 test của riêng mình | `tests/goi_<x>/` | `make test GOI=<x>` |
| 3. Chốt quyết định | Ghi tham số, ngưỡng đã chọn và lý do | `goi/<X>/README.md`, mục "Quyết định đã chốt" | – |
| 4. Chạy thí nghiệm của gói | Theo bảng lệnh trong README gốc | `configs/*.yaml` | `make <lệnh>` |
| 5. Ghi kết quả | Điền số liệu thật vào "Tóm tắt kết quả" | `goi/<X>/README.md` | số khớp với `results/` |
| 6. Viết báo cáo | Chương của gói | `report/chapters/*.tex` | `make report` |
| 7. Video | Theo kịch bản | `goi/<X>/VIDEO.md` | 5–6 phút, có tên người trình bày |

## 6. Quy ước đặt tên

| Thứ | Quy ước | Ví dụ |
|---|---|---|
| Nhánh git | `goi-<x>/<việc-làm>` | `goi-c/prune-threshold` |
| Commit | `goi-<x>: <làm gì>` | `goi-d: thêm hiệu chỉnh Holm` |
| Bài toán | `P<lớp>_<tên>_<tham số>` | `P2_wallgap_w0.01`, `P3_box_d4` |
| Config | `configs/<tên>.yaml`, kết quả ra `results/<tên>/` | `configs/ablation.yaml` → `results/ablation/` |
| Nhãn planner | tên thuật toán, thêm `(OMPL)` nếu không tự cài | `Informed RRT* (OMPL)` |
| Hình trong báo cáo | `report/figures/<gói>-<nội dung>.pdf` | `report/figures/b-loglog-nn.pdf` |

- Tham số đã chốt ghi vào `goi/<X>/README.md`, không để rải rác trong code.
- Không sửa `configs/main.yaml` sau mốc G3 (đã đóng băng bằng tag `g3-config`).

## 7. Họp 21:00 mỗi tối (15 phút)

Mỗi người chuẩn bị 3 câu: đã xong gì (link PR), đang làm gì, đang bị chặn bởi việc nào. Ai trễ việc trên đường găng thì báo ngay, không đợi họp. Ghi chú họp theo mẫu trong thư mục `07_Hop_nhom` của nhóm.

## 8. Lỗi thường gặp

| Triệu chứng | Cách xử lý |
|---|---|
| `ModuleNotFoundError: No module named 'ipp'` | Chưa kích hoạt `.venv` hoặc chưa cài: `source .venv/bin/activate && pip install -e ".[dev,ompl]"` |
| `pip` không tìm thấy bản cài `ompl` | Kiểm tra Python 3.10–3.13, macOS 15 trở lên hoặc Linux; Windows dùng WSL2 |
| `make` báo không có lệnh `python` | Kích hoạt `.venv`, hoặc chạy `make test PY=.venv/bin/python` |
| `make figures` dừng với `LỆCH` hoặc `THIẾU` | `results/main` không phải bản đã chốt; chép lại từ `04_Ket_qua_chia_se/` (xem [results/README.md](results/README.md)) |
| Planner OMPL chạy mãi không dừng | Không dùng AORRTC; planner này đã bị chặn trong `ompl_bridge.py` |
| Kết quả OMPL đổi giữa hai lần chạy cùng seed | Seed đã đặt riêng cho từng lần chạy, nhưng planner tối ưu dừng theo thời gian nên số vòng lặp vẫn khác. RRT-Connect dừng ở lời giải đầu nên phải ra đúng cùng chi phí |
| Benchmark dừng giữa chừng hoặc thiếu dòng | Đọc `results/<tên>/worker_stderr.log`; trên macOS chạy kèm `caffeinate -i` |
| `make report` lỗi font hoặc T5 | Phải dùng XeLaTeX, không dùng pdfLaTeX |
| `make report` báo `File ... .sty not found` | BasicTeX thiếu gói: `sudo tlmgr install lastpage algorithm2e makecell multirow enumitem ifoddpage relsize` |
| Báo cáo hiện khung "chưa có ... chạy make figures" | Chưa sinh hình: chạy `make figures`, `make scaling` hoặc `make phs` rồi biên dịch lại |
