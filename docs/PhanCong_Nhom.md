# Phân công công việc (đồ án thực hiện một mình)

| | |
|---|---|
| Sinh viên thực hiện | **Phan Thanh Tú** – MSSV 2474802010419 |
| Lớp học phần | 261_71ITAI51403_0102 |
| Giảng viên hướng dẫn | Nguyễn Thị Diễm Anh |

Hướng dẫn đồ án khuyến nghị nhóm 2–3 sinh viên; đồ án này do **một sinh viên** đảm nhận toàn bộ pipeline,
nên mọi câu hỏi chéo khi bảo vệ (objective, dữ liệu, thuật toán, metric, kết quả, giới hạn) đều do sinh viên trả lời.

| Phần việc | Nội dung | File/minh chứng chính |
|---|---|---|
| Mô hình hóa, dữ liệu | Phát biểu x, f(x), ràng buộc; tải, kiểm tra SHA-256 và làm sạch trace; baseline | `scripts/00–01`, `data/DATA_CARD.md`, `src/gpusched/core.py` (SGS, kiểm tra ràng buộc), Chương 1–2 |
| Thuật toán | GA/SA/RS + CP-SAT, cài đặt và tối ưu tốc độ (Numba) | `src/gpusched/algorithms.py`, `scripts/02_tune.py`, Chương 3 |
| Thực nghiệm, phân tích | Thiết kế thực nghiệm, thống kê, trực quan hóa | `scripts/03–10`, `results/`, Chương 4–5 |
| Báo cáo, slide, demo | Báo cáo, slide thuyết trình, demo Streamlit, chuẩn bị Q&A | `report/`, `slides/`, `demo/app.py` |

## Nhật ký tiến độ (tự điền ngày thực hiện)

| Mốc (theo hướng dẫn) | Sản phẩm | Ngày |
|---|---|---|
| Sau Chương/Lab 2–3 | Đăng ký đề tài sơ bộ | |
| Sau Chương 3 | Problem statement + formulation (Chương 1 báo cáo) | |
| Sau Chương 4 | Baseline FIFO/SJF/SAF + kế hoạch GA/SA/CP-SAT | |
| Sau Chương 5 | Prototype chạy được (`demo/quick_demo.py`) | |
| Sau Chương 6 | Thiết kế thực nghiệm + tuning (`02_tune.py`) | |
| Trước tuần cuối | Kết quả chính + bảng/hình + discussion | |
| Cuối học phần | Report + slide + source + demo | |

## Câu hỏi tự kiểm tra trước buổi bảo vệ (giảng viên có thể hỏi bất kỳ phần nào)

1. Biến quyết định là gì? Vì sao mã hóa bằng hoán vị mà không tối ưu trực tiếp S_j?
2. Vì sao min thời gian chờ TB tương đương min JCT TB?
3. Ràng buộc nào active tại nghiệm? (năng lực G trong các đợt dồn job; r_j với các job bắt đầu ngay)
4. Vì sao Serial SGS không làm mất nghiệm tối ưu? (tập lịch active chứa nghiệm tối ưu với mục tiêu chính quy)
5. Test set được dùng ở bước nào? (chỉ ở bước đánh giá cuối; tham số chọn trên tập tune ngày 6–20)
6. Kết quả có ổn định qua seed không? Std/CV nói gì?
7. Nếu tăng gấp đôi budget thì sao? (xem Bảng ngân sách / Hình F13)
8. Nếu thời lượng job dự báo sai thì sao? (xem robustness σ)
9. Phần nào của kết luận đã được dữ liệu chứng minh, phần nào còn là giả thuyết (lập lịch online, cụm nhiều node)?
