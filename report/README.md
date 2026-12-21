# Báo cáo

Biên dịch: `cd report && xelatex main && bibtex main && xelatex main && xelatex main` (Overleaf: Compiler → XeLaTeX).

Bố cục theo mẫu HCMUT: bìa trường, header logo, bảng phân công + khai báo AI ngay sau mục lục, mỗi gói viết chương của mình. Chỗ còn thiếu đánh dấu `\todo{...}` (chữ cam); trước khi nộp, `grep -rn todo report/` phải trống.

| File | Nội dung | Gói viết |
|---|---|---|
| `chapters/00_phan_cong.tex` | Bảng phân công, trách nhiệm, khai báo AI | mỗi người điền dòng của mình; A chốt |
| `chapters/01_introduction.tex`, `02_problem.tex` | Giới thiệu, ý nghĩa thực tế, phát biểu bài toán | A |
| `chapters/03_algorithms.tex` | 3.1, 3.2, 3.5 | B |
| | 3.3, 3.4 | C |
| `chapters/04_analysis.tex` | 4.1–4.3 | C |
| | 4.4 | B |
| `chapters/05_experiments.tex` | Thiết lập, kiểm tra tính đúng, kết quả, kiểm định, gap | D |
| | 5.7 Scaling và profiling | B |
| | 5.8 Ablation | C |
| | 5.10 Đã thử nhưng không áp dụng | mỗi gói 1–2 dòng |
| `chapters/06_extensions.tex`, `07_conclusion.tex` | Mở rộng, kết luận | D |
| `chapters/appendix.tex` | Tái lập, tham số đã thử, bảng đầy đủ | A, D |
| `figures/` | Hình vẽ tay (sơ đồ kiến trúc...). Hình từ dữ liệu lấy thẳng từ `../figures/` | – |

Số liệu chép từ mục "Tóm tắt kết quả" của `goi/<X>/README.md`, không gõ tay từ trí nhớ.
