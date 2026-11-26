# Kịch bản thuyết trình (12–15 phút) + Demo (3–5 phút) + Chuẩn bị Q&A

> Số liệu lấy từ `results/tables/` (sinh bởi `scripts/09_analysis.py`). Nếu chạy lại thực nghiệm, cập nhật lại theo bảng mới.

## 1. Phân bổ thời gian theo slide (theo mục 19 của hướng dẫn)

Đồ án làm một mình: Phan Thanh Tú trình bày toàn bộ các phần dưới đây.

| Thời lượng | Slide | Nội dung cần nói |
|---|---|---|
| 1 phút | 1–3 | Cụm GPU đắt, job xếp hàng; 3 đặc điểm dữ liệu thật (đuôi dài, gang, giờ cao điểm); dữ liệu Alibaba PAI, SHA-256, tách tune/test theo thời gian |
| 2 phút | 4–5 | x = S_j hoặc π; f = chờ TB (≡ JCT TB); ràng buộc r_j, năng lực G, gang; vì sao Serial SGS luôn khả thi và không mất tối ưu |
| 2 phút | 6 | 4 baseline + RS, GA, SA, CP-SAT; tham số chính và lý do |
| 2 phút | 7 | 6 nguyên tắc so sánh công bằng: cùng instance/decoder/ngân sách, 20 seed, Wilcoxon + Holm, kiểm tra nghiệm độc lập |
| 3–4 phút | 8–15 | Kết quả chính → ổn định → hội tụ/CP-SAT → diễn giải nghiệm → robustness/tổng quát → ablation → mở rộng → trade-off |
| 1–2 phút | 16 | Bằng chứng → quyết định → hạn chế → hướng phát triển |
| 3–5 phút | 17 + demo | Chạy `demo/app.py` |

## 2. Kịch bản demo (phải thể hiện phần TỐI ƯU)

1. Mở app: `.\.venv\Scripts\streamlit.exe run demo\app.py` (đã mở sẵn trước giờ thuyết trình).
2. Chọn tập `test`, cửa sổ `test_V100_n100_d28` (G = 93 GPU). Giải thích: đây là 100 job thật nộp từ 9h sáng.
3. Chọn FIFO + backfill, SAF + backfill, Random Search, GA, SA; ngân sách 10,000 → **Chạy tối ưu**.
4. Đọc bảng: chờ TB FIFO ≈ 60 phút → SAF ≈ 27 phút → GA/SA ≈ 15–16 phút; cột "Khả thi" đều ✔ (kiểm tra độc lập).
5. Chỉ đường hội tụ: SA vượt GA sau vài trăm lần đánh giá; RS chững lại.
6. Hồ sơ GPU: đường chạm trần G trong giờ 2–6 → **ràng buộc năng lực active**.
7. Timeline: SAF đẩy nhóm job lớn xuống cuối (đoạn đỏ dài), GA cho chúng chạy ngay → giải thích vì sao nghiệm tốt.
8. Kéo thanh G xuống (ví dụ 70 GPU) → chạy lại → khoảng cách FIFO ↔ GA/SA tăng (ràng buộc chặt hơn).
9. (Tùy chọn) bật CP-SAT 10 s để so sánh: tốt gần bằng SA nhưng tốn hơn hàng chục lần thời gian.
10. Phương án dự phòng không giao diện: `.\.venv\Scripts\python.exe -X utf8 demo\quick_demo.py` (~10 s).

## 3. Câu hỏi giảng viên có thể hỏi (mục 34 của hướng dẫn) – gợi ý trả lời

**Vì sao chọn objective "chờ trung bình" mà không phải metric khác?**
JCT trung bình là KPI chuẩn của bộ lập lịch cụm DL (Tiresias, Gandiva). Vì JCT_j = W_j + p_j với p_j cố định, min chờ TB ≡ min JCT TB,
nhưng chờ TB phản ánh đúng phần bộ lập lịch điều khiển được. Công bằng (chờ max) được xét riêng bằng ε-constraint (Mục 4.12) thay vì gộp
trọng số tùy ý.

**Tại sao thuật toán này phù hợp hơn solver/gradient?**
Bài toán rời rạc, NP-khó, không có gradient. Solver chính xác (CP-SAT) có sẵn nhưng 60 s × 8 luồng vẫn không chứng minh được tối ưu ở
n = 100 và khi cùng thời gian thì kém GA/SA ~28%. Hoán vị + SGS cho không gian luôn khả thi, phù hợp láng giềng chèn/đổi chỗ.

**Nếu tăng budget gấp đôi?** (Bảng ngân sách, Hình F13b) 20k → 40k: SA/SAF 0.592 → 0.585, thời gian ×2. Lợi ích biên giảm dần.

**Kết quả có ổn định qua seed không? Std nói gì?** CV giữa seed: SA 2.6%, GA 3.8%; worst/best seed ≈ 1.08 (SA). Mọi lần chạy GA/SA đều tốt
hơn SAF (boxplot nằm dưới 1).

**Constraint nào active tại nghiệm?** Năng lực G trong đợt dồn job (GPU dùng = G, giờ 2–6 của cửa sổ d28); ràng buộc thời điểm đến
active với ~79% job (bắt đầu ngay khi đến). Ràng buộc công bằng W_j ≤ ε active khi ε nhỏ (CP-SAT báo không khả thi khi ε quá chặt).

**Test set được dùng ở bước nào?** Chỉ ở đánh giá cuối. Tham số GA/SA chọn trên tập tune (ngày 6–20) bằng `scripts/02_tune.py`;
tập test (ngày 21–67) không tham gia chọn tham số hay chọn phương pháp.

**Điểm yếu lớn nhất của thiết kế thực nghiệm?** Lập lịch offline (biết trước job đến trong cửa sổ) → lợi ích là cận trên của bản online;
G chuẩn hóa theo κ thay vì cấu hình cụm thật; pool đồng nhất, chưa đặt job theo máy.

**Nếu triển khai trên thiết bị chậm hơn?** Giảm ngân sách: 2,500 đánh giá (~70 ms) đã đạt SA/SAF ≈ 0.62; nếu rất chậm, dùng leo đồi
(tương đương SA) hoặc chỉ SAF + backfill.

**Phần nào của kết luận đã được dữ liệu chứng minh, phần nào là giả thuyết?**
Đã chứng minh (trong phạm vi dữ liệu/giả định): GA/SA tốt hơn luật trên 10/10 cửa sổ test, giữ trên T4/P100, mọi κ, có ý nghĩa thống kê.
Còn là giả thuyết: hiệu quả khi chạy online theo cửa sổ trượt, khi có ràng buộc đặt máy, và với mô hình dự báo thời lượng thật.

**Vì sao Random Search đã vượt SAF?** Vì bộ giải mã SGS (backfilling bảo thủ) biến mọi hoán vị thành lịch "chặt"; nhiều hoán vị ngẫu
nhiên tốt hơn thứ tự cố định của SAF. GA/SA còn tốt hơn RS ~18–20% nhờ tìm kiếm có định hướng.

**Vì sao bỏ lai ghép OX mà GA không kém đi?** Ablation: OX phá các khối thứ tự tốt; tiến bộ chủ yếu từ đột biến chèn/đổi chỗ + chọn
lọc + elitism. Tương tự, SA không cần ủ nhiệt (leo đồi ≈ SA) → cảnh quan tìm kiếm khá "hiền".
