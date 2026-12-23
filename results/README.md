# results/ (không commit)

```
results/
├── main/        # thực nghiệm chính (make main)
├── ablation/    # make ablation: cùng thời gian
├── ablation_iters/  # make ablation: cùng số vòng lặp
├── extension/   # make extension
├── tune/ smoke/ # chỉnh tham số, chạy thử: không dùng cho báo cáo
├── scaling/     # CSV và hình log–log, profiling (make scaling)
└── phs/         # CSV và hình kiểm chứng công thức PHS (make phs)
```

Mỗi thư mục benchmark (`main`, `ablation`, `extension`, `tune`, `smoke`) có các file:

| File | Nội dung |
|---|---|
| `runs.parquet` | Một dòng cho mỗi lần chạy: planner, bài toán, seed, thời gian tới lời giải đầu, chi phí cuối, số lần kiểm tra va chạm, bộ nhớ đỉnh |
| `events.parquet` | Các mốc chi phí theo thời gian, dùng để vẽ đường cost–time |
| `problems.json` | Hình học và c\* của từng bài toán |
| `meta.json` | CPU, hệ điều hành, phiên bản thư viện, commit và config đã dùng |
| `worker_stderr.log` | Lỗi của các tiến trình con |

Hai cột bộ nhớ trong `runs.parquet`, đơn vị MB:

- `mem_peak_mb`: RAM đỉnh của cả tiến trình, gồm Python, NumPy và OMPL.
- `mem_solve_mb`: phần đỉnh tăng thêm trong lúc planner chạy. Dùng cột này khi so các planner.

## Vì sao cả nhóm phải dùng chung một bản

Mỗi lần chạy dừng theo ngân sách tính bằng giây, nên số vòng lặp phụ thuộc tốc độ máy. Chạy lại cùng config, cùng seed vẫn ra số khác. Vì vậy **một người chạy, mọi người phân tích cùng bản đó**, và `scripts/results.manifest` (SHA-256 và số dòng từng file) dùng để chứng minh bạn đang dùng đúng bản. Manifest không dùng để so hai lần chạy khác nhau.

`make phs` là ngoại lệ: số mẫu và seed cố định, nên chạy lại cho cùng số liệu với cùng phiên bản NumPy.

## Nhận bản kết quả chung (cách mọi thành viên dùng)

1. Chép các thư mục từ `04_Ket_qua_chia_se/` vào `results/`. Riêng `results_main/` đổi tên thành `results/main/`.
2. Chạy `make check-results`. Kết quả `OK` nghĩa là đúng bản đã chốt; `LỆCH` hoặc `THIẾU` thì chép lại.
3. Chạy `make figures` để sinh bảng và đồ thị.

## Người chốt kết quả (gói A, sau khi config đã gắn tag `g3-config`)

```bash
caffeinate -i make main JOBS=<số lõi nhanh>   # Linux bỏ caffeinate -i
make check-results DIRS=results/main          # phải đạt
make manifest                                 # ghi scripts/results.manifest từ main, ablation, ablation_iters, extension
git add scripts/results.manifest
git commit -m "goi-a: chốt kết quả main"
```

Sau đó chép `results/` sang `04_Ket_qua_chia_se/`. Nếu chạy lại sau khi đã chốt, phải ghi manifest mới và báo cả nhóm chép lại.

## `make check-results` kiểm tra gì

- Đủ 4 file, đủ số lần chạy cho mỗi cặp bài toán × planner, không có dòng trùng.
- Mọi đường đi trả về không va chạm.
- Không có chi phí nhỏ hơn c\* (sai số 1e-6). Nếu có thì c\* hoặc bộ kiểm tra va chạm bị sai.
- `worker_stderr.log` không có Traceback.
- Khớp SHA-256 trong manifest, nếu đã có manifest.
