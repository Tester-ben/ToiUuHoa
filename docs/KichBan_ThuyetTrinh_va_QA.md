# Kịch bản bảo vệ: 8 slide (~8 phút) + demo (5–7 phút) + chuẩn bị Q&A

> Số liệu lấy từ `results/tables/` (sinh bởi `scripts/09_analysis.py`). Nếu chạy lại thực nghiệm, cập nhật theo bảng mới.
> Link repo nêu ở slide 1 và slide 8.

## 1. Phân bổ thời gian theo slide

| Thời lượng | Slide | Nội dung cần nói |
|---|---|---|
| 0.5 phút | 1 | Đề tài, link GitHub (release v1.0) |
| 1 phút | 2 | Cụm GPU nghẽn; 3 đặc điểm dữ liệu thật (đuôi dài, gang, giờ cao điểm); Alibaba PAI 2020, SHA-256, kiểm chứng độc lập; tách tune/test theo thời gian |
| 1 phút | 3 | x = S_j (hoán vị π + SGS); f = chờ TB (≡ JCT TB); g(x) ≤ 0: r_j − S_j ≤ 0, năng lực G tại mọi t, gang; trade-off; vì sao SGS không mất tối ưu |
| 1 phút | 4 | 7 luật (có luật online sát thực tế) + luật tốt nhất từng cửa sổ; SA chính, GA, RS, CP-SAT; protocol: chọn phương pháp trên tune, test chỉ xác nhận; 20,000 đánh giá, 20 seed, Wilcoxon + Holm |
| 1.5 phút | 5 | SA −29.8% so với SAF online, thắng 10/10 (p = 0.027); −40.8% so với SAF + backfill; 0.5 s/lần, 100% khả thi |
| 1.5 phút | 6 | Hội tụ (SA vượt GA sau ~200 đánh giá), CP-SAT chỉ tốt hơn 0.6% với ~1,000× CPU; trade-off: tối ưu theo thứ tự |
| 1 phút | 7 | Khi nào không nên dùng: σ = 1 (SAF online tốt hơn), κ = 0.9; tổng quát hóa T4/P100; hạn chế offline |
| 1 phút | 8 | Quyết định theo kịch bản → chuyển sang demo |
| 5–7 phút | demo | `streamlit run demo/app.py` |

## 2. Kịch bản demo (phải thể hiện phần TỐI ƯU)

1. Mở app trước giờ bảo vệ: `.venv/bin/streamlit run demo/app.py` (Windows: `.venv\Scripts\streamlit.exe run demo\app.py`).
2. Chọn tập `test`, cửa sổ `test_V100_n100_d28` (G = 93 GPU): 100 job thật nộp từ 9h sáng.
3. Giữ mặc định FIFO + backfill, SAF + backfill, SAF online, Random Search, GA, SA; ngân sách 10,000 → **Chạy tối ưu**.
4. Đọc bảng: FIFO ≈ 60 phút, SAF + backfill ≈ 27 phút, SAF online ≈ 36 phút (ở cửa sổ này SAF online kém hơn – không luật
   nào luôn thắng), GA/SA ≈ 15–16 phút; cột "Khả thi" đều ✔ (bộ kiểm tra độc lập với bộ giải mã).
5. Đường hội tụ: SA vượt GA sau vài trăm lần đánh giá; RS chững lại.
6. Hồ sơ GPU: đường chạm trần G trong giờ 2–6 → **ràng buộc năng lực active**.
7. Timeline: SAF đẩy nhóm job lớn xuống cuối (đoạn đỏ dài), GA/SA cho chúng chạy ngay → vì sao nghiệm tốt hơn.
8. Kéo thanh G xuống (ví dụ 70 GPU) → chạy lại → khoảng cách giữa luật và SA tăng (ràng buộc chặt hơn).
9. (Tùy chọn) bật CP-SAT 10 s: tốt gần bằng SA nhưng tốn hơn hàng chục lần thời gian.
10. Phương án dự phòng không giao diện: `.venv/bin/python demo/quick_demo.py` (~10 s) hoặc notebook `notebooks/walkthrough.ipynb`.

## 3. Câu hỏi giảng viên có thể hỏi – gợi ý trả lời

**Biến quyết định, mục tiêu, ràng buộc là gì?** x = thời điểm bắt đầu S_j (tìm kiếm qua hoán vị π, giải mã S = SGS(π));
f = (1/n) Σ (S_j − r_j); ràng buộc r_j − S_j ≤ 0, Σ_{đang chạy} g_j − G ≤ 0 tại mọi t, job chạy liền mạch đủ g_j GPU.

**Vì sao chọn objective "chờ trung bình"?** JCT trung bình là KPI chuẩn của bộ lập lịch cụm học sâu (Tiresias, Gandiva);
JCT_j = W_j + p_j với p_j cố định nên min chờ TB ≡ min JCT TB, nhưng chờ là phần bộ lập lịch điều khiển được. Công bằng (chờ
lớn nhất) được xét riêng bằng ε-constraint thay vì gộp trọng số tùy ý.

**Vì sao Serial SGS không làm mất nghiệm tối ưu?** SGS sinh đúng tập lịch active; với mục tiêu chính quy (không giảm theo
thời điểm hoàn thành) luôn có một nghiệm tối ưu trong tập này. Kiểm thử: vét cạn mọi hoán vị qua SGS cho đúng tối ưu
CP-SAT trên 60 instance nhỏ (`tests/test_correctness.py`).

