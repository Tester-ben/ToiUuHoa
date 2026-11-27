# GPU Job Scheduling Optimization

**Optimizing the order in which AI training jobs run on a shared GPU cluster – Simulated Annealing, Genetic Algorithm
and CP-SAT vs. 7 dispatching rules, evaluated on the real Alibaba PAI GPU cluster trace (2020).**

> **Tóm tắt (Tiếng Việt).** Bài tập lớn cá nhân môn *Nhập môn Tối ưu hóa* (Khoa CNTT – Trường Đại học Văn Lang).
> Khi cụm GPU dùng chung bị nghẽn, thứ tự phục vụ quyết định thời gian chờ của người dùng. Bài làm mô hình hóa việc lập
> lịch một cửa sổ job thành bài toán tối ưu tổ hợp (biến: thời điểm bắt đầu/hoán vị ưu tiên; mục tiêu: chờ trung bình;
> ràng buộc: thời điểm đến, năng lực GPU tại mọi thời điểm, chạy liền mạch đủ GPU), so sánh 7 luật điều phối với
> Simulated Annealing, GA, Random Search và CP-SAT trên dữ liệu thật Alibaba PAI. Phương pháp được **chọn trên tập tune**
> và **xác nhận trên tập test**: SA giảm ~30% thời gian chờ so với luật online mạnh nhất, thắng 10/10 cửa sổ.
> Báo cáo: [`report/BaoCao_BaiTapLon_LapLichGPU.pdf`](report/BaoCao_BaiTapLon_LapLichGPU.pdf) ·
> Slide: [`slides/Slide_BaiTapLon_LapLichGPU.pdf`](slides/Slide_BaiTapLon_LapLichGPU.pdf) ·
> Notebook: [`notebooks/walkthrough.ipynb`](notebooks/walkthrough.ipynb).

