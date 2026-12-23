# Kịch bản video gói D · Kết quả (~5–6 phút)

Thứ tự chung và quy định quay ở [goi/VIDEO.md](../VIDEO.md). Số liệu lấy từ mục "Tóm tắt kết quả" của [README.md](README.md).

## Trước khi quay

```bash
make check-results DIRS=results/main    # phải đạt
make figures                            # figures/main, figures/extension
```

## Các bước

| Bước | Hiện gì | Nói gì |
|---|---|---|
| 1 | Thiết lập | 9 bài toán × 5 planner × 50 lần, ngân sách 5 s / 15 s, seed tách chỉnh / báo cáo |
| 2 | `cost_time_*.pdf`, `cost_checks_*.pdf` | Median + CI 95%, success rate theo thời gian; cùng số lần kiểm tra cạnh thì Python và C++ so được với nhau |
| 3 | `summary.tex`, `tests_cost.csv` | Chỉ nói "A tốt hơn B" khi có ý nghĩa sau Holm, kèm A12 |
| 4 | `within5_vs_d.pdf` | Lợi ích của informed sampling tăng theo d |
| 5 | Mở rộng | BIT\*, SORRT\* của OMPL so với bản tự cài (số từ [goi/A](../A/README.md)) |
| 6 | Kết luận | 3 kết luận có số; hạn chế (Python, robot điểm, chi phí là độ dài) |

## Nếu bị hỏi

- **Vì sao dùng Mann–Whitney thay vì t-test?** Phân phối chi phí lệch và có lần chạy chưa giải được (chi phí vô hạn).
- **Vì sao phải hiệu chỉnh Holm?** Mỗi bài toán so 10 cặp planner. Không hiệu chỉnh thì xác suất kết luận nhầm ít nhất một cặp tăng lên.
- **c\* có chắc đúng không?** Ở P3, công thức giải tích khớp visibility graph khi d = 2; mọi lần chạy đều được kiểm tra chi phí không nhỏ hơn c\*.

## Nếu có sự cố

| Triệu chứng | Xử lý |
|---|---|
| `make figures` dừng ở bước kiểm tra | Đọc dòng `LỆCH` hoặc `THIẾU`, chép lại `results/main` từ `04_Ket_qua_chia_se/` |