**Test set được dùng ở bước nào? Có dùng test để chọn phương pháp không?** Không. Tham số GA/SA chọn trên tập tune
(`scripts/02_tune.py`), phương pháp cũng được chọn trên tập tune (`scripts/02b_select_on_tune.py`: SA tốt nhất, 0.62 × SAF
online, thắng luật tốt nhất 5/5). Tập test chỉ dùng một lần để xác nhận.

**Baseline có đủ mạnh không? SAF + backfill có "biết trước" job tương lai không?** Các luật "+ backfill" xếp cả cửa sổ qua
SGS nên có giữ chỗ cho job chưa đến. Vì vậy có thêm 3 luật **online** (chỉ xếp job đã đến, chạy ngay job vừa GPU trống) và
"luật tốt nhất từng cửa sổ" chọn sau. So với baseline mạnh nhất: SA giảm 29.8% so với SAF online, 27.9% so với luật tốt nhất
từng cửa sổ, thắng 10/10. Con số 40.8% chỉ đúng khi so với SAF + backfill. Vì SA biết trước job đến trong cửa sổ, ~30% là
cận trên của lợi ích khi chạy online.

**Kết quả có ổn định qua seed không?** CV giữa seed: SA 2.6%, GA 3.8%; worst/best seed ≈ 1.08 (SA); mọi lần chạy GA/SA đều
tốt hơn SAF + backfill (boxplot, Phụ lục E).

**Constraint nào active tại nghiệm?** Năng lực G trong đợt dồn job (GPU dùng = G, giờ 2–6 của cửa sổ d28); ràng buộc thời
điểm đến active với 79/100 job (bắt đầu ngay khi đến). Ràng buộc công bằng W_j ≤ ε active khi ε gần chờ-max tối thiểu.

**Tại sao không chỉ dùng solver?** CP-SAT 60 s × 8 luồng chỉ tốt hơn SA 0.6% với ~1,000× CPU, không chứng minh được tối ưu
ở n = 100; khi cùng thời gian thì kém GA 28%. CP-SAT 300 s chứng minh tối ưu 2/6 cửa sổ nhỏ – SA tìm đúng tối ưu ở 100% seed.

**Nếu tăng budget gấp đôi?** 20k → 40k: SA/SAF 0.592 → 0.585, thời gian ×2: lợi ích biên giảm dần. 2,500 đánh giá (~70 ms) đã
đạt 0.62.

**Nếu dự báo thời lượng sai?** Lợi ích giảm dần; ở σ = 1 (lệch ~2.7 lần) SAF online (0.90) tốt hơn SA (0.95), GA hòa vốn từ
σ = 0.6. Kết luận: chỉ dùng bộ tối ưu khi có dự báo thời lượng đủ tốt; nếu không, dùng SAF online.

**Vì sao bỏ lai ghép OX mà GA không kém đi? Vì sao leo đồi ≈ SA?** OX phá các khối thứ tự tốt; tiến bộ chủ yếu từ đột biến
chèn/đổi chỗ + chọn lọc + elitism. Cảnh quan tìm kiếm qua SGS khá "hiền" nên ủ nhiệt ít tác dụng.

**Điểm yếu lớn nhất của thiết kế thực nghiệm?** Offline (biết trước job đến) → lợi ích là cận trên; thí nghiệm sai số lạc
quan cho GA/SA; G chuẩn hóa theo κ; cụm trống lúc 9h; GPU lẻ coi như chia liên tục; chưa đặt job theo máy.

**Phần nào đã được chứng minh, phần nào còn là giả thuyết?** Đã chứng minh (trong phạm vi dữ liệu/giả định offline): SA tốt
hơn cả 7 luật trên 10/10 cửa sổ test, giữ trên T4/P100, chờ TB thấp nhất ở mọi κ, có ý nghĩa thống kê; giới hạn ở σ = 1.
Còn là giả thuyết: hiệu quả khi chạy online theo cửa sổ trượt, khi có ràng buộc đặt máy, với mô hình dự báo thật.

**Có dùng AI hỗ trợ không?** Có – mục "AI assistance" trong README và Phụ lục F của báo cáo ghi rõ công cụ và cách kiểm chứng.
Sinh viên phải tự giải thích được mọi đoạn code, công thức, hình và quyết định.

## 4. Tự kiểm tra trước buổi bảo vệ

1. Giải thích được từng file trong `src/gpusched/` và vai trò của từng script `scripts/00–11`.
2. Viết lại được (2.1)–(2.5) và giải thích vì sao min chờ TB ≡ min JCT TB.
3. Giải thích Serial SGS, luật online, vì sao baseline online mạnh hơn baseline qua SGS ở đa số cửa sổ.
4. Đọc được Bảng 5.1 (chọn trên tune), Bảng 5.2 (xác nhận trên test), Hình 5.2 (hội tụ), Hình 5.3 (trade-off).
5. Trình bày được bảng quyết định theo kịch bản (Bảng 7.1) và các hạn chế.
6. Chạy được demo và notebook trên máy của mình trước buổi bảo vệ.