| | |
|---|---|
| Author | Phan Thanh Tú (MSSV 2474802010419) – LHP 261_71ITAI51403_0102 – GVHD Nguyễn Thị Diễm Anh |
| Course | Nhập môn Tối ưu hóa – Bài tập lớn cá nhân (5 tuần), Trường Đại học Văn Lang |
| Data | Alibaba PAI GPU Cluster Trace v2020 (public, NSDI'22) – 713,721 cleaned jobs, 40 real time windows |
| Stack | Python 3.12 · NumPy · Numba · OR-Tools CP-SAT · pandas · SciPy · Matplotlib · Streamlit |
| Release | `v1.0` (final submission) |

## Problem

A shared GPU cluster receives training jobs that each need several GPUs **at the same time** (gang scheduling) for a
long-tailed duration (V100 pool: median 42 min, 10% run longer than 8.7 h). At peak hours (10–11 am) demand exceeds
capacity and jobs queue. FIFO causes head-of-line blocking; size-based rules (SJF, SAF) rank each job in isolation.
**Question:** given a window of `n` real jobs, in which order should they start so that the **mean waiting time** is
minimal while never exceeding the cluster's GPU capacity – and is it worth replacing the dispatching rules in practice?

## Optimization Formulation

Each job `j` has arrival time `r_j`, run time `p_j` and GPU demand `g_j` (in % of a GPU, PAI shares GPUs); the pool has
capacity `G`.

| | |
|---|---|
| **Decision variables** `x` | start times `S = (S_1, …, S_n) ∈ ℤ^n_{≥0}` (CP-SAT) – or a priority permutation `π`, decoded into `S = SGS(π)` (SA, GA, RS); search space `n!` (100! ≈ 9.3·10^157) |
| **Objective** `f(x)` | `min W̄ = (1/n) Σ_j (S_j − r_j)` – mean waiting time, equivalent to mean job completion time |
| **Constraints** `g(x) ≤ 0` | `r_j − S_j ≤ 0` (start after arrival); `Σ_{j running at t} g_j − G ≤ 0` for every `t` (capacity); each job holds `g_j` GPUs continuously on `[S_j, S_j + p_j)` (gang, non-preemptive) |
| **Trade-offs** | efficiency (mean wait) ↔ fairness (max wait, ε-constraint `W_j − ε ≤ 0`); solution quality ↔ compute time |
| **Complexity** | `P | size_j, r_j | Σ C_j` – strongly NP-hard already on one machine (`1 | r_j | Σ C_j`) |

`x* = arg min_{x ∈ Ω} f(x)` subject to the constraints. Assumptions: offline window (all `r_j`, `p_j` known –
relaxed in the robustness study), `G = max(max_j g_j, ⌈0.5 · U_peak⌉)` (a normalized congestion scenario), the cluster is
empty at the start of the window, homogeneous GPU pool, no machine placement.

## Dataset

[Alibaba PAI GPU Cluster Trace v2020](https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2020) –
two months (Jul–Aug 2020) of production logs from a >6,500-GPU cluster, released with
*Weng et al., "MLaaS in the Wild", USENIX NSDI 2022* for research use (citation required); job/user names are hashed.

- `scripts/00_download_data.py` downloads `pai_job_table` + `pai_task_table` from the official link and checks the
  **published SHA-256**; `scripts/01_prepare_data.py` aggregates tasks into jobs and cuts **40 real time windows**
  (first `n` jobs of a GPU pool submitted from 09:00, UTC+8). Funnel: 1,055,501 raw jobs → 713,721 clean jobs.
- **Time-based split (no leakage):** `tune` = days 6–20 (5 windows: parameter tuning **and method selection**),
  `test` = days 21–67 (10 windows: confirmation only), plus scale (n = 25–400) and T4/P100 windows.
- `scripts/11_verify_data.py` independently re-derives every job of the 40 instances from the raw tables
  (4,825 jobs, 0 mismatches). Details, schema and rights: [`data/README.md`](data/README.md).

## Method

- **Baselines (7 rules, not handicapped):** FIFO without backfill; FIFO / SJF / SAF + backfill decoded by the Serial SGS
  (conservative backfilling over the whole window); FIFO / SJF / SAF **online** (only already-arrived jobs, start every
  job that fits – what a real scheduler does). Plus an oracle *best rule per window* chosen in hindsight.
- **Representation:** permutation + **Serial SGS** decoder (Numba, O(n²), 14 µs at n = 100). Every permutation gives a
  feasible schedule and the set of SGS schedules contains an optimum (active schedules, regular objective).
- **Main optimizer – Simulated Annealing:** swap/insertion neighbourhood, relative-Δ acceptance, geometric cooling,
  starts from SAF; **GA** (OX crossover, tournament, elitism, rule-seeded population) and **Random Search** as
  comparisons – all with the **same budget of 20,000 objective evaluations**.
- **Exact reference – CP-SAT (OR-Tools):** interval variables + `Cumulative`, `min Σ S_j`; 60 s × 8 threads, a
  same-time variant, 300 s runs on small windows for optimality proofs, and hard `W_j ≤ ε` constraints for the
  efficiency–fairness trade-off.
- **Protocol:** tuning + method selection on `tune` only; 20 seeds per window on `test`; Wilcoxon signed-rank + Holm;
  every schedule checked by an independent feasibility checker; every run logged (`results/runs/*.csv`).

## Key Results

**1. Method selection on the tune split** (decision made *before* looking at the test split):

<!-- VALIDATION_TABLE -->
| Method (tune split, 5 windows) | Mean wait (min) | vs SAF online | Wins vs best rule |
|---|---|---|---|
| SAF + backfill | 71.3 | 1.594 | 0/5 |
| SAF online | 39.4 | 1.000 | 0/5 |
| Best rule per window (oracle) | 32.7 | 0.846 | – |
| Random Search | 36.3 | 0.796 | 3/5 |
| Genetic Algorithm | 23.1 | 0.647 | 4/5 |
| **Simulated Annealing** | 22.3 | 0.618 | 5/5 |
| CP-SAT (same time as GA) | 54.0 | 1.303 | 0/5 |

Selected method: **Simulated Annealing**.
<!-- /VALIDATION_TABLE -->

**2. Confirmation on the test split** (10 windows, n = 100, 20 seeds per stochastic method):

<!-- RESULTS_TABLE -->
| Method | Mean wait (min) | vs SAF + backfill | vs SAF online | CV across seeds | Runtime (s) |
|---|---|---|---|---|---|
| FIFO (no backfill) | 146.5 | 8.965 | 10.804 | – | 0.00 |
| FIFO + backfill | 45.3 | 1.947 | 2.285 | – | 0.00 |
| SJF + backfill | 38.0 | 1.668 | 2.105 | – | 0.00 |
| SAF + backfill | 22.5 | 1.000 | 1.221 | – | 0.00 |
| FIFO online | 28.7 | 1.175 | 1.339 | – | 0.00 |
| SJF online | 20.4 | 0.878 | 1.009 | – | 0.00 |
| SAF online | 20.2 | 0.867 | 1.000 | – | 0.00 |
| Best rule per window (oracle) | 19.2 | 0.829 | 0.970 | – | 0.00 |
| Random Search | 16.8 | 0.730 | 0.849 | 3.1% | 0.72 |
| Genetic Algorithm | 13.1 | 0.604 | 0.716 | 3.8% | 0.69 |
| **Simulated Annealing** | 12.7 | 0.592 | 0.702 | 2.6% | 0.52 |
| CP-SAT (same time as GA) | 20.4 | 0.855 | 1.018 | – | 0.69 |
| CP-SAT (60 s × 8 threads) | 12.6 | 0.580 | 0.689 | – | 60.43 |

On the 10 test windows, **Simulated Annealing reduces the mean wait by 29.8% vs. the strongest online rule (SAF online)** and by 27.9% vs. the best rule picked per window in hindsight, winning 10/10 windows (Wilcoxon + Holm p = 0.027); vs. SAF + backfill the reduction is 40.8%. Every schedule is feasible. CP-SAT with 60 s × 8 threads is only 0.6% better than SA at ~1,000× the CPU time. SA was selected on the tune split before the test split was used (see `results/tables/T12_validation_selection.csv`).
<!-- /RESULTS_TABLE -->

<p align="center">
  <img src="results/figures/F03_main_dotplot.png" width="560" alt="Mean waiting time relative to SAF + backfill on the 10 test windows">
</p>

| Convergence (mean of 10 windows × 20 seeds) | Efficiency–fairness trade-off (one window) |
|---|---|
| ![convergence](results/figures/F05s_convergence_slide.png) | ![trade-off](results/figures/F14s_tradeoff_slide.png) |

- **Cost vs exact solver:** CP-SAT with 60 s × 8 threads is only ~0.6% better than SA (≈1,000× the CPU time) and cannot
  prove optimality at n = 100; given the same time as GA it is clearly worse. With 300 s on six small windows
  (n ≤ 50) CP-SAT proves optimality for 2, where SA finds the optimum in 100% of seeds.
- **Trade-off:** fairness has a price (mean wait ×1.7–4.4 at the minimum possible max-wait), but lexicographic
  optimization (min max-wait, then min mean wait) cuts the mean wait by 48–60% compared with the plain min-max schedule.
- **Robustness / failure cases:** with large run-time prediction errors (σ = 1) the **SAF online rule beats SA**
  (0.90 vs 0.95 of perfect-information SAF); when the cluster is almost uncongested (κ = 0.9) SA wins only 6/10 windows.

### Decision

**Use Simulated Annealing** (T0 = 0.01, 50/50 insertion/swap, 20,000 evaluations ≈ 0.4 s for 100 jobs; 2,500–5,000
evaluations for fast re-planning) to periodically re-optimize the queue **when the cluster is congested and run-time
predictions are reasonably accurate**. Keep **SAF online** when predictions are poor or the cluster is not congested;
use **CP-SAT with hard `W_j ≤ ε`** when a max-wait SLA is required. Full scenario table: report, Section 7.

## How to Run

Python 3.12 (`brew install python@3.12` on macOS, `py -3.12` on Windows).

```bash
python3.12 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
```

| Goal | Command | Time |
|---|---|---|
| Correctness tests (SGS vs independent decoder, brute force vs CP-SAT optimum, online rules) | `.venv/bin/python tests/test_correctness.py` | seconds |
| End-to-end walkthrough on one real window | open `notebooks/walkthrough.ipynb` (VS Code / Jupyter) | ~1 min |
| Interactive demo (optimization part) | `.venv/bin/streamlit run demo/app.py` | – |
| Command-line demo (offline backup) | `.venv/bin/python demo/quick_demo.py` | ~10 s |
| Download + verify raw data | `.venv/bin/python scripts/00_download_data.py` then `01_prepare_data.py`, `11_verify_data.py` | ~2 min |
| Re-run every experiment, table and figure | `./run_all.sh` (Linux/macOS) or `run_all.ps1` (Windows) | ~1.5 h on 6 cores |

On Windows replace `.venv/bin/python` with `.venv\Scripts\python.exe`. All seeds are fixed (`numpy.random.default_rng`),
budgets and grids live in `configs/experiments.json`, tuned parameters in `configs/tuned.json`.

Rebuilding the report and slides after re-running experiments (needs Node.js; run `npm ci` once in `report/` and
`slides/`):

```bash
.venv/bin/python report/build_report.py && node report/build_docx.js && NODE_PATH=slides/node_modules node slides/build_slides.js
```

PDF export: `report/docx_to_pdf.ps1` / `slides/pptx_to_pdf.ps1` (Windows + Office) or
`report/docx_to_pdf_libreoffice.py` (LibreOffice; on macOS run it with
`/Applications/LibreOffice.app/Contents/Resources/python`).

## Repository Structure

```
├── README.md, requirements.txt, run_all.sh, run_all.ps1, .gitignore
├── configs/            experiments.json (budgets, seeds, grids) · tuned.json · project.json (repo link, author)
├── data/               README.md (source, schema, rights, preprocessing) · processed/ (clean jobs + 40 instances)
├── src/gpusched/       core.py (Serial SGS, online scheduler, GA/SA kernels – Numba; feasibility checker)
│                       algorithms.py (rules, RS, GA, SA, CP-SAT) · experiment.py (parallel runner, logging)
├── scripts/            00 download → 01 prepare → 02 tune → 02b select on tune → 03 main (test) → 03b online rules
│                       → 04 scalability → 05 generalization → 06 robustness → 07 ablation/budget → 08 trade-off
│                       → 09 analysis (all tables/figures) → 10 timing · 11 data verification
├── notebooks/          walkthrough.ipynb (end-to-end on one real window, with outputs)
├── tests/              test_correctness.py
├── results/            runs/ (one row per run) · convergence/ · tables/ · figures/ · logs/ · summary.json
├── report/             BaoCao_BaiTapLon_LapLichGPU.docx/.pdf + generators (build_report.py → build_docx.js)
├── slides/             Slide_BaiTapLon_LapLichGPU.pptx/.pdf (8 slides) + generator
├── demo/               app.py (Streamlit) · quick_demo.py
└── docs/               topic registration, 5-week plan & progress log, presentation script + Q&A
```

## Limitations

- **Offline:** SA knows every arrival of the window in advance, so the ~30% gain over online rules is an **upper bound**
  for a deployed scheduler; a rolling-horizon SA compared against the online rules is the next step.
- **Run-time predictions:** the noise study uses independent log-normal errors and is optimistic for SA/GA (schedules
  are re-decoded with true run times); with large errors the online rule is better.
- **Cluster model:** capacity normalized by κ instead of the real configuration; empty cluster at window start;
  fractional GPUs treated as divisible; homogeneous pools; no machine placement; equal job weights.
- **Optimality evidence:** CP-SAT lower bounds are loose for n ≥ 50, so true optimality gaps are only known for small
  windows; one company, one period.

## AI Assistance / Công cụ hỗ trợ

This project used the AI assistant **Claude (Anthropic, via Claude Code)** to help write and review code, compare the
deliverables with the assignment, add the online baselines and the tune-split method selection, write the tests and the
data-verification script, and draft the report, slides and this README. The student is responsible for the correctness,
the data provenance and the explanations. Verification available in the repository: `tests/test_correctness.py`,
`scripts/11_verify_data.py`, fixed-seed re-runs, and every number in the report/README is generated from the files in
`results/` (`scripts/09_analysis.py` → `report/build_report.py`).

## Assignment Checklist (đề bài tập lớn – mục 5 & 6)

| Requirement | Where |
|---|---|
| Report 8–12 pages, 7 required sections + appendix with GitHub link | `report/` (body: 9 pages; Sections 1–7; Appendix A–F) |
| Public repo, Python source end-to-end, seeds/config | `src/`, `scripts/`, `notebooks/`, `configs/` |
| CSV/JSON results of all runs | `results/runs/*.csv`, `results/convergence/`, `results/summary.json` |
| ≥ 2 figures on convergence / search history / trade-off | `results/figures/F05*`, `F14*`, `F06`, `F11` |
| No test-set tuning or method selection | `scripts/02_tune.py`, `scripts/02b_select_on_tune.py` (tune split only) |
| 5–8 slides + 5–7 min demo | `slides/` (8 slides), `demo/`, `docs/KichBan_ThuyetTrinh_va_QA.md` |
| Data source, version, preprocessing | `data/README.md` |
| Release / tag `v1.0` | GitHub Releases |

## Citation

Q. Weng, W. Xiao, Y. Yu, et al. *MLaaS in the Wild: Workload Analysis and Scheduling in Large-Scale Heterogeneous GPU
Clusters.* USENIX NSDI 2022. Dataset: https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2020
