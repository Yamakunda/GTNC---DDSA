# CO5115 – Informed & batch sampling-based planning

Repo này là bài tập lớn môn Giải thuật nâng cao (HK261, chủ đề 1). Nhóm tự cài **RRT\*** và **Informed RRT\*** bằng Python, rồi so với RRT-Connect, Informed RRT\* và BIT\* của thư viện OMPL trên 3 lớp bài toán trong R²–R⁴. Mọi planner dùng chung một bộ kiểm tra va chạm và một bộ chạy thực nghiệm.

**Mới vào nhóm?** Đọc [docs/BAI_TOAN.md](docs/BAI_TOAN.md) trước: bài toán và hai thuật toán, giải thích bằng hình trong 5 phút.

Công việc chia thành 4 gói, mỗi thành viên nhận một gói:

| Gói | Tài liệu | Nội dung | Câu hỏi trả lời |
|---|---|---|---|
| A – Nền tảng | [`goi/A`](goi/A/) | Không gian cấu hình, bài toán, cầu nối OMPL, benchmark, tái lập | So sánh có công bằng và tái lập được không? |
| B – RRT\* | [`goi/B`](goi/B/) | Kd-tree, RRT\*, scaling, profiling | RRT\* hội tụ nhanh tới đâu, thời gian đi vào đâu? |
| C – Informed RRT\* | [`goi/C`](goi/C/) | Lấy mẫu PHS, Informed RRT\*, kiểm chứng lý thuyết, ablation | Informed sampling giúp bao nhiêu, theo số chiều? |
| D – Thực nghiệm | [`goi/D`](goi/D/) | c\* chính xác, thống kê, đồ thị | Kết luận nào có ý nghĩa thống kê? |

Ai nhận gói nào và cách làm việc chung (nhánh, commit, PR) nằm trong [CONTRIBUTING.md](CONTRIBUTING.md).

## Kiến trúc

```
Chạy     : configs/*.yaml ─► bench/run.py ─► planner tự cài | planner OMPL ─► results/<tên>/*.parquet
                                                    │               │
                                                    └── BoxWorld ───┘  (chung bộ kiểm tra va chạm, bộ đếm)
Phân tích: results/<tên>/ + c* (reference/) ─► check.py ─► stats.py ─► make_figures.py ─► figures/ ─► report/
```

| Thành phần | Phiên bản | Vai trò |
|---|---|---|
| Python | 3.10–3.13 (khuyến nghị 3.12) | Toàn bộ mã nguồn |
| NumPy, SciPy, statsmodels | theo `pyproject.toml` | Tính toán vector, kiểm định thống kê |
| OMPL | 2.0.3 (bản pip) | Planner tham chiếu viết bằng C++ |
| pandas + pyarrow | theo `pyproject.toml` | Lưu kết quả dạng parquet |
| matplotlib | theo `pyproject.toml` | Đồ thị, animation |
| pytest + hypothesis | theo `pyproject.toml` | 140 test |

## 1. Chuẩn bị

Bạn cần cài sẵn:

- **Python 3.12** và **Git**, trên Linux hoặc macOS 15 trở lên. Windows dùng WSL2, vì OMPL không có bản cài cho Windows.
- **`make`** và **`bash`**. macOS và Linux có sẵn.
- **ffmpeg**, chỉ khi chạy `make anim`.
- **XeLaTeX** (TeX Live hoặc MacTeX), chỉ khi biên dịch báo cáo trên máy.

```bash
git clone https://github.com/Yamakunda/GTNC---DDSA.git
cd GTNC---DDSA
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,ompl]"
```

Các lệnh bên dưới đều chạy ở thư mục gốc repo, với `.venv` đã kích hoạt.

## 2. Kiểm tra cài đặt

```bash
make test            # 140 passed
make smoke JOBS=4    # chạy thử cả pipeline với 3 lần/planner, khoảng 1 phút
```

Mở `figures/smoke/cost_time_P3_box_d4.png`. Nếu thấy đường cost–time của 5 planner là cả pipeline đã thông.

## 3. Kết quả thực nghiệm

Kết quả không nằm trong repo. Có hai cách để có kết quả.

### Cách 1: dùng bản kết quả của nhóm

