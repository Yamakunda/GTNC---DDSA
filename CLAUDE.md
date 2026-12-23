# CLAUDE.md – BTL CO5115: Informed & batch sampling-based planning

Claude Code đọc file này đầu mỗi phiên. Luôn trả lời người dùng bằng **tiếng Việt**.

## 1. Bối cảnh

- Môn CO5115 Giải thuật nâng cao, HCMUT, HK261. Đề tài chủ đề 1. Đề gốc: `../BTL_Informed_Planning/00_De_bai/` (PDF).
- Nhóm 4 người, làm trong 5 ngày, **hạn nộp dự kiến thứ Bảy 26/12/2026**:
  - Nguyễn Duy 2670274
  - Nguyễn Lê Thành Đạt 2670267
  - Nguyễn Trường Sơn 2670360
  - Nguyễn Hoàng Ân 2670247
- Phân công: A Nguyễn Trường Sơn, B Nguyễn Hoàng Ân, C Nguyễn Lê Thành Đạt, D Nguyễn Duy.
- Repo: https://github.com/Yamakunda/GTNC---DDSA.git, nhánh `main`.
- Kế hoạch đầy đủ (Claude Docs, chỉ xem trên claude.ai):
  - Bản đầy đủ: https://claude.ai/artifact/B6NxfCeL9GFh2AGSnCLzvv
  - Bản ngắn: https://claude.ai/artifact/EeUepMQK3Uy5t9RjnvreMP
- Thư mục chung của nhóm là `../BTL_Informed_Planning/`, nằm cạnh repo (máy khác có thể đặt chỗ khác, khi đó hỏi người dùng):
  - `04_Ket_qua_chia_se/`: chép kết quả để chia sẻ
  - `05_Bao_cao/`, `06_Video/`, `07_Hop_nhom/`, `08_Nop_bai/`

## 2. Repo có gì (đọc trước khi sửa)

- `README.md`: kiến trúc, bảng lệnh, cây thư mục.
- `CONTRIBUTING.md`: gói nào sở hữu file nào, quy ước nhánh `goi-<x>/<việc>`, commit `goi-<x>: ...`, PR, đặt tên.
- `goi/A–D/README.md`: Tóm tắt kết quả (hiện là **số chạy thử**), Quyết định đã chốt, Các file, Chạy.
- `goi/VIDEO.md`: thứ tự và quy định chung của video. Kịch bản từng gói ở `goi/<X>/VIDEO.md`.
- `results/README.md`: các file kết quả, vì sao dùng chung một bản, cách chốt manifest.
- `scripts/results.manifest` (có sau ngày 3): SHA-256 của bản kết quả đã chốt. `make check-results` kiểm tra kết quả đủ, hợp lệ và đúng bản đó.
- `report/`: XeLaTeX theo mẫu HCMUT. **Văn phong viết theo mục "Văn phong" trong `report/README.md`**. `report/README.md` ghi gói nào viết mục nào. Chỗ còn thiếu đánh dấu `\todo{}`. Hình chèn bằng `\hinh{file.pdf}`: lệnh này tự tìm trong `../figures/*` và hiện khung TODO nếu chưa có hình.
- Mã ở `src/ipp/`. Test ở `tests/goi_<x>/` (123 test), chạy riêng một gói bằng `make test GOI=<x>`.

## 3. Lưu ý kỹ thuật (đã gặp, đừng lặp lại)

**OMPL 2.0.3 (pip, nanobind)**
- Tạo state bằng `space.allocState()`.
- `ou.RNG.setSeed` chỉ gọi được **một lần mỗi tiến trình**. Đã xử lý bằng cờ `_SEEDED`.
- AIT*/EIT* không có trong bản pip.
- AORRTC treo khi dùng MotionValidator Python. Đã chặn trong `_BROKEN`, đừng gỡ ra.

**Runner và môi trường**
- Benchmark dùng multiprocessing `spawn`. Log của worker nằm ở `results/<tên>/worker_stderr.log`.
- macOS: chạy job dài bằng `caffeinate -i make main JOBS=<số lõi nhanh>` (`sysctl -n hw.perflevel0.physicalcpu`). Dùng cả lõi tiết kiệm điện làm RRT* mất 35–40% số vòng lặp.
- Mỗi lần chạy một tiến trình mới (`maxtasksperchild=1`): cần cho bộ nhớ đỉnh và seed của OMPL, đừng tăng lên.

**Git**
- Không commit `results/`, `figures/`, `video/`, `.venv/`.
- Không sửa `configs/main.yaml` sau khi đã gắn tag `g3-config`.

**Báo cáo**
- Biên dịch bằng `make report` (XeLaTeX). pdflatex không chạy được vì thiếu T5.
- Số liệu trong báo cáo và README gói phải lấy từ `results/`, không gõ từ trí nhớ.

## 4. Việc tiếp theo (theo thứ tự)

Đánh dấu `[x]` khi xong.

### Ngày 0–1 (21–22/12): khởi động
- [ ] Người dùng tự `git push origin main`.
- [ ] Dựng môi trường:
  - `python3.12 -m venv .venv && source .venv/bin/activate && pip install -e ".[dev,ompl]"`
  - `make test` → 123 passed
  - `make smoke JOBS=4` → mở `figures/smoke/cost_time_P3_box_d4.png` kiểm tra.
- [ ] Bật branch protection cho `main` (GitHub → Settings → Branches). Việc này người dùng tự làm.
- [x] Nhóm chọn gói. Đã điền tên vào:
  - bảng mục 1 của `CONTRIBUTING.md`
  - `report/chapters/00_phan_cong.tex`
  - tiêu đề `goi/<X>/README.md` (chỗ `<người nhận>`)
