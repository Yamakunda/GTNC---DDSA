# Informed & batch sampling-based planning – BTL CO5115 (HK261)

Nhóm tự cài **RRT\*** và **Informed RRT\*** bằng Python, rồi so với **RRT-Connect, Informed RRT\*, BIT\*, SORRT\*** của OMPL trên 3 lớp bài toán trong R²–R⁴. Đủ metric và quy chuẩn thống kê của đề.

| Gói | Phụ trách | Câu hỏi chính |
|---|---|---|
| [A – Nền tảng](goi/A/README.md) | Không gian cấu hình, bài toán, cầu nối OMPL, benchmark, tái lập | So sánh có công bằng và tái lập được không? |
| [B – RRT\*](goi/B/README.md) | Kd-tree, RRT\*, scaling, profiling | RRT\* hội tụ tới đâu; thời gian đi vào đâu? |
| [C – Informed RRT\*](goi/C/README.md) | Lấy mẫu PHS, Informed RRT\*, kiểm chứng lý thuyết, ablation | Informed sampling giúp bao nhiêu, theo số chiều? |
| [D – Thực nghiệm](goi/D/README.md) | c\* chính xác, thống kê, đồ thị, mở rộng | Kết luận nào có ý nghĩa thống kê? |

Người nhận từng gói ghi trong [CONTRIBUTING.md](CONTRIBUTING.md). Cách làm việc chung (nhánh, commit, PR) cũng ở đó.

## Kiến trúc

```
 configs/*.yaml ──► bench/run.py ──(spawn pool, seed = seed_base + run)──► results/<tên>/
                        │                                                runs.parquet
                        ▼                                                events.parquet
            ┌──────── Problem (P1 | P2 | P3) ─────────┐                  problems.json
            │   BoxWorld: is_valid / segment_valid    │                  meta.json (máy, phiên bản)
            │   bộ đếm state_checks, edge_checks      │                        │
            └────────┬────────────────────┬───────────┘                        ▼
                     │ dùng chung          │ dùng chung              analysis/stats.py
          ┌──────────▼─────────┐  ┌───────▼────────────────┐        analysis/make_figures.py
          │ planner tự cài     │  │ ompl_bridge.py         │                 │
          │ RRT* ◄── kd-tree   │  │ RRTConnect, RRTstar,   │                 ▼
          │ Informed RRT*      │  │ InformedRRTstar,       │        figures/<tên>/*.pdf, summary.tex
          │   ◄── PHS sampler  │  │ BITstar, SORRTstar     │                 │
          └────────────────────┘  └────────────────────────┘                 ▼
                     reference/visibility.py ──► c* chính xác ──►    report/ (XeLaTeX)
```

| Thành phần | Phiên bản | Vai trò |
|---|---|---|
| Python | 3.10–3.13 (khuyến nghị 3.12) | Toàn bộ mã |
| NumPy, SciPy | theo `pyproject.toml` | Tính toán vector, kiểm định |
| OMPL | 2.0.3 (pip, bindings nanobind) | Planner tham chiếu C++ |
| pandas + pyarrow | – | Lưu kết quả dạng parquet |
| matplotlib | – | Đồ thị, animation |
| pytest + hypothesis | – | 29 test, kiểm thử dựa trên tính chất |

## 1. Chuẩn bị

Cần: Git, Python 3.12, Linux hoặc macOS 15+. Windows dùng WSL2 (OMPL không có wheel Windows). `make anim` cần thêm ffmpeg.

```bash
git clone https://github.com/Yamakunda/GTNC---DDSA.git
cd GTNC---DDSA
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,ompl]"
```

## 2. Kiểm tra

```bash
make test            # 29 passed, ~2–3 phút
make smoke JOBS=4    # chạy thử cả pipeline, ~1 phút
```

Mở `figures/smoke/cost_time_P3_box_d4.png`: thấy 5 đường cost–time là đã thông.

## 3. Chạy lại toàn bộ kết quả

| Lệnh | Việc | Ra ở đâu | Thời gian (8 lõi) |
|---|---|---|---|
| `make tune` | Chỉnh tham số trên seed 0–9 (tách khỏi tập báo cáo) | `results/tune/` | 10 phút |
| `make main JOBS=8` | Thực nghiệm chính: 9 bài toán × 5 planner × 50 lần | `results/main/` | ~30 phút |
| `make ablation JOBS=8` | Cách lấy mẫu, tỉa cây, γ, số mũ bán kính | `results/ablation/` | ~30 phút |
| `make extension JOBS=8` | BIT\*, SORRT\*, RRT\* của OMPL so với bản tự cài | `results/extension/` | ~15 phút |
| `make scaling` | Log–log kd-tree / brute force, profiling | `results/scaling/` | ~10 phút |
| `make phs` | Kiểm chứng công thức xác suất PHS | `results/phs/` | 1 phút |
| `make check-results` | Kiểm tra kết quả: đủ lần chạy, đường đi hợp lệ, chi phí ≥ c\*, khớp manifest | – | vài giây |
| `make figures` | Bảng và đồ thị cho báo cáo (tự kiểm tra `results/main` trước) | `figures/<tên>/` | 1 phút |
| `make anim` | Animation MP4 cho video | `video/` | 2 phút |

