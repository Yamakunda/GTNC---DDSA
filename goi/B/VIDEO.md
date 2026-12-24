# Kịch bản video gói B · RRT\* và kd-tree (~5–6 phút)

Thứ tự chung và quy định quay ở [goi/VIDEO.md](../VIDEO.md). Số liệu lấy từ mục "Tóm tắt kết quả" của [README.md](README.md).

## Trước khi quay

```bash
make scaling            # results/scaling/loglog_*.pdf, rrt_variants.pdf, profile_breakdown.pdf
make anim               # video/rrt_clutter.mp4
```

## Các bước

| Bước | Hiện gì | Nói gì |
|---|---|---|
| 1 | `video/rrt_clutter.mp4` | Cây RRT\* lớn dần, rewiring làm đường đi ngắn lại |
| 2 | Mã giả RRT\*, rồi `rrt_variants.pdf` | ChooseParent, Rewire, bán kính r_n và điều kiện γ > γ\*. Tắt Rewire thì đường gap nằm ngang; tắt cả hai là RRT |
| 3 | Bất biến I1–I4 | Vì sao rewire không tạo chu trình |
| 4 | `loglog_nn_query.pdf`, `loglog_rrt_total.pdf` | Độ dốc đo được so với lý thuyết; điểm giao kd-tree – brute force |
| 5 | `profile_breakdown.pdf` | Thời gian chia cho nearest-neighbour, collision checking, sampling |

## Nếu bị hỏi

- **RRT vì sao không tối ưu tiệm cận?** RRT không bao giờ sửa cạnh đã thêm, nên hội tụ về một lời giải không tối ưu.
- **Vì sao kd-tree thua brute force khi n nhỏ?** Kd-tree duyệt từng nút bằng vòng lặp Python, còn brute force là một phép NumPy vector hóa.
- **Vì sao rewire không tạo chu trình?** Tổ tiên của x_new có chi phí không lớn hơn cost(x_new), nên không bao giờ thỏa điều kiện đổi cha.
- **Mỗi vòng kiểm tra bao nhiêu cạnh?** Tối đa số láng giềng cộng 1. ChooseParent chỉ thử đỉnh rẻ hơn x_new, Rewire chỉ thử đỉnh đắt hơn, nên không cạnh nào bị kiểm tra hai lần.
- **Rewire phải cập nhật cả cây con, sao vẫn nói O(N log N)?** Cận đó chưa gồm phần này. Đo thật thì trung bình mỗi vòng chỉ cập nhật vài đỉnh.
- **Vì sao lá 64 điểm?** Đo thấy nhanh hơn lá 16 từ 19 tới 32%, lá to hơn nữa thì gần như không lợi thêm.
- **Kd-tree có luôn nhanh hơn không?** Không. Dưới khoảng 2.400 vòng (d = 2) hoặc 5.100 vòng (d = 4), brute force bằng NumPy nhanh hơn.
- **Brute force d = 4 sao dốc hơn 2?** Do NumPy phải cấp phát lại mảng tạm lớn ở mỗi truy vấn, không phải do thuật toán.

## Nếu có sự cố

| Triệu chứng | Xử lý |
|---|---|
| Chưa có `rrt_clutter.mp4` | Kiểm tra ffmpeg (`ffmpeg -version`), rồi chạy lại `make anim` |
