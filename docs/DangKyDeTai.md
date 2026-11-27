# Phiếu đăng ký đề tài – Bài tập lớn cá nhân Nhập môn Tối ưu hóa

Theo mẫu "Đăng ký đề – 01 trang" (Hướng dẫn phạm vi đề, mục 9). Hướng đề: **G. Scheduling** (kết hợp H. multi-objective
cho phần trade-off).

| Mục | Nội dung |
|---|---|
| Tên đề tài | Tối ưu hóa lập lịch job huấn luyện AI trên cụm GPU dùng chung |
| Bối cảnh / vấn đề | Cụm GPU dùng chung bị nghẽn vào giờ cao điểm; thứ tự phục vụ quyết định thời gian chờ (JCT) của người dùng. FIFO gây chặn đầu hàng, các luật SJF/SAF chỉ xếp hạng từng job riêng lẻ. |
| Dataset / nguồn | Alibaba PAI GPU Cluster Trace v2020 (https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2020), công bố kèm bài báo Weng et al., USENIX NSDI 2022. Loại: dữ liệu vận hành thật của hệ thống sản xuất, công bố công khai (benchmark có trích dẫn). Quyền: dùng cho nghiên cứu, cần trích dẫn; tên job/user đã băm. Public trên GitHub: chỉ dữ liệu đã xử lý (~15 MB) + script tải lại dữ liệu gốc có kiểm tra SHA-256. |
| Decision variables x | Thời điểm bắt đầu S_j của mỗi job trong một cửa sổ n job (mã hóa bằng hoán vị ưu tiên π, giải mã S = SGS(π)) |
| Objective f(x) | min thời gian chờ trung bình (1/n) Σ (S_j − r_j) – tương đương min JCT trung bình |
| Constraints / trade-off | r_j − S_j ≤ 0; tổng GPU đang dùng − G ≤ 0 tại mọi thời điểm; job chạy liền mạch trên đủ g_j GPU. Trade-off: chờ trung bình ↔ chờ lớn nhất (ε-constraint W_j − ε ≤ 0); chất lượng ↔ thời gian tính. |
| Baseline | FIFO, FIFO/SJF/SAF + backfill, FIFO/SJF/SAF online (chỉ xếp job đã đến); Random Search |
| Phương pháp tối ưu chính | Simulated Annealing trên hoán vị + Serial SGS; so sánh với GA; CP-SAT (OR-Tools) làm chuẩn đối chiếu và để vẽ mặt trade-off |
| Metric | Chờ trung bình (phút), tỉ lệ so với baseline, chờ lớn nhất, runtime, độ ổn định qua seed (CV), khả thi |
| Budget / điều kiện dừng | 20,000 lần đánh giá hàm mục tiêu cho mọi metaheuristic; ≥ 10 seed (20 seed ở tập test); CP-SAT 60 s × 8 luồng và "cùng thời gian" |
| Sản phẩm dự kiến tuần 5 | Repo public + README + báo cáo 8–12 trang + 5–8 slide + demo Streamlit + release v1.0 |
| GitHub repository dự kiến | `gpu-job-scheduling-optimization` (public); README theo khung Problem → Formulation → Method → Results → How to run → Limitations; dữ liệu được phép công khai |

**Phạm vi (xanh – vàng – đỏ):** một bài toán, một dataset, một baseline mạnh + một phương pháp chính (SA), ngân sách
cố định, chạy trong vài phút đến vài giờ → **xanh**. Cửa sổ chính n = 100 job lớn hơn mức gợi ý 10–40 job của hướng G vì
dữ liệu thật có nhiều job mỗi giờ; chi phí vẫn dưới 1 giây mỗi lần chạy. Các thí nghiệm mở rộng (n = 25–400, pool T4/P100,
robustness, ablation) chỉ là phần phụ, đặt trong phụ lục.
