# Báo cáo

Biên dịch: `make report` ở thư mục gốc repo, ra `report/main.pdf`. Trên Overleaf, chọn Compiler → XeLaTeX.

Chạy `make figures` trước để có đủ hình (thiếu hình thì PDF hiện khung TODO). BasicTeX trên macOS thiếu vài gói; cài một lần:

```bash
sudo tlmgr update --self
sudo tlmgr install lastpage ifoddpage makecell multirow algorithm2e enumitem relsize
```

Gặp lỗi `File 'xxx.sty' not found` thì cài thêm gói đó bằng `sudo tlmgr install xxx`.

Bố cục theo mẫu HCMUT: bìa trường, header logo, bảng phân công và khai báo AI ngay sau mục lục, mỗi gói viết chương của mình.

**Trạng thái hiện tại:** Chương 1–4 và phần thiết lập của Chương 5 là bản nháp. Người phụ trách phải đọc, kiểm chứng và sửa lại theo cách hiểu của mình. Các mục cần số liệu thực nghiệm còn để `\todo{...}` (chữ cam). Trước khi nộp, lệnh sau phải không còn kết quả:

```bash
grep -rnE '\\todo\{' report/chapters report/main.tex | grep -v newcommand
```

| File | Nội dung | Gói viết |
|---|---|---|
| `chapters/00_phan_cong.tex` | Bảng phân công, trách nhiệm, khai báo AI | mỗi người điền dòng của mình; A chốt |
| `chapters/01_introduction.tex` | Bối cảnh, mục tiêu, phạm vi, các hướng tiếp cận, câu hỏi nghiên cứu | A |
| `chapters/02_problem.tex` | Phát biểu bài toán, độ khó, các loại đảm bảo | A |
| `chapters/03_algorithms.tex` | 3.1, 3.2, 3.5 | B |
| | 3.3, 3.4 | C |
| `chapters/04_analysis.tex` | 4.1, 4.4 | B |
| | 4.2, 4.3 | C |
| `chapters/05_experiments.tex` | 5.1 Kiến trúc và thiết lập, 5.2 kiểm tra tính đúng, 5.3 bài toán | A |
| | 5.4–5.6 kết quả, kiểm định, gap, 5.9 so với bài báo | D |
| | 5.7 Scaling và profiling | B |
| | 5.8 Ablation | C |
| | 5.10 Đã thử nhưng không áp dụng | mỗi gói 1–2 dòng |
| `chapters/06_extensions.tex` | Mở rộng | A |
| `chapters/07_conclusion.tex` | Kết luận | D |
| `chapters/appendix.tex` | Tái lập, tham số đã thử, bảng đầy đủ | A, D |
| `figures/` | Hình vẽ tay (sơ đồ kiến trúc...). Hình từ dữ liệu lấy thẳng từ `../figures/` | – |

Trước khi nộp, đối chiếu lại nơi đăng, năm và số trang của từng mục trong `references.bib`.

Số liệu chép từ mục "Tóm tắt kết quả" của `goi/<X>/README.md`, không gõ tay từ trí nhớ.

## Đối chiếu với yêu cầu của đề (mục 3.2)

| Điểm bắt buộc | Mục trong báo cáo |
|---|---|
| 1. Định nghĩa hình thức, độ khó | 2.2, 2.3 |
| 2. Tính đúng, loại đảm bảo | 2.4, 4.1, 4.2 |
| 3. Độ phức tạp thời gian và bộ nhớ | 4.4 |
| 4. Kiểm chứng log–log, profiling | 5.7 |
| 5. Thiết kế và ablation | 3.2, 3.3, 5.8 |
| 6. Optimality gap | 5.6 |
| Chủ đề 1: tập informed, xác suất theo d | 4.3 |

## Văn phong

Mỗi phần theo một khung cố định và có số liệu ở mọi nhận xét.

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

**3. Có đoạn "nếu bỏ thành phần này"**. Số liệu lấy từ ablation: tắt tỉa cây, lấy mẫu đều thay vì PHS, γ nhỏ hơn γ*.

**4. Nói rõ giới hạn của phép so sánh**. Ví dụ: Python với C++ chỉ so số lần kiểm tra va chạm; AIT*/EIT* không có trong bản pip nên không đưa vào.

**5. Hình thức:**
- Bảng dùng `booktabs` (`\toprule`, `\midrule`, `\bottomrule`) và `tabularx`; caption đặt dưới bảng, `[H]` để giữ vị trí.
- Mọi hình và bảng có `\label`, được nhắc trong văn bản trước khi xuất hiện.
- Số thập phân dùng dấu phẩy (`0{,}96`), hàng nghìn dùng dấu chấm (`2.250`).
- Câu ngắn, chủ động. Không viết "nhằm mục đích", "tiến hành thực hiện".
- Chương kết luận mở bằng một đoạn tổng kết, rồi 3–4 gạch đầu dòng, mỗi dòng một kết quả có số.
