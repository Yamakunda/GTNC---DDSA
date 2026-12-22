# Kịch bản video gói C · Informed RRT\* (~5–6 phút)

Người trình bày: Nguyễn Lê Thành Đạt (2670267). Thứ tự chung và quy định quay ở [goi/VIDEO.md](../VIDEO.md). Số liệu lấy từ mục "Tóm tắt kết quả" của [README.md](README.md).

## Trước khi quay

```bash
make phs                # results/phs/phs_probability.pdf, phs_time.pdf
python -m ipp.analysis.ablation results/ablation results/ablation_iters
make anim               # video/irrt_clutter.mp4, video/irrt_wall.mp4
```

## Các bước

| Bước | Hiện gì | Nói gì |
|---|---|---|
| 1 | `video/irrt_clutter.mp4` | Ellipsoid co lại mỗi khi c_best giảm |
| 2 | Bổ đề tập informed | Bất đẳng thức tam giác: điểm ngoài PHS không cải thiện được lời giải |
| 3 | Công thức lấy mẫu trực tiếp | C từ SVD, L theo c_best, c_min |
| 4 | `phs_probability.pdf` | ζ_d/2^d giảm rất nhanh theo d: vì sao cần lấy mẫu trực tiếp |
| 5 | Hình ablation | direct vs rejection vs uniform theo d; ảnh hưởng của γ và tỉa cây |

## Nếu bị hỏi

- **Vì sao gap ở d = 4 lớn hơn d = 2?** Thể tích cần phủ tăng nhanh theo d, nên cùng số mẫu thì mật độ thấp hơn.
- **Vì sao không lấy mẫu loại bỏ cho đơn giản?** Tỉ lệ chấp nhận trong hộp bao là ζ_d/2^d: 78,5% ở d = 2 nhưng chỉ 0,25% ở d = 10.
- **Tỉa cây có làm mất lời giải tốt không?** Không. Đỉnh v chỉ bị bỏ khi ‖v − start‖ + ‖goal − v‖ > c_best và mọi con cháu của v cũng vậy. Vế trái là cận dưới của mọi đường qua v, nên v không thể nằm trên đường tốt hơn.
- **Vì sao không dùng cost(v) + ‖goal − v‖ > c_best cho gọn?** cost(v) là chi phí hiện tại trong cây, còn giảm được nhờ rewire. Dùng nó có thể bỏ nhầm đỉnh có ích (Gammell et al. 2018, mục V-B). Đường tốt nhất hiện có thì vẫn giữ.
- **Trước khi có lời giải thì lấy mẫu ở đâu?** Cả miền, giống hệt RRT\*. Chưa có c_best thì chưa có elip. Có test kiểm tra: cùng seed thì hai planner ra cùng lời giải đầu.

## Nếu có sự cố

| Triệu chứng | Xử lý |
|---|---|
| Không có ffmpeg nên không ra `.mp4` | Đổi đuôi `--out` thành `.gif` (chỉ cần Pillow): `python -m ipp.viz.animate --planner informed --problem clutter --out video/irrt_clutter.gif` |
| Hình ablation thiếu biến thể | `make check-results DIRS=results/ablation` để tìm cặp chưa đủ lần chạy |
