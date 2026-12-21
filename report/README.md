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

## Văn phong (theo báo cáo của repo DataEngineering_Project_261)

Báo cáo Data Engineering trình bày mỗi phần theo một khung cố định, có số liệu ở mọi nhận xét. Áp dụng như sau.

**1. Mỗi thuật toán hoặc thành phần (mục 3.x, 4.x, 5.7, 5.8) viết theo khung `itemize` có nhãn in đậm:**

```latex
\section{Informed RRT*}
\begin{itemize}
  \item \textbf{Mục tiêu:} câu hỏi mà thành phần này trả lời (lấy từ bảng đầu goi/<X>/README.md).
  \item \textbf{Đầu vào:} bài toán nào, tham số nào, ngân sách bao nhiêu.
  \item \textbf{Xử lý:} các bước đánh số (\begin{enumerate}), kèm thuật toán (algorithm2e) và tên hàm trong \texttt{...}.
  \item \textbf{Cơ sở lý thuyết:} vì sao cách làm đúng: bổ đề, công thức, trích dẫn \cite{...}.
  \item \textbf{Tham số đã chốt:} mỗi ngưỡng ghi nguồn. Ngưỡng lấy từ bài báo thì \cite; ngưỡng tự đặt thì ghi
        "quy ước của nhóm" và lý do (chép từ bảng "Quyết định đã chốt").
  \item \textbf{Kiểm chứng và kết quả:} số cụ thể từ results/, kèm hình/bảng có \label và được nhắc bằng \ref.
\end{itemize}
```

**2. Mỗi nhận xét phải có số.** Không viết "Informed RRT* tốt hơn rõ rệt". Viết "sau 15 s ở $d=4$, gap median của Informed RRT* là x\% (CI 95\% [a; b]) so với y\% của RRT*; khác biệt có ý nghĩa sau hiệu chỉnh Holm ($p=\dots$, $A_{12}=\dots$)".

**3. Có đoạn "nếu bỏ thành phần này"**, như bên kia viết "nếu bỏ qua bước làm sạch, số tín hiệu tăng từ 1.156 lên 3.570". Ở đây lấy từ ablation: tắt tỉa cây, lấy mẫu đều thay vì PHS, γ nhỏ hơn γ*.

**4. Nói rõ giới hạn của phép so sánh**, như bên kia ghi "Flink chưa được kiểm thử trên cùng bộ dữ liệu nên không so định lượng". Ở đây: Python với C++ chỉ so số lần kiểm tra va chạm; AIT*/EIT* không có trong bản pip nên không đưa vào.

**5. Hình thức:**
- Bảng dùng `booktabs` (`\toprule`, `\midrule`, `\bottomrule`) và `tabularx`; caption đặt dưới bảng, `[H]` để giữ vị trí.
- Mọi hình và bảng có `\label`, được nhắc trong văn bản trước khi xuất hiện.
- Số thập phân dùng dấu phẩy (`0{,}96`), hàng nghìn dùng dấu chấm (`2.250`).
- Câu ngắn, chủ động. Không viết "nhằm mục đích", "tiến hành thực hiện".
- Chương kết luận mở bằng một đoạn tổng kết, rồi 3–4 gạch đầu dòng, mỗi dòng một kết quả có số.
