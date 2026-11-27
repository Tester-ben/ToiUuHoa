# Kế hoạch 5 tuần và nhật ký tiến độ

Theo "Tiến độ bắt buộc trong 05 tuần" của đề bài. Cột **Sản phẩm trong repo** chỉ đến file minh chứng; cột **Ngày /
commit** sinh viên tự ghi đúng với thực tế (ngày hoàn thành và mã commit tương ứng, xem `git log --oneline`).

| Tuần | Công việc chính | Checkpoint theo đề | Sản phẩm trong repo | Ngày / commit |
|---|---|---|---|---|
| 1 | Chọn đề, dữ liệu; problem statement; x, f(x), ràng buộc/trade-off; metric, baseline; tạo repo | Repo public + README khung + 1–2 trang formulation + sơ đồ pipeline + kế hoạch 5 tuần | `docs/DangKyDeTai.md`, `README.md` (Problem, Optimization Formulation), `results/figures/F00_pipeline.png`, file này | |
| 2 | Tiền xử lý + baseline; môi trường tái lập; commit theo mốc | Notebook v1 + bảng baseline + requirements + commit tuần 1–2 | `scripts/00–01`, `data/README.md`, `src/gpusched/core.py` (SGS, kiểm tra ràng buộc), luật điều phối trong `algorithms.py`, `requirements.txt` | |
| 3 | Cài phương pháp tối ưu chính; logging; kiểm tra nghiệm; chạy thử | Source + run history + ≥ 1 convergence plot + cập nhật README | `algorithms.py` (SA, GA, RS, CP-SAT), `experiment.py` (log mỗi lần chạy), `scripts/02_tune.py`, `02b_select_on_tune.py`, `tests/` | |
| 4 | Thực nghiệm chính; sensitivity/ablation; runtime/ổn định; bảng và hình; làm sạch repo | CSV/JSON log + bảng kết quả + ≥ 2 hình + `results/figures` + README Key Results | `scripts/03–10`, `results/runs/*.csv`, `results/tables/`, `results/figures/`, `notebooks/walkthrough.ipynb` | |
| 5 | Chốt nghiệm; báo cáo; chuẩn hóa code; GitHub portfolio; demo và bảo vệ | Repo hoàn chỉnh + report + release/tag v1.0 + slide/demo; pin repo | `report/`, `slides/`, `demo/`, `docs/KichBan_ThuyetTrinh_va_QA.md`, tag `v1.0` | |

## Lưu ý trung thực về lịch sử commit

Đề yêu cầu tối thiểu 5 mốc commit có ý nghĩa tương ứng tiến độ 5 tuần và **không** upload toàn bộ dự án bằng một commit
cuối. Lần đẩy đầu tiên của dự án là một commit chứa gần như toàn bộ mã; các commit sau là các mốc cải tiến có ý nghĩa
(baseline online, lưới ε, CP-SAT chạy dài, chọn phương pháp trên tập tune, báo cáo/slide theo đề, chuẩn hóa portfolio).
Lịch sử commit **không được sửa ngày giả**; nếu cần, hãy giải thích với giảng viên tiến độ thực tế và dùng bảng trên
(điền ngày thật) cùng các file nháp/checkpoint mình còn giữ làm minh chứng. Từ nay, mỗi thay đổi nên được commit riêng
với thông điệp mô tả rõ việc đã làm.
