# Bài toán của nhóm, đọc trong 5 phút

Dành cho người chưa đọc bài báo hay mã nguồn. Đọc xong bạn sẽ biết nhóm giải bài gì, hai thuật toán chính khác nhau ở đâu, và gói của mình nằm ở đâu.

## 1. Bài toán

Cho một điểm xuất phát, một điểm đích và các vật cản. Tìm đường **ngắn nhất** đi từ điểm đầu tới đích mà **không đụng vật cản**.

![Bốn kiểu bài toán và đường ngắn nhất](bai_toan.png)

*Chấm xanh lá: xuất phát. Ngôi sao: đích. Khối xám: vật cản. Đường cam: đường ngắn nhất.*

| Kiểu | Khó ở chỗ nào |
|---|---|
| P1: nhiều vật cản | Có rất nhiều đường vòng, khó biết đường nào ngắn nhất |
| P2: khe hẹp | Chỉ có một lối đi rất nhỏ, chọn điểm ngẫu nhiên khó trúng |
| P2: bẫy chữ U | Phải đi lùi khỏi đích trước rồi mới tới được đích |
| P3: một hộp chắn | Hình đơn giản, nhưng tăng dần từ 2 lên 4 chiều để xem thuật toán chậm đi ra sao |

**Vì sao cần nhiều hơn 3 chiều?** Mỗi khớp của tay máy là một chiều. Tay máy 6 khớp là bài toán 6 chiều.

**Vì sao không chia lưới rồi chạy Dijkstra hay A\*?** Chia mỗi chiều thành 100 ô thì 2 chiều có 10 nghìn ô, còn 6 chiều có 1.000 tỉ ô. Vì vậy người ta dùng cách **lấy điểm ngẫu nhiên** thay vì xét hết mọi ô.

## 2. Hai thuật toán nhóm tự viết

**RRT\*** nuôi một cái cây từ điểm xuất phát:

1. Chọn một điểm ngẫu nhiên.
2. Tìm đỉnh gần nhất trong cây, đi một bước về phía điểm đó.
3. Nếu không đụng vật cản thì thêm điểm mới vào cây, nối với đỉnh nào cho đường từ gốc ngắn nhất.
4. Xem các đỉnh xung quanh có đi qua điểm mới thì ngắn hơn không. Nếu có thì nối lại (bước này gọi là *rewire*).

Chạy càng lâu, đường tìm được càng gần đường ngắn nhất.

**Informed RRT\*** thêm một ý: khi đã có một đường dài `c`, muốn tìm đường ngắn hơn thì chỉ cần tìm **trong một hình elip** có hai tiêu điểm là điểm đầu và đích. Điểm nằm ngoài elip chắc chắn cho đường dài hơn `c`, nên bỏ qua. Đường càng ngắn, elip càng nhỏ, việc tìm càng tập trung.

![RRT* tìm khắp nơi, Informed RRT* chỉ tìm trong elip](rrt_va_informed.png)

*Cùng 1.500 vòng lặp, cùng seed. RRT\* rải khắp bản đồ, Informed RRT\* chỉ tìm trong elip nên đường ngắn hơn. Đây là một lần chạy để minh họa, không phải kết quả thực nghiệm.*

## 3. Nhóm cần trả lời gì

So hai thuật toán tự viết với RRT-Connect, Informed RRT\* và BIT\* của thư viện OMPL:

- Thuật toán nào tìm được đường **đầu tiên** nhanh hơn?
- Sau cùng một khoảng thời gian, thuật toán nào cho đường **ngắn hơn**?
- Khi số chiều tăng, Informed RRT\* còn lợi nhiều hơn RRT\* không?
- Khác biệt đó là thật hay do may rủi? Vì có yếu tố ngẫu nhiên, mỗi thuật toán phải chạy 50 lần rồi dùng kiểm định thống kê.

## 4. Gói nào làm phần nào

| Gói | Nói đơn giản | Tài liệu |
|---|---|---|
| A – Nền tảng | Dựng bản đồ, kiểm tra va chạm, chạy thí nghiệm cho cả nhóm | [goi/A](../goi/A/README.md) |
| B – RRT\* | Thuật toán gốc, và cách tìm đỉnh gần nhất cho nhanh (kd-tree) | [goi/B](../goi/B/README.md) |
| C – Informed RRT\* | Ý tưởng hình elip, chứng minh vì sao đúng, thử tắt từng phần xem ảnh hưởng | [goi/C](../goi/C/README.md) |
| D – Thống kê | Tính đường ngắn nhất thật sự để làm chuẩn, kiểm định, vẽ đồ thị | [goi/D](../goi/D/README.md) |

## 5. Từ hay gặp

| Từ | Nghĩa |
|---|---|
| Planner | Thuật toán tìm đường |
| c\* | Độ dài đường ngắn nhất thật sự, dùng làm chuẩn |
| Gap | Đường tìm được dài hơn c\* bao nhiêu phần trăm |
| Seed | Số khởi tạo ngẫu nhiên. Cùng seed thì ra cùng dãy điểm ngẫu nhiên |
| Kd-tree | Cấu trúc dữ liệu giúp tìm điểm gần nhất mà không phải so với mọi điểm |
| PHS | Tên kỹ thuật của hình elip trên khi có nhiều chiều |
| Ablation | Tắt từng phần của thuật toán để xem phần nào tạo ra lợi ích |
| Tối ưu tiệm cận | Chạy càng lâu thì kết quả càng tiến gần đường ngắn nhất |

## Đọc tiếp

1. [README.md](../README.md): cài đặt và chạy thử.
2. [CONTRIBUTING.md](../CONTRIBUTING.md): cách làm việc chung.
3. README của gói bạn nhận (bảng ở mục 4).
4. Chương 2 của báo cáo ([02_problem.tex](../report/chapters/02_problem.tex)): phát biểu bài toán chính xác bằng ký hiệu toán.