Chép các thư mục kết quả từ thư mục chung `04_Ket_qua_chia_se/` vào `results/`, rồi kiểm tra bản vừa chép:

```bash
make check-results
```

Dùng cách này thì bảng và đồ thị sẽ giống số liệu trong báo cáo. Bước đối chiếu SHA-256 chỉ có tác dụng sau khi gói A chốt kết quả và commit `scripts/results.manifest`.

### Cách 2: tự chạy lại từ đầu

| Lệnh | Việc | Kết quả ở | Thời gian ước tính (4 tiến trình) |
|---|---|---|---|
| `make tune JOBS=4` | Chỉnh tham số trên seed 0–9, tách khỏi tập báo cáo | `results/tune/` | 5 phút |
| `make main JOBS=4` | Thực nghiệm chính: 9 bài toán × 5 planner × 50 lần | `results/main/` | 70 phút |
| `make ablation JOBS=4` | Cách lấy mẫu, tỉa cây, bán kính; cùng thời gian và cùng số vòng lặp | `results/ablation/`, `results/ablation_iters/` | 45 phút |
| `make extension JOBS=4` | BIT\*, SORRT\*, RRT\* của OMPL so với bản tự cài | `results/extension/` | 15 phút |
| `make scaling` | Log–log kd-tree và brute force, profiling | `results/scaling/` | 25 phút |
| `make phs` | Kiểm chứng công thức xác suất của tập informed | `results/phs/` | 1 phút |

`make all` chạy lần lượt test, các thực nghiệm trên (trừ `tune`), đồ thị và animation. Trên macOS, thêm `caffeinate -i` trước lệnh chạy lâu để máy không ngủ. `JOBS` nên bằng số lõi nhanh (trên Mac: `sysctl -n hw.perflevel0.physicalcpu`); chạy tràn sang lõi tiết kiệm điện thì mỗi lần chạy làm được ít vòng lặp hơn.

> **Chạy bao nhiêu lần là đủ?**
> - **Chạy thử** (xem mã có chạy không, xem trước bảng và hình): ít lần thôi. Dùng `make smoke` (3 lần, khoảng 1 phút), hoặc giảm số lần bằng `--runs` và ghi ra thư mục riêng để không đè lên kết quả chính:
>   `python -m ipp.bench.run configs/main.yaml --jobs 4 --runs 5 --out results/main_thu`
> - **Lấy số liệu** (chọn tham số, đưa vào báo cáo): chạy nhiều lần, giữ đúng số lần trong `configs/`: `tune` 10, `ablation` và `extension` 30, `main` 50. Đề yêu cầu ít nhất 50 lần mỗi planner khi so sánh chính.
> - Không kết luận "A tốt hơn B" từ số chạy thử.

Ngân sách của mỗi lần chạy tính bằng giây, nên chạy lại sẽ cho số liệu lệch nhẹ so với báo cáo. Chi tiết về các file kết quả và cách chốt bản dùng chung nằm trong [results/README.md](results/README.md).

## 4. Xem kết quả

```bash
make figures         # kiểm tra results/main, rồi sinh bảng và đồ thị vào figures/
make anim            # animation cho video, vào video/
make report          # biên dịch report/main.pdf
```

| Muốn xem | Mở file |
|---|---|
| Bảng tổng hợp: tỉ lệ thành công, thời gian, chi phí, gap | `figures/main/summary.csv` |
| Đường cost–time từng bài toán | `figures/main/cost_time_<bài toán>.pdf` |
| Kiểm định thống kê từng cặp planner | `figures/main/tests_cost.csv`, `tests_time.csv` |
| Lợi ích của informed sampling theo số chiều | `figures/main/within5_vs_d.pdf` |
| Độ phức tạp đo được, tỉ trọng thời gian | `results/scaling/*.pdf` |

Cách viết và phân công từng mục của báo cáo nằm trong [report/README.md](report/README.md).

## 5. Chạy test

```bash
make test            # toàn bộ
make test GOI=b      # chỉ test của gói B (a | b | c | d)
```

## 6. Dọn dẹp

```bash
make clean           # XÓA toàn bộ results/, figures/ và video/ đã sinh
```

