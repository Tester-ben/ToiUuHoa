# Tối ưu hóa lập lịch job huấn luyện AI trên cụm GPU dùng chung

Đồ án môn **Nhập môn Tối ưu hóa** (Khoa CNTT – Trường Đại học Văn Lang).
Problem → Formulation → Algorithm → Experiment → Evidence → Decision, trên **dữ liệu thật Alibaba PAI GPU Cluster Trace 2020**.

## 1. Bài toán (tóm tắt)

| | |
|---|---|
| **Biến quyết định x** | thời điểm bắt đầu `S_j` của mỗi job (CP-SAT) – hoặc hoán vị ưu tiên `π`, giải mã `S = SGS(π)` (GA, SA, RS) |
| **Mục tiêu f(x)** | `min W̄ = (1/n) Σ (S_j − r_j)` – thời gian chờ trung bình (≡ min JCT trung bình) |
| **Ràng buộc** | `S_j ≥ r_j`; tổng GPU đang dùng ≤ `G` tại mọi thời điểm; job chạy liền mạch trên đủ `g_j` GPU (gang, không ngắt) |
| **Trade-off** | chờ trung bình ↔ chờ lớn nhất (ε-constraint `W_j ≤ ε`); chất lượng ↔ thời gian tính |
| **Phương pháp** | Baseline: FIFO, FIFO+backfill, SJF+backfill, SAF+backfill · Tối ưu: Random Search, GA, Simulated Annealing, CP-SAT (OR-Tools) |

## 2. Kết quả chính (10 cửa sổ test, n = 100 job, 20 seed)

Xem `results/tables/T03_main_results.csv` và báo cáo. Số liệu được tạo tự động bởi `scripts/09_analysis.py`.

<!-- RESULTS_TABLE -->
| Phương pháp | Chờ TB (phút) | Chờ / SAF | So với FIFO+backfill | CV giữa seed | Runtime (s) |
|---|---|---|---|---|---|
| FIFO (không backfill) | 146.5 | 8.965 | -649.8% | – | 0.00 |
| FIFO + backfill | 45.3 | 1.947 | +0.0% | – | 0.00 |
| SJF + backfill | 38.0 | 1.668 | -10.9% | – | 0.00 |
| SAF + backfill | 22.5 | 1.000 | +30.8% | – | 0.00 |
| Random Search | 16.8 | 0.730 | +48.8% | 3.1% | 0.72 |
| **GA** | 13.1 | 0.604 | +56.2% | 3.8% | 0.69 |
| **SA** | 12.7 | 0.592 | +57.0% | 2.6% | 0.52 |
| CP-SAT (cùng thời gian) | 20.4 | 0.855 | +41.0% | – | 0.69 |
| CP-SAT (60 s) | 12.6 | 0.580 | +57.6% | – | 60.43 |

SA/GA giảm thời gian chờ **40.8% / 39.6%** so với luật tốt nhất SAF+backfill (Wilcoxon + Holm p = 0.018, thắng 10/10 instance), mọi lịch đều khả thi. CP-SAT 60 s × 8 luồng chỉ nhỉnh hơn SA (0.6%, có ý nghĩa thống kê nhưng rất nhỏ); khi cho cùng thời gian, CP-SAT kém GA/SA rõ rệt.
<!-- /RESULTS_TABLE -->

## 3. Đối chiếu sản phẩm phải nộp (mục 12 của hướng dẫn)

| Sản phẩm yêu cầu | File trong dự án |
|---|---|
| 01 báo cáo PDF/Word (5 chương + phụ lục + tài liệu tham khảo) | `report/BaoCao_DoAn_ToiUuHoa_LapLichGPU.docx` và `.pdf` |
| Source code chạy được + README | `src/`, `scripts/`, `README.md`, `requirements.txt`, `run_all.ps1` |
| Dữ liệu / link dữ liệu (nguồn, phiên bản, preprocessing) | `data/DATA_CARD.md`, `data/processed/`, `scripts/00–01` |
| File kết quả CSV/JSON/log từng run | `results/runs/*.csv`, `results/convergence/`, `results/logs/`, `results/summary.json` |
| Slide 12–18 trang | `slides/Slide_DoAn_ToiUuHoa_LapLichGPU.pptx` và `.pdf` (17 slide, có speaker notes) |
| Demo 3–5 phút thể hiện phần tối ưu | `demo/app.py` (Streamlit), `demo/quick_demo.py` (dự phòng offline) |
| Phân công + minh chứng (đồ án làm 1 mình) | `docs/PhanCong_Nhom.md`, Phụ lục A của báo cáo; kịch bản thuyết trình & Q&A: `docs/KichBan_ThuyetTrinh_va_QA.md` |

> **Sinh viên thực hiện:** Phan Thanh Tú – MSSV 2474802010419 – LHP 261_71ITAI51403_0102 – GVHD Nguyễn Thị Diễm Anh
> (đã điền ở bìa báo cáo, slide 1, Phụ lục A và `docs/PhanCong_Nhom.md`). Bìa báo cáo dùng khung bìa mẫu
> (viền hoa văn + logo Văn Lang trong `report/assets/`); muốn sửa chữ trên bìa thì sửa biến `cover` trong
> `report/build_report.py` rồi sinh lại báo cáo theo mục 6.