- [ ] Bìa báo cáo (`report/main.tex`): điền tên giảng viên và số nhóm. Hỏi người dùng, không đoán.
- [ ] Docs kế hoạch còn ghi mục 5.6/5.7. Báo cáo hiện là **5.7 Scaling (B), 5.8 Ablation (C)**. Nhắc người dùng sửa trên claude.ai, vì Claude Code không sửa được Docs.

### Ngày 2 (23/12): chỉnh tham số, mốc G3
- [x] Bổ sung đo **bộ nhớ đỉnh** vào `bench/run.py` (cột `mem_peak_mb`, `mem_solve_mb`).
- [x] `make tune`: giữ mặc định `eta_frac` 0,2 và `goal_bias` 5% (số ở `goi/A/README.md`).
- [x] Chạy `main` bản tạm 20 lần/planner để cả nhóm viết trước. **Không dùng để kết luận.**
- [ ] Gói B, C rà xong mã thuật toán trong ngày 23/12. C xong; B chưa. **B sửa mã sau `make main` thì phải chạy lại `main`, `extension`, `ablation`.**
- [x] Chốt `configs/main.yaml`, tag `g3-config` ở commit `529b22d`.

### Ngày 3 (24/12): chạy chính (đường găng)
- [x] (23/12, 60 phút, cắm sạc) `caffeinate -i make main JOBS=4`, khoảng 70 phút với 4 lõi nhanh. Cắm sạc, tắt Low Power Mode, không mở việc nặng khác. Kiểm tra trong `runs.parquet`:
  - đủ 9 × 5 × 50 = 2.250 dòng
  - mọi đường đi đều `path_valid`
- [x] Chạy song song hoặc sau đó (23/12; `ablation` chạy lại trên máy chính, `make scaling` CHƯA chạy, `make vamp` xong):
  - `make ablation` (gồm `ablation` và `ablation_iters`). Nếu dùng kết quả gói C đã chạy trên máy khác thì chép `results/ablation` và `results/ablation_iters` của gói C vào `04_Ket_qua_chia_se/` rồi về `results/` trước khi `make manifest`.
  - `make extension` (gói A, có thể bỏ nếu trễ)
  - `make scaling`
  - `make phs`
- [x] `make check-results` phải đạt. Sau đó `make manifest` (16 file), commit `scripts/results.manifest` (`goi-a: chốt kết quả main`).
- [x] `make figures`. Chép `results/` và `figures/` sang `../BTL_Informed_Planning/04_Ket_qua_chia_se/`.
- [ ] Các thành viên khác chép `results/` về máy, chạy `make check-results`: phải ra OK, không LỆCH.

### Ngày 4 (25/12): số liệu và báo cáo
Trước khi viết: đọc mục "Văn phong" trong `report/README.md`. Mỗi thành phần viết theo khung Mục tiêu / Đầu vào / Xử lý / Cơ sở lý thuyết / Tham số đã chốt / Kiểm chứng và kết quả. Mỗi nhận xét phải có số lấy từ `results/` (đã qua `make check-results`).
- [ ] Thay số chạy thử bằng số thật trong "Tóm tắt kết quả" của `goi/A–D/README.md`.
- [ ] Điền bảng 5.2 "Kiểm tra tính đúng" trong `05_experiments.tex` bằng đầu ra của `make check-results`, `make phs` và `make test`.
- [ ] Chương 5: dùng `\hinh{cost_time_<bài toán>.pdf}` và `\input{../figures/main/summary.tex}`. Kiểm định lấy từ `tests_*.csv`. Chỉ kết luận "A tốt hơn B" khi `significant = True` sau Holm.
- [ ] Chương 1–4 đã có bản nháp: mỗi gói đọc, kiểm chứng, sửa phần của mình. Chương 6, 7 và tóm tắt viết sau khi có số liệu (xem `report/README.md`).
- [ ] Phụ lục: tái lập, tham số đã thử, bảng đầy đủ.

### Ngày 5 (26/12): video, tái lập, nộp
- [ ] `make anim`. Quay video theo `goi/<X>/VIDEO.md`, mỗi đoạn có tên người trình bày.
- [ ] Kiểm tra tái lập: clone sạch vào thư mục mới, rồi `make test && make smoke && make check-results DIRS=results/smoke`.
- [ ] Báo cáo không còn `\todo` (lệnh kiểm tra ở `report/README.md`), và `goi/*/README.md` không còn chỗ `<...>` hay số chạy thử.
- [ ] Biên dịch PDF cuối. Đóng gói vào `../BTL_Informed_Planning/08_Nop_bai/`: PDF báo cáo, zip mã (không kèm `.venv`, `results`), link video.

### Thứ tự cắt bỏ nếu trễ
1. VAMP / Panda (mục 6.3)
2. Thí nghiệm mở rộng (A4)
3. Bớt biến thể ablation
4. Giảm số lần chạy chính từ 50 xuống 30

Không cắt: kiểm định thống kê, c*, video, khai báo AI.

## 5. Cách làm việc với Claude Code ở repo này

- Trước khi sửa file thuộc một gói, xem gói đó trong `CONTRIBUTING.md`. Sửa phần chung (`pyproject.toml`, `Makefile`, `planners/__init__.py`, `main.tex`) thì báo người dùng.
- Sau mỗi thay đổi mã: chạy `make test`.
- Commit theo quy ước `goi-<x>: ...` và chỉ commit khi người dùng yêu cầu. Thành viên khác nên commit bằng tài khoản của họ (lịch sử commit dùng để đối chiếu đóng góp).
- Không đọc hoặc commit `.env` hay bí mật.
- Khai báo AI (mục 5.4 của đề) ghi ở `00_phan_cong.tex`. Cập nhật phạm vi dùng AI khi có thay đổi.