Chép kết quả cần giữ sang `04_Ket_qua_chia_se/` trước khi chạy lệnh này.

## Các lệnh hữu ích khác

| Lệnh | Tác dụng |
|---|---|
| `make help` | Danh sách mọi lệnh `make` |
| `python -m ipp.bench.run configs/main.yaml --runs 2 --budget-scale 0.2 --out results/try` | Chạy thử một config với ít lần chạy |
| `python -m ipp.analysis.make_figures results/smoke` | Sinh bảng và đồ thị cho một thư mục kết quả |
| `make check-results DIRS=results/ablation` | Kiểm tra một thư mục kết quả |
| `python -m ipp.viz.animate --planner informed --problem clutter --out video/irrt.mp4` | Animation một planner |
| `grep -rnE '\\(todo\|TODO)\{' report/chapters report/main.tex` | Tìm chỗ còn thiếu trong báo cáo |

## Quy ước kỹ thuật

- Vật cản là phần trong **mở** của hộp. Cạnh được kiểm tra chính xác, không rời rạc hóa, nên không có tham số độ phân giải.
- Goal là một điểm. Planner tự cài đưa goal vào cây bằng goal bias 5%, chỉ trước khi có lời giải.
- Bán kính RRT\*: `r_n = min(γ (log n / n)^(1/d), η)`, với `γ = 1,1 γ*` và `η = 0,2 ×` đường chéo miền.
- Thời gian phụ thuộc máy và ngôn ngữ, nên luôn báo cáo kèm số lần kiểm tra va chạm.
- OMPL chỉ cho đặt seed một lần mỗi tiến trình, nên benchmark mở một tiến trình riêng cho mỗi lần chạy. Bộ nhớ đỉnh cũng cần điều này mới đo đúng.
- AIT\*/EIT\* không có trong bản pip của OMPL 2.0.3. AORRTC bị treo khi dùng MotionValidator viết bằng Python.

Tham số đã chốt và lý do nằm ở mục "Quyết định đã chốt" trong README của từng gói.

## Cấu trúc repo

```
.
├── docs/BAI_TOAN.md          # giới thiệu bài toán cho người mới
├── goi/<X>/                    # tài liệu của từng gói: A | B | C | D
│   ├── README.md               #   kết quả, quyết định đã chốt, các file, lệnh chạy
│   └── VIDEO.md                #   kịch bản video và câu hỏi có thể bị hỏi
├── src/ipp/                    # thư viện chung, mỗi thư mục con do một gói phụ trách
│   ├── geometry/  problems/  bench/      # A: va chạm, bài toán P1–P3, runner và kiểm tra kết quả
│   ├── spatial/                          # B: kd-tree, brute force
│   ├── sampling/  viz/                   # C: lấy mẫu PHS, animation
│   ├── reference/                        # D: c* bằng visibility graph
│   ├── planners/                         # base, ompl_bridge (A); rrt_star (B); informed_rrt_star (C)
│   └── analysis/                         # scaling (B); phs_check (C); stats, make_figures (D)
├── tests/goi_<x>/              # test của từng gói: goi_a | goi_b | goi_c | goi_d
├── configs/                    # smoke, tune, main, extension (A); ablation (C)
├── results/                    # kết quả (không đưa vào repo), xem results/README.md
├── report/                     # báo cáo XeLaTeX, xem report/README.md
├── .github/                    # CI và mẫu pull request
├── Makefile  pyproject.toml
├── CLAUDE.md                   # ngữ cảnh cho Claude Code
└── CONTRIBUTING.md             # quy ước làm việc của nhóm
```

Mã nguồn giữ trong một gói Python `ipp` thay vì tách theo thành viên, vì các phần kế thừa và gọi lẫn nhau: Informed RRT\* (C) kế thừa RRT\* (B), và cả hai dùng BoxWorld (A).

## Khai báo sử dụng AI

Bộ mã khởi đầu, tài liệu hướng dẫn và bản nháp báo cáo được soạn với sự hỗ trợ của Claude (Anthropic). Mỗi thành viên phải đọc, chạy test, chỉnh sửa và giải thích được phần mình phụ trách. Phạm vi sử dụng AI ghi trong bảng phân công ở đầu báo cáo.