## 4. Cấu trúc thư mục

```
Toi_Uu_hoa/
├── README.md, requirements.txt, run_all.ps1
├── configs/            data.json (sinh instance), experiments.json (ngân sách, seed…), tuned.json (tham số GA/SA đã chỉnh)
├── data/
│   ├── DATA_CARD.md    nguồn, phiên bản, checksum, tiền xử lý
│   ├── raw/            file tải về (không cần nộp; tải lại bằng scripts/00)
│   └── processed/      jobs_clean.csv.gz, instances/*.csv (40 instance), instances_manifest.csv
├── src/gpusched/       core.py (Serial SGS – Numba, toán tử GA/SA, kiểm tra ràng buộc), algorithms.py (luật, RS, GA, SA, CP-SAT),
│                       experiment.py (chạy song song + đánh giá lại), instance.py, viz.py, utils.py
├── scripts/            00_download_data → 01_prepare_data → 02_tune → 03_main → 04_scalability → 05_generalization
│                       → 06_robustness → 07_ablation_budget → 08_tradeoff → 09_analysis → 10_timing
├── results/
│   ├── runs/           mỗi dòng = 1 lần chạy (chỉ số, runtime, khả thi, cấu hình, seed)
│   ├── convergence/    đường hội tụ best-so-far (mỗi 100 lần đánh giá), tiến trình CP-SAT
│   ├── tables/         bảng dùng trong báo cáo (T01…T11)
│   ├── figures/        hình F00…F14
│   └── logs/           log từng bước + environment.json
├── demo/               app.py (Streamlit), quick_demo.py (dòng lệnh, offline)
├── report/             BaoCao_DoAn_ToiUuHoa_LapLichGPU.docx/.pdf + script sinh báo cáo; assets/ = khung bìa + logo
├── slides/             Slide_DoAn_ToiUuHoa_LapLichGPU.pptx/.pdf + script sinh slide
└── docs/PhanCong_Nhom.md   bảng phân công + câu hỏi tự kiểm tra trước khi bảo vệ
```

## 5. Cài đặt

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 6. Chạy lại

Toàn bộ pipeline (~1 giờ trên CPU 6 lõi; tải ~95 MB dữ liệu):

```powershell
powershell -ExecutionPolicy Bypass -File run_all.ps1
```

Từng bước (ví dụ):

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts\00_download_data.py
.\.venv\Scripts\python.exe -X utf8 scripts\01_prepare_data.py
.\.venv\Scripts\python.exe -X utf8 scripts\03_main.py meta
.\.venv\Scripts\python.exe -X utf8 scripts\09_analysis.py
```

**Sau mỗi lần chạy lại thực nghiệm** (ví dụ sau `run_all.ps1`), phải sinh lại báo cáo và slide để số liệu khớp log
(cần Node.js; Word/PowerPoint để xuất PDF). Chạy lần lượt:

```powershell
.\.venv\Scripts\python.exe -X utf8 report\build_report.py
```

```powershell
node report\build_docx.js
```

```powershell
powershell -ExecutionPolicy Bypass -File report\docx_to_pdf.ps1 report\BaoCao_DoAn_ToiUuHoa_LapLichGPU.docx
```

```powershell
node slides\build_slides.js
```

```powershell
powershell -ExecutionPolicy Bypass -File slides\pptx_to_pdf.ps1 slides\Slide_DoAn_ToiUuHoa_LapLichGPU.pptx
```

(`report/` và `slides/` cần `npm install` một lần: `cd report; npm install docx@9` và `cd slides; npm install pptxgenjs`.
Lưu ý: các lệnh này ghi đè file .docx/.pptx – nếu đã sửa tay (điền tên, MSSV…) thì phải điền lại.)

## 7. Demo (3–5 phút, không cần Internet)

```powershell
.\.venv\Scripts\streamlit.exe run demo\app.py
```

Chọn cửa sổ dữ liệu thật và năng lực `G` → chọn phương pháp → **Chạy tối ưu** → xem bảng chỉ số (có kiểm tra khả thi),
đường hội tụ, hồ sơ dùng GPU (ràng buộc năng lực active) và timeline từng job.
Phương án dự phòng (dòng lệnh, ~10 giây):

```powershell
.\.venv\Scripts\python.exe -X utf8 demo\quick_demo.py
```

## 8. Tính công bằng & tái lập

- Tham số GA/SA chỉ chọn trên tập **tune** (ngày 6–20); tập **test** (ngày 21–67) chỉ dùng để đánh giá cuối.
- Cùng bộ giải mã Serial SGS, cùng ngân sách 20,000 lần đánh giá, cùng máy; 20 seed (kết quả chính), 10 seed (thí nghiệm phụ).
- Mọi lịch được kiểm tra bằng hàm `check_feasibility` độc lập với bộ giải mã (vi phạm = 0 ở mọi lần chạy).
- Seed cố định ở mọi bước (`numpy.random.default_rng(seed)`); môi trường ghi ở `results/logs/environment.json`.

## 9. Dữ liệu

Alibaba PAI GPU Cluster Trace v2020 – https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2020
(Q. Weng et al., *MLaaS in the Wild*, USENIX NSDI 2022). Chi tiết: `data/DATA_CARD.md`.