`make all` chạy tất cả theo thứ tự.

### Kiểm tra kết quả (giống `make check-data` của repo Data Engineering)

Kết quả benchmark phụ thuộc thời gian, nên chạy lại không ra cùng byte. Vì vậy cả nhóm phân tích **chung một bản** do gói A chạy ở ngày 3:

```bash
# Gói A, sau khi make main xong và check-results đạt:
make manifest                     # ghi scripts/results.manifest (SHA-256 + số dòng từng file)
git add scripts/results.manifest && git commit -m "goi-a: chốt kết quả main"
# rồi chép results/ sang 04_Ket_qua_chia_se/

# Các gói khác, sau khi chép results/ từ 04_Ket_qua_chia_se/ về:
make check-results                # OK = đang dùng đúng bản đã chốt; LỆCH = chép lại
``` `meta.json` trong mỗi thư mục kết quả ghi CPU, hệ điều hành và phiên bản thư viện.

## 4. Các lệnh hữu ích

| Muốn | Lệnh |
|---|---|
| Chạy test của một gói | `pytest tests/test_phs.py -v` |
| Chạy một config với ít lần chạy | `python -m ipp.bench.run configs/main.yaml --runs 2 --budget-scale 0.2 --out results/try` |
| Xem bảng tóm tắt | `python -m ipp.analysis.make_figures results/smoke` → `figures/smoke/summary.csv` |
| Animation một planner | `python -m ipp.viz.animate --planner informed --problem clutter --out video/irrt.mp4` |
| Biên dịch báo cáo | `cd report && xelatex main && bibtex main && xelatex main && xelatex main` |
| Kiểm tra một thư mục kết quả | `make check-results DIRS=results/ablation` |
| Tìm chỗ còn thiếu | `grep -rn "todo\|TODO" report/ goi/` |
| Xóa kết quả | `make clean` |

## 5. Quy ước kỹ thuật

Các quyết định đã chốt và lý do nằm trong mục "Quyết định đã chốt" của mỗi `goi/<X>/README.md`. Những điểm ảnh hưởng tới cả nhóm:

- Vật cản là phần trong **mở** của hộp. Cạnh được kiểm tra chính xác (slab test), nên không có tham số độ phân giải. OMPL dùng chung hàm này.
- Bán kính RRT\*: `r_n = min(γ (log n / n)^(1/d), η)`, `γ = 1.1 γ*`, `η = 0.2 ×` đường chéo miền.
- Luôn báo cáo kèm số lần kiểm tra va chạm. Đại lượng này không phụ thuộc ngôn ngữ, nên dùng được khi so Python với C++.
- AIT\*/EIT\* chưa có trong bản pip của OMPL; AORRTC treo khi dùng MotionValidator Python.

## 6. Cấu trúc repo

```
.
├── README.md                ← bạn đang đọc
├── CONTRIBUTING.md          ← ai làm gì, nhánh, commit, PR, quy ước đặt tên
├── goi/
│   ├── A/ B/ C/ D/README.md ← tóm tắt kết quả, quyết định đã chốt, file, lệnh chạy của từng gói
│   └── VIDEO.md             ← kịch bản video (Bước | Hiện gì | Nói gì) + câu hỏi có thể bị hỏi
├── src/ipp/
│   ├── geometry/            BoxWorld, kiểm tra va chạm, bộ đếm            (A)
│   ├── problems/            P1 clutter, P2 khe hẹp + bẫy chữ U, P3 hộp R^d (A)
│   ├── planners/            base, rrt_star (B), informed_rrt_star (C), ompl_bridge (A)
│   ├── spatial/             kd-tree, brute force                          (B)
│   ├── sampling/            lấy mẫu PHS                                   (C)
│   ├── reference/           c* bằng visibility graph                      (D)
│   ├── bench/               runner song song                              (A)
│   ├── analysis/            stats, make_figures (D); scaling (B); phs_check (C)
│   └── viz/                 animation                                     (C)
├── configs/                 smoke, tune, main (A); ablation (C); extension (D)
├── scripts/results.manifest ← SHA-256 của bản kết quả đã chốt (gói A ghi sau ngày 3)
├── tests/                   29 test, đầu mỗi file ghi gói phụ trách
├── report/                  XeLaTeX theo mẫu HCMUT, xem report/README.md
├── .github/                 CI + mẫu pull request
├── results/ figures/ video/ ← sinh ra khi chạy, không commit
└── Makefile, pyproject.toml
```

## 7. Khai báo sử dụng AI (mục 5.4 của đề)

Bộ mã khởi đầu được soạn với sự hỗ trợ của Claude (Anthropic). Mỗi thành viên phải đọc, chạy test, chỉnh sửa và tự giải thích được phần mình phụ trách. Phạm vi sử dụng AI ghi trong bảng phân công ở đầu báo cáo.
