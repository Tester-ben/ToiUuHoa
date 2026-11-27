# Data – Alibaba PAI GPU Cluster Trace v2020

Nguồn, schema, quyền sử dụng, tiền xử lý và cách lấy dữ liệu của bài tập lớn. Repository **không** chứa dữ liệu gốc
(~95 MB nén, ~340 MB giải nén); chỉ chứa dữ liệu đã xử lý trong `processed/` và script để tải lại, kiểm tra, xử lý.

**Cách lấy dữ liệu:** `python scripts/00_download_data.py` (tải từ link chính thức + kiểm tra SHA-256) rồi
`python scripts/01_prepare_data.py` (giải nén, làm sạch, sinh 40 instance). Kiểm chứng: `python scripts/11_verify_data.py`.

| Mục | Nội dung |
|---|---|
| Tên | `cluster-trace-gpu-v2020` (Alibaba Platform for AI – PAI) |
| Nguồn | https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2020 |
| File tải | `pai_job_table.tar.gz` (62 MB), `pai_task_table.tar.gz` (35.5 MB) + 2 file `.header` |
| Link tải trực tiếp | `https://aliopentrace.oss-cn-beijing.aliyuncs.com/v2020GPUTraces/<tên file>` |
| Phiên bản / kiểm tra | SHA-256 khớp 100% với giá trị công bố trong README chính thức (xem `scripts/00_download_data.py`) |
| Mô tả | Log thật của cụm sản xuất > 6,500 GPU (~1,800 máy) của Alibaba PAI; job huấn luyện + suy luận ML |
| Thời gian thu thập | Tháng 7–8/2020 (68 ngày có job trong dữ liệu sạch) |
| Loại dữ liệu | Dữ liệu vận hành thật của một hệ thống sản xuất, được công bố công khai kèm bài báo (benchmark có trích dẫn) |
| Bài báo | Q. Weng et al., "MLaaS in the Wild: Workload Analysis and Scheduling in Large-Scale Heterogeneous GPU Clusters", USENIX NSDI 2022 |
| Quyền riêng tư | Tên job/user đã được Alibaba băm (desensitized); thời gian bị trừ một hằng số nhưng giữ nguyên giờ-trong-ngày (UTC+8) |
| Giấy phép / quyền dùng | Công bố công khai cho nghiên cứu, yêu cầu trích dẫn bài báo NSDI'22 (README của repo alibaba/clusterdata) |
| Dữ liệu cá nhân | Không có: chỉ dùng mã băm của job/user (8–12 ký tự đầu), số GPU, thời điểm và thời lượng |

## Schema dùng trong bài làm

| Bảng | Cột dùng | Ý nghĩa (theo README chính thức) |
|---|---|---|
| `pai_job_table` | `job_name`, `user`, `status`, `start_time` | Tên job (băm), người dùng (băm), trạng thái, **thời điểm nộp job** (giây) |
| `pai_task_table` | `job_name`, `inst_num`, `status`, `start_time`, `end_time`, `plan_gpu`, `gpu_type` | Số instance, trạng thái, **thời điểm task bắt đầu/kết thúc chạy**, GPU yêu cầu mỗi instance (% – 100 = 1 GPU), loại GPU |

File đã xử lý: `processed/jobs_clean.csv.gz` (cột `job_id, user, gpu_type, submit, t_start, t_end, duration_s, gpu_pct,
n_tasks, local_day, local_hour`) và `processed/instances/*.csv` (cột `job_id, r, p, g, user`).

## Tiền xử lý (`scripts/01_prepare_data.py`)

1. Đọc `pai_task_table` (1,261,050 task) và `pai_job_table` (1,055,501 job); cột lấy từ file `.header`.
2. Gộp task → job: `g_j = Σ inst_num × plan_gpu` (đơn vị % GPU, 100 = 1 GPU),
   `p_j = max(task.end_time) − min(task.start_time)` (giây), `r_j = job.start_time` (thời điểm nộp).
3. Lọc: job `Terminated` (hoàn thành) **và** mọi task `Terminated`; `g_j > 0`; thời gian hợp lệ; chỉ 1 loại GPU.
   Còn **713,721 job** (xem `data/processed/data_summary.json`, mục `funnel`).
4. Sinh instance: chọn ngẫu nhiên (seed 2026) các ngày, lấy `n` job đầu tiên của 1 pool GPU nộp từ 09:00 (UTC+8);
   bỏ job > 64 GPU; đổi gốc thời gian về đầu cửa sổ.
   Năng lực cụm `G = max(max_j g_j, ⌈κ · U_peak⌉)` với `U_peak` = nhu cầu GPU đỉnh nếu mọi job chạy ngay khi đến, κ = 0.5.
5. Tách theo thời gian (tránh rò rỉ): **tune** = ngày 6–20 (chỉnh tham số và chọn phương pháp), **test** = ngày 21–67
   (chỉ dùng để xác nhận kết quả cuối).

## Kiểm chứng (dữ liệu có thật và được xử lý đúng)

- `scripts/00_download_data.py` tải từ link chính thức và dừng nếu SHA-256 không khớp giá trị công bố trong README của
  Alibaba (`pai_job_table.tar.gz`: `5aad7f7c…`, `pai_task_table.tar.gz`: `cd1d6dc3…`).
- Chạy lại `scripts/01_prepare_data.py` từ dữ liệu gốc cho kết quả **giống hệt**: cùng 713,721 job sạch, 40 file
  instance và manifest trùng từng byte (đã thử trên máy thứ hai, Linux, 11/2026).
- `scripts/11_verify_data.py` kiểm chứng **độc lập** (không dùng lại code của bước 01): đọc thẳng hai bảng gốc và đối
  chiếu từng job của 40 instance (4,825 job): r_j, p_j, g_j, trạng thái Terminated, loại GPU, cửa sổ từ 09:00 UTC+8.
  Kết quả: 0 sai lệch, 0 tiền tố job_id bị trùng.
- Cách hiểu cột khớp README chính thức: `job.start_time` = thời điểm **nộp**; `task.start_time` = thời điểm task **bắt
  đầu chạy**; `plan_gpu` tính theo % GPU; thời gian giữ nguyên giờ-trong-ngày theo UTC+8.

**Giả định mô hình cần nêu rõ khi bảo vệ** (không phải lỗi dữ liệu): năng lực G là giá trị đặt ra (κ · U_peak) chứ
không phải cấu hình cụm thật; cụm được coi là trống lúc bắt đầu cửa sổ; GPU lẻ (ví dụ 50%) được coi như chia được liên
tục; p_j là thời lượng chạy thật quan sát được trong trace.

## File sinh ra

| File | Nội dung |
|---|---|
| `data/processed/jobs_clean.csv.gz` | 713,721 job sạch (job_id rút gọn, gpu_type, submit, duration_s, gpu_pct, …) |
| `data/processed/instances/*.csv` | 40 instance (cột `job_id, r, p, g, user`) |
| `data/processed/instances_manifest.csv` | Siêu dữ liệu từng instance (split, ngày, n, G, U_peak, …) |
| `data/processed/data_summary.json` | Thống kê lọc dữ liệu + checksum |

`data/raw/` (≈ 340 MB sau giải nén) không cần nộp kèm; chạy lại `scripts/00_download_data.py` để tải.
