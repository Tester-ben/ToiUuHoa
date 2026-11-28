"""Sinh nội dung báo cáo (report/report_content.json) từ kết quả thực nghiệm – cấu trúc theo đề bài tập lớn:
1. Đặt vấn đề · 2. Mô hình hóa · 3. Phương pháp · 4. Dữ liệu & thiết kế thực nghiệm · 5. Kết quả · 6. Thảo luận ·
7. Kết luận · Phụ lục (GitHub/release, config, mã giả, bảng & hình phụ, công cụ hỗ trợ AI).

MỌI con số được đọc từ results/tables/*.csv, results/summary.json, data/processed/* – không gõ tay.
Script cũng sinh slides/slide_data.json và bảng kết quả trong README.md.  Sau đó: node report/build_docx.js
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
TAB = ROOT / "results" / "tables"
RUNS = ROOT / "results" / "runs"
FIG = "results/figures"
SUM = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
TUNED = json.loads((ROOT / "configs" / "tuned.json").read_text(encoding="utf-8"))
EXPC = json.loads((ROOT / "configs" / "experiments.json").read_text(encoding="utf-8"))
PROJ = json.loads((ROOT / "configs" / "project.json").read_text(encoding="utf-8"))
ENV = json.loads((ROOT / "results" / "logs" / "environment.json").read_text(encoding="utf-8"))
_env2 = ROOT / "results" / "logs" / "08_tradeoff_env.json"
ENV2 = json.loads(_env2.read_text(encoding="utf-8")) if _env2.exists() else ENV
DSUM = json.loads((ROOT / "data" / "processed" / "data_summary.json").read_text(encoding="utf-8"))
MAN = pd.read_csv(ROOT / "data" / "processed" / "instances_manifest.csv")
GH, TAG = PROJ["github_url"], PROJ["release_tag"]
REPORT_NAME = "BaoCao_BaiTapLon_LapLichGPU"


def tab(name):
    return pd.read_csv(TAB / name)


def pstr(p):
    return "< 0.001" if p < 0.001 else f"= {p:.3f}"


class Doc:
    def __init__(self):
        self.front, self.body = [], []
        self.cur = self.front
        self.ch = 0
        self.nfig = self.ntab = self.neq = 0

    def to_body(self):
        self.cur = self.body

    def add(self, **b):
        self.cur.append(b)

    def h1(self, t, pagebreak=False):
        self.ch += 1
        self.nfig = self.ntab = self.neq = 0
        self.add(type="h1", text=t, pagebreak=pagebreak)

    def h1_plain(self, t, pagebreak=True):
        self.add(type="h1", text=t, pagebreak=pagebreak)

    def h2(self, t):
        self.add(type="h2", text=t)

    def p(self, t, noindent=False):
        self.add(type="p", text=t, noindent=noindent)

    def bullets(self, items):
        self.add(type="bullets", items=items)

    def numbered(self, items, ref="numbers"):
        self.add(type="numbered", items=items, ref=ref)

    def fig(self, path, caption, width_cm=16.0):
        self.nfig += 1
        lab = f"Hình {self.ch}.{self.nfig}"
        self.add(type="figure", path=f"{FIG}/{path}", caption=f"**{lab}.** {caption}", width_cm=width_cm)
        return lab

    def table(self, header, rows, caption, widths=None, note=None, font_size=None, highlight_rows=None,
              width_frac=1.0, left_cols=None):
        self.ntab += 1
        lab = f"Bảng {self.ch}.{self.ntab}"
        b = dict(type="table", header=header, rows=[[str(c) for c in r] for r in rows],
                 caption=f"**{lab}.** {caption}", widths=widths, note=note, width_frac=width_frac)
        if font_size:
            b["font_size"] = font_size
        if highlight_rows:
            b["highlight_rows"] = highlight_rows
        if left_cols:
            b["left_cols"] = left_cols
        self.add(**b)
        return lab

    def eq(self, text):
        self.neq += 1
        lab = f"({self.ch}.{self.neq})"
        self.add(type="eq", text=text, num=lab)
        return lab

    def code(self, lines, title=None):
        self.add(type="code", lines=lines, title=title)

    def box(self, lines, title=None):
        self.add(type="box", lines=lines, title=title)


# =====================================================================================
# Số liệu
# =====================================================================================
T3 = tab("T03_main_results.csv").set_index("key")
T5 = tab("T05_stat_tests.csv")
THR = tab("T03b_convergence_thresholds.csv").set_index("method")
T1 = tab("T01_data_funnel.csv")
T1b = tab("T01b_by_gpu_type.csv").set_index("gpu_type")
T4 = tab("T04_main_per_instance.csv")
T6 = tab("T06_scalability.csv")
T6b = tab("T06b_scalability_cpsat.csv")
T6c = tab("T06c_cpsat_long.csv")
T7 = tab("T07_generalization.csv")
T8a = tab("T08a_robust_noise.csv")
T8b = tab("T08b_robust_capacity.csv")
T9 = tab("T09_ablation.csv").set_index("variant")
T10 = tab("T10_budget.csv")
T11 = tab("T11_tradeoff.csv")
T12 = tab("T12_validation_selection.csv").set_index("key")
TGA, TSA = tab("tune_GA.csv"), tab("tune_SA.csv")
TM = tab("timing_sequential.csv")
funnel = DSUM["funnel"]
test = MAN[MAN.split == "test"]
v100 = T1b.loc["V100"]
IT = SUM["interpret"]


def t3(k, col):
    return float(T3.loc[k, col])


def wait_min(k):
    return 60 * t3(k, "Chờ TB (giờ)")


def red_saf(k):
    return t3(k, "Giảm chờ so với SAF (%)")


def red_on(k):
    return t3(k, "Giảm chờ so với SAF online (%)")


def red_best(k):
    return t3(k, "Giảm chờ so với luật tốt nhất (%)")


def red_fifo(k):
    return t3(k, "Giảm chờ so với FIFO+BF (%)")


def wins_best(k):
    return int(T3.loc[k, "Thắng luật tốt nhất (số instance)"])


def pval(a, b):
    row = T5[T5["So sánh (A vs B)"] == f"{a} vs {b}"]
    return float(row["p-value (Holm)"].iloc[0]), int(row["A tốt hơn ở (số instance /10)"].iloc[0]), \
        float(row["Trung vị chênh lệch tương đối (A-B)/B (%)"].iloc[0])


def na(sig, m):
    return float(T8a[(T8a.sigma == sig) & (T8a.method == m)]["mean"].iloc[0])


def nb(k, m, col="wait_h"):
    return float(T8b[(T8b.kappa == k) & (T8b.method == m)][col].iloc[0])


def g7(pool, m, col="mean"):
    s = T7[(T7["pool"] == pool) & (T7["mkey"] == m)]
    return float(s[col].iloc[0]) if len(s) else float("nan")


def tm(n, method, col="runtime_s_median"):
    return float(TM[(TM.n == n) & (TM.method == method)][col].iloc[0])


def t9(v):
    return float(T9.loc[v, "mean"]), float(T9.loc[v, "p_vs_full"])


def t10(m, b):
    s = T10[(T10.method == m) & (T10.budget == b)]
    return float(s["mean"].iloc[0]), float(s["runtime_s"].iloc[0])


# hội tụ: số đánh giá để SA vượt GA (đường trung bình và theo từng instance)
_h = pd.read_csv(ROOT / "results" / "convergence" / "main_hist.csv.gz")
_m = pd.read_csv(RUNS / "main_meta.csv")
_saf = _m[_m.method == "SAF"].set_index("instance").avg_wait_h
_h["r"] = _h.best_wait_h / _h.instance.map(_saf)
_c = _h.groupby(["method", "evals"]).r.mean().unstack(0)
CROSS_MEAN = int((_c.SA <= _c.GA).idxmax())
_cr = []
for _i, _g in _h.groupby("instance"):
    _cc = _g.groupby(["method", "evals"]).best_wait_h.mean().unstack(0)
    _cr.append(int((_cc.SA <= _cc.GA).idxmax()))
CROSS_MED = float(np.median(_cr))
# CP-SAT 8 luồng cần bao lâu để bắt kịp chất lượng TB của GA
_prog = pd.read_csv(ROOT / "results" / "convergence" / "main_cpsat_progress.csv")
_ga_mean = _m[_m.method == "GA"].groupby("instance").avg_wait_h.mean()
_catch = []
for _inst, _g in _prog[_prog.variant == "CPSAT-60s"].groupby("instance"):
    _hit = _g[_g.obj_wait_h <= _ga_mean[_inst]].t_s
    _catch.append(_hit.min() if len(_hit) else np.nan)
CATCH = np.array(_catch, float)


def run_counts():
    items = [("Tinh chỉnh (tập tune)", "02_tune.py", ["tune.csv"]),
             ("Chọn phương pháp (tập tune)", "02b_select_on_tune.py", ["validation_selection.csv"]),
             ("Kết quả chính (tập test)", "03_main.py", ["main_meta.csv", "main_cpsat.csv"]),
             ("Luật online (mọi thí nghiệm)", "03b_online_baselines.py", ["online_baselines.csv"]),
             ("Mở rộng n = 25–400", "04_scalability.py", ["scale_meta.csv", "scale_cpsat.csv", "scale_cpsat_long.csv"]),
             ("Tổng quát hóa T4/P100", "05_generalization.py", ["gen_meta.csv", "gen_cpsat.csv"]),
             ("Robustness (σ, κ)", "06_robustness.py", ["robustness.csv"]),
             ("Ablation + ngân sách", "07_ablation_budget.py", ["ablation_budget.csv"]),
             ("Trade-off ε-constraint", "08_tradeoff.py", ["tradeoff.csv"])]
    rows, tot = [], 0
    for name, script, files in items:
        n = sum(len(pd.read_csv(RUNS / fl)) for fl in files if (RUNS / fl).exists())
        tot += n
        rows.append([name, script, f"{n:,}", ", ".join(files)])
    rows.append(["**Tổng**", "", f"**{tot:,}**", ""])
    return rows, tot


RUN_ROWS, TOTAL_RUNS = run_counts()
DEC100, SA100, GA100 = float(TM[TM.n == 100].decode_us.iloc[0]), tm(100, "SA"), tm(100, "GA")

# nhãn cố định của các hình/bảng trong phụ lục (được kiểm tra lại khi sinh phụ lục)
APX_FIG = {"F00": "Hình PL.1", "F01": "Hình PL.2", "F04": "Hình PL.3", "F06": "Hình PL.4", "F07": "Hình PL.5",
           "F08": "Hình PL.6", "F09": "Hình PL.7", "F10": "Hình PL.8", "F12": "Hình PL.9", "F13": "Hình PL.10"}
APX_TAB = {"repo": "Bảng PL.1", "runs": "Bảng PL.2", "gpu": "Bảng PL.3", "inst": "Bảng PL.4", "per": "Bảng PL.5",
           "gen": "Bảng PL.6", "cap": "Bảng PL.7", "scal": "Bảng PL.8", "long": "Bảng PL.9", "abl": "Bảng PL.10",
           "budget": "Bảng PL.11"}

# =====================================================================================
D = Doc()
cover = {
    "school": "TRƯỜNG ĐẠI HỌC VĂN LANG",
    "faculty": "KHOA CÔNG NGHỆ THÔNG TIN",
    "kind": "BÁO CÁO BÀI TẬP LỚN CÁ NHÂN",
    "course": "NHẬP MÔN TỐI ƯU HÓA",
    "major": "NGÀNH: CÔNG NGHỆ THÔNG TIN",
    "title_lines": ["Tối ưu hóa lập lịch job huấn luyện AI", "trên cụm GPU dùng chung"],
    "subtitle_lines": ["So sánh luật điều phối, Simulated Annealing, giải thuật di truyền và CP-SAT",
                       "trên dữ liệu thật Alibaba PAI GPU Cluster Trace 2020"],
    "students": [{"name": PROJ["student"]["name"], "mssv": PROJ["student"]["mssv"]}],
    "lhp": PROJ["lhp"],
    "github": GH,
    "gvhd": PROJ["gvhd"].upper(),
    "place_date": "THÀNH PHỐ HỒ CHÍ MINH – NĂM 2026",
    "sign_date": "Thứ năm, ngày 26 tháng 11 năm 2026",  # ngày ký ở trang Lời cảm ơn – sửa theo ngày nộp
}

# ------------------------------------ PHẦN ĐẦU ------------------------------------
D.add(type="title", text="LỜI CẢM ƠN", pagebreak=False, toc=True)
D.p("Em xin gửi lời cảm ơn chân thành đến quý thầy cô Khoa Công nghệ thông tin, Trường Đại học Văn Lang, đã truyền đạt "
    "những kiến thức nền tảng về toán, lập trình và trí tuệ nhân tạo để em thực hiện bài tập lớn này.")
D.p(f"Đặc biệt, em xin cảm ơn cô {PROJ['gvhd']} – giảng viên học phần Nhập môn Tối ưu hóa. Qua bài giảng và hướng dẫn "
    "của cô, em học được cách đi từ một vấn đề thực tế đến bài toán tối ưu với biến quyết định, hàm mục tiêu và ràng "
    "buộc rõ ràng, cách chọn thuật toán phù hợp với cấu trúc bài toán và cách thiết kế thực nghiệm công bằng.")
D.p("Em cũng cảm ơn Alibaba đã công bố bộ dữ liệu Alibaba PAI GPU Cluster Trace 2020, nhờ đó bài làm được thực nghiệm "
    "trên dữ liệu vận hành thật. Báo cáo chắc chắn còn thiếu sót; em rất mong nhận được góp ý của quý thầy cô.")
D.p("Em xin chân thành cảm ơn!")
D.add(type="sign", lines=[cover["sign_date"], "Sinh viên thực hiện", cover["students"][0]["name"]])
D.add(type="toc")
D.add(type="title", text="DANH MỤC HÌNH ẢNH", toc=True)
D.add(type="caption_list", style="HinhCaption")
D.add(type="title", text="DANH MỤC BẢNG BIỂU", toc=True)
D.add(type="caption_list", style="BangCaption")
D.add(type="title", text="DANH MỤC TỪ VIẾT TẮT VÀ KÝ HIỆU", toc=True)
D.table(["Ký hiệu", "Ý nghĩa"], [
    ["JCT", "Job Completion Time – thời gian từ lúc nộp đến lúc job chạy xong (= chờ + chạy)"],
    ["r_{j}, p_{j}, g_{j}", "Thời điểm đến, thời lượng chạy (giây), nhu cầu GPU (đơn vị %, 100 = 1 GPU) của job j"],
    ["S_{j}, W_{j}", "Thời điểm bắt đầu (biến quyết định) và thời gian chờ W_{j} = S_{j} − r_{j}"],
    ["G, κ, U_{peak}", "Năng lực cụm (đơn vị % GPU); hệ số năng lực; nhu cầu GPU đỉnh nếu không xếp hàng"],
    ["π, SGS", "Hoán vị ưu tiên của n job; Schedule Generation Scheme – bộ giải mã π → lịch S"],
    ["FIFO, SJF, SAF", "First-In-First-Out; Shortest Job First; Smallest Area (GPU × thời lượng) First"],
    ["BF; online", "Backfilling qua bộ giải mã SGS (xếp cả cửa sổ, giữ chỗ); luật online chỉ xếp các job đã đến"],
    ["RS, GA, SA, HC", "Random Search; Genetic Algorithm; Simulated Annealing; Hill Climbing (leo đồi)"],
    ["CP-SAT", "Bộ giải quy hoạch ràng buộc + SAT của Google OR-Tools"],
    ["CV, BSLD", "Hệ số biến thiên giữa các seed; bounded slowdown = max(1, JCT_{j}/max(p_{j}, 60 s))"],
], "Từ viết tắt và ký hiệu", widths=[2.2, 7.8])
D.front[-1]["caption"] = ""
D.front[-1]["left_cols"] = [1]
D.ntab = 0

D.add(type="title", text="TÓM TẮT", toc=True)
D.p("Khi cụm GPU dùng chung bị nghẽn, **thứ tự phục vụ** các job huấn luyện quyết định thời gian chờ của người dùng. Bài "
    "tập lớn mô hình hóa việc lập lịch một cửa sổ n job thành bài toán tối ưu tổ hợp: chọn thời điểm bắt đầu S_{j} (mã "
    "hóa bằng hoán vị ưu tiên) để **cực tiểu thời gian chờ trung bình**, dưới ràng buộc thời điểm đến và năng lực G GPU "
    "tại mọi thời điểm (job chạy liền mạch trên đủ g_{j} GPU). Dữ liệu là trace thật của cụm hơn 6,500 GPU của Alibaba "
    f"PAI (2020): {funnel['jobs_raw']:,} job thô, {funnel['final_jobs']:,} job sạch, 40 cửa sổ thời gian thật, tách tập "
    "tune (ngày 6–20) để chỉnh tham số và **chọn phương pháp**, tập test (ngày 21–67) chỉ để xác nhận.")
D.p(f"Baseline gồm 7 luật điều phối (kể cả luật online chỉ xếp các job đã đến) và luật tốt nhất chọn theo từng cửa sổ; "
    "phương pháp tối ưu là Simulated Annealing (SA), giải thuật di truyền (GA), Random Search – cùng bộ giải mã Serial "
    "SGS, cùng ngân sách 20,000 lần đánh giá, nhiều seed – và solver chính xác CP-SAT làm chuẩn đối chiếu. SA được chọn "
    f"trên tập tune. Trên 10 cửa sổ test, SA giảm thời gian chờ trung bình **{red_on('SA'):.1f}%** so với luật online "
    f"mạnh nhất (SAF online) và {red_best('SA'):.1f}% so với luật tốt nhất của từng cửa sổ, thắng 10/10 cửa sổ (Wilcoxon, "
    f"Holm p {pstr(pval('SA', 'SAF online')[0])}), với {t3('SA', 'Runtime TB (s)'):.2f} s mỗi lần chạy, mọi lịch khả "
    f"thi; CP-SAT 60 s × 8 luồng chỉ tốt hơn SA {abs(pval('CP-SAT (60 s)', 'SA')[2]):.1f}%. Vì SA lập lịch offline (biết "
    "trước job đến trong cửa sổ), mức giảm này là cận trên của lợi ích khi chạy online; khi dự báo thời lượng sai nhiều "
    "(σ = 1) thì luật SAF online lại tốt hơn. **Quyết định:** dùng SA tái tối ưu hàng đợi định kỳ khi cụm nghẽn và có dự "
    "báo thời lượng đủ tốt; ngược lại dùng SAF online.")
D.p(f"**Mã nguồn, dữ liệu xử lý và log (GitHub):** <{GH}> (phiên bản nộp: tag {TAG}).", noindent=True)
D.p("**Từ khóa:** lập lịch cụm GPU, tối ưu tổ hợp, Serial SGS, simulated annealing, giải thuật di truyền, CP-SAT, "
    "ε-constraint, Alibaba PAI trace.", noindent=True)

# ------------------------------------ 1. ĐẶT VẤN ĐỀ ------------------------------------
D.to_body()
D.h1("1. ĐẶT VẤN ĐỀ")
D.h2("1.1 Bối cảnh và vấn đề")
D.p("Các tổ chức gom GPU thành **cụm dùng chung** để nhiều nhóm cùng huấn luyện mô hình; nền tảng PAI của Alibaba vận "
    "hành cụm hơn 6,500 GPU trên khoảng 1,800 máy [1]. Vào giờ cao điểm, tổng nhu cầu vượt năng lực nên job phải xếp "
    "hàng. Thời gian hoàn thành job (JCT = chờ + chạy) là chỉ số trải nghiệm chính và là mục tiêu của các bộ lập lịch "
    "học sâu như Tiresias [3] hay Gandiva [5].")
D.p(f"Dữ liệu thật cho thấy ba đặc điểm làm bài toán khó. Thời lượng job đuôi dài: trên pool V100, trung vị "
    f"{v100['trung_vi_thoi_luong_phut']:.0f} phút nhưng 10% job chạy hơn {v100['p90_thoi_luong_gio']:.1f} giờ. Nhiều job "
    f"cần nhiều GPU **cùng lúc** (gang): {100 * v100['ti_le_nhieu_gpu']:.0f}% job V100 dùng hơn 1 GPU, yếu tố làm tăng "
    "thời gian xếp hàng [4]. Job dồn vào giờ làm việc, đỉnh 10–11 giờ sáng. Chính sách FIFO gây chặn đầu hàng (một job "
    "lớn giữ GPU khiến hàng chục job nhỏ chờ), còn các luật như SJF/SAF chỉ xếp hạng từng job riêng lẻ. Với 100 job có "
    "100! ≈ 9.3 × 10^{157} thứ tự phục vụ – cần tối ưu hóa có kiểm chứng.")
D.h2("1.2 Mục tiêu và câu hỏi tối ưu")
D.p("Mục tiêu là chọn lịch chạy (thứ tự phục vụ) để thời gian chờ trung bình nhỏ nhất mà vẫn đúng ràng buộc năng lực, "
    "rồi đưa ra quyết định nên dùng phương pháp nào, trong điều kiện nào. Bốn câu hỏi cần trả lời:")
D.numbered([
    "**CH1 – Chất lượng:** tối ưu giảm thời gian chờ bao nhiêu so với baseline **mạnh nhất** (luật online, luật tốt "
    "nhất của từng cửa sổ)?",
    "**CH2 – Chi phí:** so với solver chính xác CP-SAT, chất lượng và thời gian tính chênh lệch thế nào?",
    "**CH3 – Trade-off:** đánh đổi giữa chờ trung bình (hiệu quả) và chờ lớn nhất (công bằng) ra sao?",
    "**CH4 – Điều kiện áp dụng:** lợi ích còn không khi dự báo thời lượng sai, khi cụm bớt nghẽn, với pool GPU khác?",
])
D.h2("1.3 Phạm vi")
D.bullets([
    "**Làm:** lập lịch offline cho một cửa sổ job đã biết r_{j}, p_{j}, g_{j}; pool GPU đồng nhất theo loại; job không "
    "ngắt, cần đủ GPU cùng lúc; thời gian rời rạc theo giây. Cái giá của giả định offline được đo bằng baseline online "
    "và thí nghiệm sai số dự báo.",
    "**Không làm:** lập lịch online/rolling-horizon; ngắt hay di chuyển job; đặt job lên từng máy và topo mạng; GPU khác "
    "loại trong một pool; huấn luyện mô hình dự báo thời lượng.",
])

# ------------------------------------ 2. MÔ HÌNH HÓA ------------------------------------
D.h1("2. MÔ HÌNH HÓA BÀI TOÁN")
D.p("Một **cửa sổ** gồm n job lấy từ trace thật. Job j có thời điểm đến r_{j} (giây, tính từ đầu cửa sổ), thời lượng "
    "chạy p_{j} và nhu cầu g_{j} (đơn vị 1% GPU vì PAI cho phép chia sẻ GPU; 100 = 1 GPU). Cụm là một pool đồng nhất có "
    "năng lực G đơn vị.")
D.h2("2.1 Biến quyết định và miền tìm kiếm")
D.p("**Biến quyết định** là vector thời điểm bắt đầu x = S = (S_{1}, …, S_{n}) ∈ Ω = ℤ^{n}_{≥0}. Các phương pháp tìm "
    "kiếm dùng biểu diễn gián tiếp: một hoán vị ưu tiên π ∈ Perm(n) được giải mã thành lịch S = SGS(π) (Mục 3.2), nên "
    "không gian tìm kiếm có n! phần tử. CP-SAT làm việc trực tiếp trên S.")
D.h2("2.2 Hàm mục tiêu")
D.eq("min  f(x) = W̄(S) = (1/n) Σ_{j} (S_{j} − r_{j})")
D.p("f(x) là **thời gian chờ trung bình**. Vì JCT_{j} = W_{j} + p_{j} với p_{j} cố định, cực tiểu (2.1) tương đương cực "
    "tiểu JCT trung bình, nhưng thời gian chờ là đúng phần bộ lập lịch điều khiển được.")
D.h2("2.3 Ràng buộc")
D.eq("g_{1,j}(x) = r_{j} − S_{j} ≤ 0                                    ∀ j")
D.eq("g_{2,t}(x) = Σ_{j : S_{j} ≤ t < S_{j}+p_{j}} g_{j} − G ≤ 0        ∀ t ≥ 0")
D.eq("S_{j} ∈ ℤ_{≥0};  job j chiếm đủ g_{j} GPU liên tục trên [S_{j}, S_{j} + p_{j})")
D.p("(2.2) là ràng buộc thời điểm đến; (2.3) là ràng buộc **năng lực GPU tại mọi thời điểm**; (2.4) mô tả miền biến: "
    "job chạy liền mạch, không ngắt, đủ GPU cùng lúc (gang). Nghiệm tối ưu là x* = arg min_{x ∈ Ω} f(x) thỏa (2.2)–(2.4).")
D.h2("2.4 Trade-off")
D.eq("g_{3,j}(x) = (S_{j} − r_{j}) − ε ≤ 0                              ∀ j")
D.p("Cực tiểu chờ trung bình có thể \"bỏ đói\" vài job lớn. Ràng buộc công bằng (2.5) giới hạn chờ lớn nhất; quét ε "
    "theo phương pháp ε-constraint [15] cho mặt Pareto giữa **hiệu quả** (chờ TB) và **công bằng** (chờ lớn nhất). Trade-off "
    "thứ hai là **chất lượng nghiệm ↔ thời gian tính** (ngân sách đánh giá, giới hạn thời gian của solver).")
D.h2("2.5 Giả định")
D.bullets([
    "Thời lượng p_{j} lấy từ trace (offline). Ảnh hưởng của dự báo sai được kiểm tra riêng (Mục 6.2).",
    "Năng lực G = max(max_{j} g_{j}, ⌈κ·U_{peak}⌉) với κ = 0.5, U_{peak} là nhu cầu đỉnh nếu mọi job chạy ngay: một kịch "
    "bản nghẽn chuẩn hóa, không phải cấu hình cụm thật (κ được thay đổi ở Mục 6.2).",
    "Cụm trống ở đầu cửa sổ; GPU lẻ (ví dụ 50%) coi như chia liên tục; pool đồng nhất, bỏ qua việc đặt job lên máy.",
])
D.box([
    "**Biến quyết định x:** S ∈ ℤ^{n}_{≥0} (CP-SAT) hoặc hoán vị π ∈ Perm(n) với S = SGS(π) (SA, GA, RS).",
    "**Mục tiêu f(x):** min W̄ = (1/n) Σ (S_{j} − r_{j}) – tương đương min JCT trung bình.",
    "**Ràng buộc g(x) ≤ 0:** r_{j} − S_{j} ≤ 0; tổng GPU đang dùng − G ≤ 0 tại mọi t; mở rộng: W_{j} − ε ≤ 0.",
    "**Trade-off:** chờ TB ↔ chờ lớn nhất; chất lượng ↔ thời gian tính. **Độ khó:** P | size_{j}, r_{j} | Σ C_{j} [8], "
    "NP-khó mạnh ngay cả với 1 máy (1 | r_{j} | Σ C_{j}) [7].",
], title="Tóm tắt mô hình tối ưu")

# ------------------------------------ 3. PHƯƠNG PHÁP ------------------------------------
D.h1("3. PHƯƠNG PHÁP")
D.h2("3.1 Baseline")
D.p("Baseline gồm **7 luật điều phối** – các chính sách mạnh nhất thường dùng, không cố ý chọn cấu hình bất lợi. (i) Bốn "
    "luật qua bộ giải mã SGS (Mục 3.2): FIFO không backfill; FIFO + backfill (conservative backfilling [9]; biến thể EASY "
    "[10]); SJF + backfill (luật Smith [20]); SAF + backfill (diện tích p_{j}·g_{j} nhỏ trước, tương tự Tiresias [3]). Các "
    "luật này xếp hạng **cả cửa sổ** và giữ chỗ GPU theo thứ tự đó. (ii) Ba luật **online** FIFO/SJF/SAF: mỗi khi có job "
    "đến hoặc kết thúc, chạy ngay mọi job **đã đến** vừa với số GPU còn trống theo thứ tự của luật – không giữ chỗ, không "
    "biết job tương lai (parallel SGS trên các job đã đến, cho lịch non-delay [6], [22]). (iii) **Luật tốt nhất (từng "
    "instance)**: luật tốt nhất trong 7 luật, chọn sau khi biết kết quả – một mốc so sánh thận trọng mà không luật cố "
    "định nào đạt được.")
D.h2("3.2 Biểu diễn hoán vị và bộ giải mã Serial SGS")
D.p("**Serial SGS** [6] duyệt job theo π và đặt mỗi job vào thời điểm sớm nhất t ≥ r_{j} sao cho trên [t, t + p_{j}) "
    "mức dùng GPU cộng g_{j} không vượt G. Mọi π đều cho lịch khả thi, nên không cần phạt ràng buộc cứng. Serial SGS sinh "
    "đúng tập lịch *active*; với mục tiêu chính quy như Σ C_{j}, tập này luôn chứa nghiệm tối ưu [22], nên tìm kiếm trên "
    "hoán vị **không làm mất tối ưu** – cách biểu diễn của các GA mạnh cho RCPSP [23]. Một lần giải mã tốn O(n²), "
    f"đo được {DEC100:.0f} µs ở n = 100 (Numba [19]). Tính đúng được kiểm thử: SGS khớp một bản cài đặt độc lập, và trên "
    "60 instance nhỏ, vét cạn mọi hoán vị qua SGS cho đúng tối ưu mà CP-SAT chứng minh (tests/test_correctness.py).")
D.h2("3.3 Phương pháp tối ưu chính: Simulated Annealing")
sa, ga = TUNED["SA"], TUNED["GA"]
D.p(f"**SA** [13] là tìm kiếm cục bộ một quỹ đạo, bắt đầu từ thứ tự SAF: sinh láng giềng bằng phép chèn hoặc đổi chỗ "
    f"(tỉ lệ {sa['insertion_frac']:.0%}/{1 - sa['insertion_frac']:.0%}), luôn nhận nghiệm tốt hơn, nhận nghiệm tệ hơn với "
    "xác suất exp(−Δ/T) với Δ = (f' − f)/f là thay đổi **tương đối** (không phụ thuộc thang đo instance); nhiệt độ giảm "
    f"hình học từ T_{{0}} = {sa['T0']} đến T_{{0}}·10^{{−3}} trong ngân sách. Hai phương pháp so sánh: **GA** [11] (quần thể "
    f"N = {ga['pop_size']} gieo sẵn nghiệm FIFO/SJF/SAF, tournament 3, lai ghép OX [12] p_{{c}} = 0.9, đột biến chèn/đổi chỗ "
    f"p_{{m}} = {ga['pm']}, elitism 2) và **Random Search** [16] (mốc kiểm tra toán tử tìm kiếm có giá trị). Cả ba dùng "
    f"chung bộ giải mã và **cùng ngân sách {EXPC['budget']:,} lần đánh giá** f. Mã giả ở Phụ lục C.")
D.h2("3.4 Solver chính xác CP-SAT")
D.p("CP-SAT [14] dùng biến khoảng IntervalVar(S_{j}, p_{j}) và ràng buộc Cumulative(g, G) – đúng dạng (2.3) – với mục "
    "tiêu Minimize(Σ S_{j}), gợi ý ban đầu là lịch SAF. CP-SAT trả về cả nghiệm tốt nhất và **cận dưới**, nên dùng làm "
    "chuẩn đối chiếu với ba cấu hình: 60 s × 8 luồng (rộng rãi), \"cùng thời gian\" với GA (1 luồng) và 300 s × 8 luồng "
    "trên cửa sổ nhỏ để chứng minh tối ưu. Với trade-off, ràng buộc (2.5) được áp cứng bằng cách thu hẹp miền "
    "S_{j} ≤ r_{j} + ε; GA dùng hàm phạt f + μ·(1/n)·Σ max(0, W_{j} − ε) với μ = 20.")
D.h2("3.5 Cấu hình và ngân sách")
D.table(["Thành phần", "Giá trị", "Lý do"], [
    ["Ngân sách", f"{EXPC['budget']:,} lần đánh giá f", "Bằng nhau cho RS, GA, SA"],
    ["Seed", "20 (test), 5 (tune), 10 (thí nghiệm phụ)", "Thuật toán ngẫu nhiên cần ≥ 10 seed"],
    ["SA", f"T0 = {sa['T0']}, chèn/đổi chỗ {sa['insertion_frac']:.0%}/{1 - sa['insertion_frac']:.0%}",
     f"Lưới 4 × 2 trên tập tune ({len(TSA)} cấu hình)"],
    ["GA", f"N = {ga['pop_size']}, pc = 0.9, pm = {ga['pm']}, k = 3, elite = 2",
     f"Lưới 3 × 3 trên tập tune ({len(TGA)} cấu hình)"],
    ["Luật online", "FIFO / SJF / SAF, không giữ chỗ", "Baseline sát thực tế"],
    ["CP-SAT", "60 s × 8 luồng; cùng thời gian (1 luồng); 300 s (n ≤ 50)", "Chuẩn chất lượng, cận dưới"],
], "Cấu hình và ngân sách thực nghiệm", widths=[2.2, 5.2, 4.6], font_size=20)

# ------------------------------------ 4. DỮ LIỆU & THIẾT KẾ TN ------------------------------------
D.h1("4. DỮ LIỆU VÀ THIẾT KẾ THỰC NGHIỆM")
D.h2("4.1 Dữ liệu và nguồn gốc")
D.p("Dữ liệu là **Alibaba PAI GPU Cluster Trace v2020** [1], [2]: log thật hai tháng (7–8/2020) của một cụm sản xuất hơn "
    "6,500 GPU, công bố kèm bài báo NSDI'22 và được phép dùng cho nghiên cứu với điều kiện trích dẫn. Tên job, người dùng "
    "đã được Alibaba băm (ẩn danh) và thời gian bị dịch một hằng số nhưng giữ giờ trong ngày (UTC+8). Bài làm dùng hai "
    "bảng pai_job_table và pai_task_table, tải từ link chính thức; SHA-256 khớp giá trị công bố. Tiền xử lý chạy lại "
    "trên máy thứ hai cho kết quả trùng từng byte, và script kiểm chứng độc lập (scripts/11_verify_data.py) đối chiếu "
    "4,825 job của 40 instance với hai bảng gốc: không có sai lệch.")
D.table(["Bước lọc", "Số job", "Còn lại"],
        [[r["Bước lọc"], f"{int(r['Số job']):,}", f"{r['Tỉ lệ còn lại (%)']:.1f}%"] for _, r in T1.iterrows()],
        "Quy trình làm sạch dữ liệu", widths=[6, 2, 1.6], width_frac=0.8, font_size=20)
D.h2("4.2 Tiền xử lý, sinh instance và chia tập")
D.p("Task được gộp thành job: g_{j} = Σ inst_num × plan_gpu, p_{j} = max(end_time) − min(start_time) của các task, r_{j} "
    "là thời điểm nộp. Một **instance** là n job đầu tiên của một pool GPU nộp từ 09:00 (UTC+8) của một ngày chọn ngẫu "
    "nhiên (seed 2026), bỏ job cần hơn 64 GPU. Tập dữ liệu được **chia theo thời gian** để tránh rò rỉ: **tune** (ngày "
    "6–20, 5 cửa sổ V100, n = 100) dùng để chỉnh tham số và **chọn phương pháp**; **test** (ngày 21–67, 10 cửa sổ) chỉ "
    "dùng một lần để xác nhận. Cửa sổ test rất đa dạng: G từ "
    f"{test.cap_gpus.min():.0f} đến {test.cap_gpus.max():.0f} GPU, thời gian đến kéo dài {test.arrival_span_h.min():.1f}–"
    f"{test.arrival_span_h.max():.1f} giờ, tổng tải {test.sum_gpu_hours.min():,.0f}–{test.sum_gpu_hours.max():,.0f} GPU-giờ "
    f"({APX_TAB['inst']}). Ngoài ra có 15 cửa sổ n = 25–400 (mở rộng) và 10 cửa sổ pool T4, P100 (tổng quát hóa).")
D.h2("4.3 Metric, protocol và môi trường")
D.bullets([
    "**Metric:** chờ TB W̄ (phút) và tỉ lệ so với SAF online/SAF + backfill (gộp các instance khác quy mô); phụ: chờ lớn "
    "nhất, chờ P95, JCT, runtime, CV giữa seed; khả thi kiểm tra bằng hàm **độc lập** với bộ giải mã.",
    "**Công bằng:** cùng instance, cùng bộ giải mã, cùng ngân sách 20,000 đánh giá, cùng máy; CP-SAT có cả cấu hình "
    "rộng rãi lẫn cùng thời gian. Seed cố định (numpy.random.default_rng).",
    "**Không rò rỉ:** tham số GA/SA và lựa chọn phương pháp chỉ dựa trên tập tune; tập test không tham gia quyết định.",
    "**Kiểm định:** Wilcoxon signed-rank ghép cặp theo instance [17], hiệu chỉnh Holm [18] cho 14 so sánh.",
    f"**Logging:** mỗi lần chạy một dòng trong results/runs/*.csv ({TOTAL_RUNS:,} lần chạy); best-so-far mỗi 100 đánh giá "
    "trong results/convergence; mọi bảng/hình sinh bởi scripts/09_analysis.py.",
    f"**Phần cứng:** Intel Core i5-12400F (6 lõi), RAM 16 GB, Windows 11, Python {ENV['python']}, NumPy {ENV['numpy']}, "
    f"Numba {ENV['numba']}, OR-Tools {ENV['ortools']}; runtime đo tuần tự trên máy rảnh. Các bước bổ sung (luật online, "
    f"chọn phương pháp trên tune, trade-off, CP-SAT chạy dài) chạy trên máy thứ hai ({ENV2['platform'].split('-')[0]}, "
    f"{ENV2['cpu_count']} vCPU); 39 lần chạy của thí nghiệm chính được chạy lại ở đó và trùng khớp đến từng chữ số.",
])

# ------------------------------------ 5. KẾT QUẢ ------------------------------------
D.h1("5. KẾT QUẢ")
D.h2("5.1 Chọn phương pháp trên tập tune")
vrows = []
for k in ["SAF", "SAF-online", "BEST-RULE", "RS", "GA", "SA", "CPSAT-eqtime"]:
    r = T12.loc[k]
    vrows.append([r["Phương pháp"], f"{r['Chờ TB (phút)']:.1f}", f"{r['Chờ / SAF online']:.3f}",
                  "–" if k == "BEST-RULE" else f"{int(r['Thắng luật tốt nhất (/5)'])}/5",
                  "–" if pd.isna(r["Hạng TB"]) else f"{r['Hạng TB']:.1f}"])
chosen = SUM["validation"]["chosen"]
lab = D.table(["Phương pháp", "Chờ TB (phút)", "Chờ / SAF online", "Thắng luật tốt nhất", "Hạng TB"], vrows,
              "Lựa chọn phương pháp trên tập tune (5 cửa sổ; RS/GA/SA: 5 seed)", widths=[3.6, 1.5, 1.6, 1.8, 1.2],
              font_size=20, highlight_rows=[5], width_frac=0.9)
D.p(f"{lab} là bước **quyết định**, thực hiện trước khi nhìn tập test. SA cho thời gian chờ thấp nhất "
    f"({T12.loc['SA', 'Chờ TB (phút)']:.1f} phút, {T12.loc['SA', 'Chờ / SAF online']:.2f} × SAF online), thắng luật tốt "
    f"nhất ở {int(T12.loc['SA', 'Thắng luật tốt nhất (/5)'])}/5 cửa sổ; GA đứng thứ hai. CP-SAT khi chỉ có cùng thời gian "
    f"còn kém luật online. Phương pháp được chọn: **{'SA' if chosen == 'SA' else chosen}**. Tham số của SA cũng chọn "
    f"trên tập này, nhưng SA rất ít nhạy (8 cấu hình cho tỉ lệ {TSA['mean'].min():.3f}–{TSA['mean'].max():.3f} so với "
    "SAF), nên ưu thế không đến từ việc khớp tham số.")
D.h2("5.2 Kết quả trên tập test")
order = ["FIFO-strict", "FIFO", "SJF", "SAF", "FIFO-online", "SJF-online", "SAF-online", "BEST-RULE", "RS", "GA", "SA",
         "CPSAT-eqtime", "CPSAT-60s"]
rows = []
for k in order:
    r = T3.loc[k]
    rows.append([r["Phương pháp"], f"{60 * r['Chờ TB (giờ)']:.1f}", f"{r['Chờ TB / SAF']:.3f}",
                 f"{r['Chờ TB / SAF online']:.3f}", f"{r['Chờ max (giờ)']:.2f}",
                 f"{r['CV giữa seed (%)']:.1f}%" if r["Số lần chạy"] > 10 else "–",
                 "–" if pd.isna(r["Hạng TB"]) else f"{r['Hạng TB']:.1f}", f"{r['Runtime TB (s)']:.2f}"])
lab_t = D.table(["Phương pháp", "Chờ TB (phút)", "Chờ / SAF+BF", "Chờ / SAF online", "Chờ max (giờ)", "CV seed",
                 "Hạng TB", "Runtime (s)"], rows,
                "Kết quả trên 10 cửa sổ test (trung bình qua cửa sổ; RS/GA/SA: 20 seed/cửa sổ)",
                widths=[3.3, 1.2, 1.2, 1.3, 1.2, 1.0, 1.0, 1.1], font_size=18, highlight_rows=[10],
                note="Luật tốt nhất (từng instance) chọn sau khi biết kết quả, không phải một phương pháp chạy được; hạng "
                     "TB không tính dòng này. Runtime: trung bình khi chạy song song 6 tiến trình.")
p_son, w_son, _ = pval("SA", "SAF online")
p_sbr, w_sbr, _ = pval("SA", "Luật tốt nhất (từng instance)")
p_sg, w_sg, md_sg = pval("SA", "GA")
p_oo, w_oo, _ = pval("SAF online", "SAF + backfill")
D.p(f"{lab_t} xác nhận lựa chọn ở tập tune (**CH1**). Trong các luật, phiên bản online mạnh hơn phiên bản qua SGS ở đa "
    f"số cửa sổ (SAF online {wait_min('SAF-online'):.1f} phút so với {wait_min('SAF'):.1f} phút của SAF + backfill; "
    f"FIFO online {wait_min('FIFO-online'):.1f} so với {wait_min('FIFO'):.1f} phút) vì SGS với thứ tự cố định giữ chỗ GPU "
    "cho cả job đến rất muộn, để GPU rảnh mà không dùng. Tuy vậy, không luật nào thắng mọi cửa sổ (SAF online tốt hơn "
    f"SAF + backfill ở {w_oo}/10 cửa sổ, Holm p {pstr(p_oo)}). So với baseline mạnh nhất, **SA giảm {red_on('SA'):.1f}% "
    f"thời gian chờ so với SAF online** và {red_best('SA'):.1f}% so với luật tốt nhất của từng cửa sổ, thắng "
    f"{w_son}/10 và {w_sbr}/10 cửa sổ (Holm p {pstr(max(p_son, p_sbr))}); GA giảm {red_on('GA'):.1f}%. So với SAF + "
    f"backfill (cùng bộ giải mã) mức giảm là {red_saf('SA'):.1f}% và so với FIFO + backfill là {red_fifo('SA'):.1f}%. SA "
    f"tốt hơn GA {abs(md_sg):.1f}% (trung vị, thắng {w_sg}/10, p {pstr(p_sg)}) – có ý nghĩa thống kê nhưng nhỏ. Mọi lịch "
    "của mọi phương pháp đều khả thi (vi phạm = 0).")
D.fig("F03_main_dotplot.png", "Thời gian chờ trung bình so với SAF + backfill (thang log). Chấm: trung bình 10 cửa sổ "
      "test; vạch: min–max giữa các cửa sổ", width_cm=12.5)
D.h2("5.3 Hội tụ, chi phí tính toán và độ ổn định")
lab = D.fig("F05_convergence.png", "Best-so-far theo số lần đánh giá: (a) trung bình 10 cửa sổ × 20 seed, chuẩn hóa theo "
            "SAF + backfill; (b) một cửa sổ, dải ±1 độ lệch chuẩn qua 20 seed", width_cm=16)
th = THR
D.p(f"{lab} cho thấy GA bắt đầu tốt hơn (quần thể đầu chứa nghiệm của luật) nhưng cải thiện chậm; SA vượt GA sau "
    f"khoảng {CROSS_MEAN:,} lần đánh giá (trung vị theo cửa sổ {CROSS_MED:,.0f}); RS chững lại sớm. Để đạt chất lượng mà "
    f"RS có sau 20,000 đánh giá, SA chỉ cần trung vị {th.loc['SA', 'evals_bang_RS_20k_trung_vi']:,.0f} đánh giá. SA "
    f"vào vùng 5% quanh nghiệm tốt nhất biết được ở {100 * th.loc['SA', 'ti_le_dat_5pct_best']:.0f}% lần chạy (GA "
    f"{100 * th.loc['GA', 'ti_le_dat_5pct_best']:.0f}%, RS {100 * th.loc['RS', 'ti_le_dat_5pct_best']:.0f}%). Độ ổn "
    f"định cao: CV giữa seed {t3('SA', 'CV giữa seed (%)'):.1f}% (SA), {t3('GA', 'CV giữa seed (%)'):.1f}% (GA); tỉ lệ "
    f"worst/best seed {t3('SA', 'Tỉ lệ best/worst seed'):.2f}; mọi lần chạy SA/GA đều tốt hơn SAF + backfill "
    f"({APX_FIG['F04']}). Chi phí: một lần chạy SA tốn {SA100:.2f} s, GA {GA100:.2f} s (đo tuần tự, n = 100).")
D.h2("5.4 So với lời giải chính xác CP-SAT")
cpl = T6c
opt = cpl[cpl.cp_status == "OPTIMAL"]
nonopt = cpl[cpl.cp_status != "OPTIMAL"]
p_cs, w_cs, md_cs = pval("CP-SAT (60 s)", "SA")
p_geq, w_geq, md_geq = pval("GA", "CP-SAT (cùng thời gian)")
D.p(f"Với 60 s × 8 luồng (khoảng {480 / SA100:,.0f} lần CPU-time của SA), CP-SAT chỉ tốt hơn SA {abs(md_cs):.1f}% "
    f"(trung vị, {w_cs}/10 cửa sổ, p {pstr(p_cs)}) và **không chứng minh được tối ưu** ở n = 100 vì cận dưới của nới lỏng "
    f"Cumulative rất lỏng. Khi chỉ có cùng thời gian với GA, CP-SAT kém GA {abs(md_geq):.0f}% (p {pstr(p_geq)}); CP-SAT 8 "
    f"luồng cần trung vị {np.nanmedian(CATCH):.1f} s mới bắt kịp chất lượng trung bình của GA (**CH2**). Chạy dài "
    f"{int(cpl.time_limit_s.iloc[0])} s trên {len(cpl)} cửa sổ n ≤ 50, CP-SAT chứng minh tối ưu {len(opt)}/{len(cpl)} "
    f"cửa sổ và SA tìm đúng nghiệm tối ưu ở {100 * opt.sa_hit_opt.mean():.0f}% số seed; ở {len(nonopt)} cửa sổ còn lại cận "
    f"dưới vẫn cách nghiệm {nonopt.cp_long_gap_pct.min():.0f}–{nonopt.cp_long_gap_pct.max():.0f}% trong khi SA chỉ kém "
    f"nghiệm tốt nhất biết được {nonopt.sa_gap_to_best_pct.mean():.2f}% ({APX_TAB['long']}).")
D.h2("5.5 Trade-off hiệu quả – công bằng")
lab = D.fig("F14_tradeoff.png", "Mặt trade-off giữa chờ trung bình (trục tung, log) và chờ lớn nhất trên 3 cửa sổ mà SAF "
            "\"bỏ đói\" mạnh nhất; GA dùng hàm phạt, CP-SAT dùng ràng buộc cứng W_{j} ≤ ε", width_cm=16)
cp = T11[T11.method == "CPSAT-eps"]
st = cp["status"].fillna("")
ga_e = T11[(T11.method == "GA") & T11.eps_frac.notna()]
g_by = ga_e.groupby("eps_frac").feasible_rate.mean()
lex = []
for inst in dict.fromkeys(T11.instance):
    d = T11[T11.instance == inst]
    mm = d[d.method == "CPSAT-minmax"].iloc[0]
    c0 = d[(d.method == "CPSAT-eps") & (d.eps_frac == 0.0)]
    g0 = d[(d.method == "GA") & d.eps_frac.isna()].iloc[0]
    saf = d[d.method == "SAF"].iloc[0]
    if len(c0) and c0.status.iloc[0] in ("OPTIMAL", "FEASIBLE"):
        lex.append((inst, mm.avg_wait_h, c0.avg_wait_h.iloc[0], mm.max_wait_h, g0.avg_wait_h, g0.max_wait_h,
                    saf.max_wait_h))
red_lex = [100 * (1 - b / a) for _, a, b, *_ in lex]
price = [b / g for _, _, b, _, g, *_ in lex]
better_max = sum(int(gm < sm) for *_, gm, sm in lex)
D.p(f"{lab} trả lời **CH3**. Hai đầu mút của mỗi cửa sổ là lịch hiệu quả nhất (không ràng buộc) và lịch công bằng nhất "
    "(CP-SAT cực tiểu chờ lớn nhất, chứng minh tối ưu, cho W^{*}_{max}). Lưới ε được neo giữa hai đầu mút, "
    "ε = W^{*}_{max} + frac·(W_{max}(SAF) − W^{*}_{max}), nên mọi mức ε đều khả thi; CP-SAT tìm được nghiệm ở "
    f"{int(st.isin(['OPTIMAL', 'FEASIBLE']).sum())}/{len(cp)} mức. Công bằng có giá: ở mức ε = W^{{*}}_{{max}}, chờ TB "
    f"gấp {min(price):.1f}–{max(price):.1f} lần lịch hiệu quả nhất. Nhưng nếu chỉ cực tiểu chờ-max thì còn tệ hơn: tối ưu "
    "theo thứ tự (trước chờ-max, sau chờ TB) giảm chờ TB "
    f"{min(red_lex):.0f}–{max(red_lex):.0f}% ở **cùng** chờ-max – cực tiểu chờ-max có rất nhiều nghiệm. GA + hàm phạt "
    f"thỏa ràng buộc ở {100 * ga_e.feasible_rate.mean():.0f}% số lần chạy, giảm từ {100 * g_by.iloc[-1]:.0f}% khi ε rộng "
    f"xuống {100 * g_by.iloc[0]:.0f}% khi ε = W^{{*}}_{{max}}: hàm phạt kém ràng buộc cứng khi miền khả thi hẹp. Không ràng "
    f"buộc, lịch GA đã có chờ lớn nhất thấp hơn SAF + backfill ở {better_max}/{len(lex)} cửa sổ.")

# ------------------------------------ 6. THẢO LUẬN ------------------------------------
D.h1("6. THẢO LUẬN")
D.h2("6.1 Vì sao tối ưu thắng luật điều phối")
D.p(f"Trên cửa sổ {IT['instance'].replace('test_V100_n100_', '')} (G = {IT['cap_gpus']:.0f} GPU), mức dùng GPU chạm trần "
    "G trong đợt dồn job từ khoảng giờ thứ 2 đến giờ thứ 6: **ràng buộc năng lực (2.3) active** trong giai đoạn nghẽn; "
    f"với lịch GA, {IT['release_active_ga']}/100 job bắt đầu đúng lúc đến – **ràng buộc (2.2) active** "
    f"({APX_FIG['F07']}). SAF xếp từng job theo diện tích nên đẩy cả một nhóm job lớn đến gần nhau xuống cuối; mục tiêu "
    "đếm mỗi job như nhau nên để cả nhóm cùng chờ rất \"đắt\". Tìm kiếm trên hoán vị tìm ra thứ tự phản trực giác – cho "
    "nhóm này chạy ngay, đổi lại vài job ngắn chờ một chút – và giảm chờ TB từ "
    f"{IT['wait_saf_min']:.1f} xuống {IT['wait_ga_min']:.1f} phút ({APX_FIG['F08']}). Một luật xếp hạng từng job riêng "
    "lẻ không biểu diễn được kiểu đánh đổi \"theo nhóm\" này.")
D.h2("6.2 Độ bền và các trường hợp thất bại")
lab = D.fig("F11_robustness.png", "(a) Chờ TB khi bộ lập lịch chỉ biết thời lượng ước lượng p̂ = p·e^{σz} (chuẩn hóa theo "
            "SAF + backfill biết chính xác); (b) chờ TB theo năng lực cụm G = κ·U_{peak}", width_cm=16)
sig = sorted(T8a.sigma.unique())
sa_lose = [x for x in sig if na(x, "SA") >= na(x, "SAF-online")]
ga_lose = [x for x in sig if na(x, "GA") >= na(x, "SAF-online")]
D.p(f"**Sai số dự báo thời lượng** ({lab}a, **CH4**). Bộ lập lịch chỉ thấy p̂_{{j}} = p_{{j}}·exp(σz), z ~ N(0, 1); lịch "
    f"được thực thi với thời lượng thật. Với σ = 0.3, SA vẫn tốt hơn SAF online dùng cùng thông tin sai "
    f"{100 * (1 - na(0.3, 'SA') / na(0.3, 'SAF-online')):.0f}%. Nhưng luật online bền hơn nhiều: từ σ = 0 đến 1, SAF "
    f"online chỉ tăng từ {na(0.0, 'SAF-online'):.2f} lên {na(1.0, 'SAF-online'):.2f}, còn SA tăng từ {na(0.0, 'SA'):.2f} "
    f"lên {na(1.0, 'SA'):.2f}. **Trường hợp thất bại:** "
    + (f"ở σ = {sa_lose[0]:g}, SA kém SAF online; " if sa_lose else "")
    + (f"với GA, điểm hòa vốn đến từ σ = {ga_lose[0]:g}. " if ga_lose else "")
    + "Lý do: luật online chỉ dùng p̂ để xếp hạng các job đang chờ, còn bộ tối ưu dùng p̂ để sắp đặt cả cửa sổ. Đánh giá "
    "GA/SA ở thí nghiệm này còn lạc quan (lịch được giải mã lại bằng SGS với thời lượng thật).")
D.p(f"**Độ chặt ràng buộc năng lực** ({lab}b). SA có chờ TB thấp nhất ở mọi κ = 0.3–0.9. So với SAF online, SA giảm "
    f"{100 * (1 - nb(0.3, 'SA', 'ratio_safon')):.0f}% khi rất thiếu GPU (κ = 0.3) và thắng "
    f"{int(nb(0.7, 'SA', 'thang_SAF_online'))}/10 cửa sổ đến κ = 0.7; khi cụm gần đủ GPU (κ = 0.9), luật online đã gần "
    f"tối ưu (chờ TB {60 * nb(0.9, 'SAF-online'):.1f} phút) và SA chỉ thắng {int(nb(0.9, 'SA', 'thang_SAF_online'))}/10 "
    f"cửa sổ ({APX_TAB['cap']}). Thứ hạng giữa các luật còn đảo chiều theo tải: ở κ = 0.9, FIFO + backfill "
    f"({60 * nb(0.9, 'FIFO'):.1f} phút) tốt hơn SAF + backfill ({60 * nb(0.9, 'SAF'):.1f} phút).")
D.h2("6.3 Tổng quát hóa và khả năng mở rộng")
winT4 = T7[(T7.pool == "T4") & (T7.mkey == "SA")].iloc[0]
winP = T7[(T7.pool == "P100") & (T7.mkey == "SA")].iloc[0]
sa_lo = float(T6[(T6.n == T6.n.min()) & (T6.mkey == "SA")].ratio_saf.iloc[0])
sa_hi = float(T6[(T6.n == T6.n.max()) & (T6.mkey == "SA")].ratio_saf.iloc[0])
_sm = pd.read_csv(RUNS / "scale_meta.csv")
_sc = pd.read_csv(RUNS / "scale_cpsat.csv").set_index("instance")
_v = _sm[_sm.method == "SA"].groupby(["n", "instance"]).avg_wait_h.mean().reset_index()
_v["r"] = _v.avg_wait_h / _v.instance.map(_sc.avg_wait_h)
SA_CP_N = _v.groupby("n").r.mean()
D.p("Không chỉnh lại tham số, SA đạt tỉ lệ "
    f"{g7('T4', 'SA', 'ratio_safon'):.2f} (T4, suy luận) và {g7('P100', 'SA', 'ratio_safon'):.2f} (P100) so với SAF online, "
    f"tốt hơn cả 7 luật ở {int(winT4.thang_moi_luat)}/5 cửa sổ T4 (+{int(winT4.hoa_luat_tot_nhat)} hòa) và "
    f"{int(winP.thang_moi_luat)}/5 cửa sổ P100; luật tốt nhất thì đổi theo pool ({APX_TAB['gen']}). Về quy mô, chi phí "
    f"một lần giải mã tăng từ {float(TM[TM.n == 25].decode_us.iloc[0]):.0f} µs (n = 25) lên "
    f"{float(TM[TM.n == 400].decode_us.iloc[0]):.0f} µs (n = 400), đúng bậc O(n²), một lần chạy SA vẫn chỉ "
    f"{tm(400, 'SA'):.1f} s. Ở ngân sách cố định, lợi ích so với SAF + backfill tăng theo n (SA/SAF {sa_lo:.2f} → "
    f"{sa_hi:.2f}), nhưng từ n = 200 CP-SAT 60 s lại tốt hơn SA {100 * (SA_CP_N.loc[200] - 1):.0f}–"
    f"{100 * (SA_CP_N.loc[400] - 1):.0f}%: ngân sách cần tăng theo n ({APX_TAB['scal']}).")
D.h2("6.4 Độ nhạy tham số và ablation")
ga_full, _ = t9("GA-full")
ga_nocx, p_nocx = t9("GA-nocx")
ga_noel, p_noel = t9("GA-noelite")
ga_nose, p_nose = t9("GA-noseed")
sa_full, _ = t9("SA-full")
hc, p_hc = t9("HC (T0=0)")
sa20, sart20 = t10("SA", 20000)
sa40, sart40 = t10("SA", 40000)
sa25, sart25 = t10("SA", 2500)
D.p(f"Trên tập tune, 9 cấu hình GA cho tỉ lệ {TGA['mean'].min():.3f}–{TGA['mean'].max():.3f} và 8 cấu hình SA chỉ "
    f"{TSA['mean'].min():.3f}–{TSA['mean'].max():.3f} so với SAF: cả hai **ít nhạy** với tham số ({APX_FIG['F12']}). "
    f"Ablation ({APX_TAB['abl']}): bỏ elitism làm GA kém đi rõ nhất ({ga_noel:.3f} so với {ga_full:.3f}, p = "
    f"{p_noel:.3f}), bỏ gieo nghiệm luật cũng vậy ({ga_nose:.3f}, p = {p_nose:.3f}); ngược lại bỏ lai ghép OX còn tốt hơn "
    f"chút ({ga_nocx:.3f}, p = {p_nocx:.3f}), và bỏ ủ nhiệt (leo đồi, T_{{0}} = 0) cho kết quả tương đương SA ({hc:.3f} so "
    f"với {sa_full:.3f}, p = {p_hc:.2f}): giá trị nằm ở **biểu diễn + bộ giải mã + láng giềng**, không ở cơ chế phức tạp. "
    f"Tăng ngân sách gấp đôi (20k → 40k) chỉ cải thiện SA từ {sa20:.3f} xuống {sa40:.3f} nhưng gấp đôi thời gian; chỉ "
    f"2,500 đánh giá (~{1000 * sart25:.0f} ms) đã đạt {sa25:.3f}.")
D.h2("6.5 Hạn chế và mối đe dọa đến tính hợp lệ")
D.bullets([
    f"**Offline:** SA biết trước job đến trong cửa sổ, nên mức giảm ~{red_on('SA'):.0f}% so với luật online là cận trên; "
    "muốn tách phần do tối ưu và phần do biết trước tương lai cần SA online theo cửa sổ trượt.",
    "**Dự báo thời lượng:** thí nghiệm sai số dùng nhiễu log-normal độc lập và còn lạc quan cho GA/SA (Mục 6.2).",
    "**Mô hình cụm:** G chuẩn hóa theo κ; cụm trống ở đầu cửa sổ; GPU lẻ coi như chia liên tục; pool đồng nhất, chưa "
    "đặt job theo máy (8 GPU/máy); mọi job có trọng số như nhau.",
    "**Bằng chứng tối ưu:** cận dưới CP-SAT lỏng nên khoảng cách tối ưu thật chỉ biết ở cửa sổ nhỏ; dữ liệu đến từ một "
    "công ty, một giai đoạn.",
])

# ------------------------------------ 7. KẾT LUẬN ------------------------------------
D.h1("7. KẾT LUẬN")
D.p(f"**Nghiệm được chọn: Simulated Annealing** trên biểu diễn hoán vị + Serial SGS, với T_{{0}} = {sa['T0']}, phép "
    f"chèn/đổi chỗ {sa['insertion_frac']:.0%}/{1 - sa['insertion_frac']:.0%}, ngân sách {EXPC['budget']:,} đánh giá "
    f"(khoảng {SA100:.1f} s cho 100 job; 2,500–5,000 đánh giá khi cần lập lịch lại nhanh). **Vì sao:** SA tốt nhất trên "
    f"tập tune – nơi đưa ra quyết định – và tập test xác nhận: giảm {red_on('SA'):.1f}% thời gian chờ so với SAF online, "
    f"{red_best('SA'):.1f}% so với luật tốt nhất của từng cửa sổ, thắng 10/10 cửa sổ (Holm p "
    f"{pstr(max(p_son, p_sbr))}), ổn định (CV {t3('SA', 'CV giữa seed (%)'):.1f}%), mọi lịch khả thi, chỉ kém CP-SAT 60 s "
    f"× 8 luồng {abs(md_cs):.1f}% với chi phí nhỏ hơn khoảng 1,000 lần, và tìm đúng tối ưu trên các cửa sổ nhỏ được "
    "chứng minh. **Điều kiện áp dụng** theo kịch bản:")
D.table(["Kịch bản vận hành", "Khuyến nghị", "Bằng chứng"], [
    ["Cụm nghẽn (κ ≤ 0.7), dự báo thời lượng tốt (σ ≤ 0.3)", "SA tái tối ưu hàng đợi định kỳ",
     f"−{red_on('SA'):.0f}% so với SAF online (κ = 0.5); −{100 * (1 - na(0.3, 'SA') / na(0.3, 'SAF-online')):.0f}% ở "
     "σ = 0.3"],
    ["Dự báo thời lượng sai nhiều (σ ≈ 1)", "SAF online",
     f"SAF online {na(1.0, 'SAF-online'):.2f} so với SA {na(1.0, 'SA'):.2f} (× SAF biết chính xác)"],
    ["Cụm gần đủ GPU (κ ≈ 0.9)", "SAF online (đơn giản, đủ tốt)",
     f"chờ TB {60 * nb(0.9, 'SAF-online'):.1f} phút; SA chỉ thắng {int(nb(0.9, 'SA', 'thang_SAF_online'))}/10 cửa sổ"],
    ["Cần SLA về chờ lớn nhất", "CP-SAT với ràng buộc W_{j} ≤ ε, tối ưu theo thứ tự",
     f"{int(st.isin(['OPTIMAL', 'FEASIBLE']).sum())}/{len(cp)} mức ε có nghiệm; GA + phạt chỉ thỏa "
     f"{100 * ga_e.feasible_rate.mean():.0f}%"],
    ["Cửa sổ lớn (n ≥ 200)", "SA với ngân sách tăng theo n",
     f"SA/CP-SAT = {SA_CP_N.loc[400]:.2f} ở n = 400 khi giữ 20k đánh giá"],
], "Quyết định theo kịch bản", widths=[3.6, 3.0, 4.4], font_size=19, left_cols=[1, 2])
D.p("Hướng tiếp theo: chạy SA online theo cửa sổ trượt và so trực tiếp với luật online; kết hợp mô hình dự báo thời "
    "lượng [21]; thêm ràng buộc đặt job lên máy. Toàn bộ mã nguồn, dữ liệu đã xử lý, log và cách chạy lại ở "
    f"<{GH}> (tag {TAG}).")

# ------------------------------------ PHỤ LỤC ------------------------------------
D.h1_plain("PHỤ LỤC")
D.ch, D.nfig, D.ntab, D.neq = "PL", 0, 0, 0
D.h2("Phụ lục A. Kho mã GitHub, phiên bản nộp và cách chạy lại")
D.p(f"**Repository (public):** <{GH}>  ·  **Phiên bản nộp:** tag/release {TAG}.", noindent=True)
lab = D.table(["Thư mục / file", "Nội dung"], [
    ["README.md", "Bài toán, formulation, phương pháp, kết quả chính, cách chạy, hạn chế, công cụ hỗ trợ"],
    ["src/gpusched/", "Lõi: Serial SGS và lập lịch online (Numba), RS/GA/SA, CP-SAT, chạy thực nghiệm, kiểm tra ràng buộc"],
    ["scripts/00–11", "Tải + kiểm tra dữ liệu, tinh chỉnh, chọn phương pháp, các thí nghiệm, phân tích, kiểm chứng dữ liệu"],
    ["configs/", "Ngân sách, seed, lưới tham số (experiments.json), tham số đã chỉnh (tuned.json), thông tin dự án"],
    ["data/", "README.md (nguồn, schema, tiền xử lý), processed/ (job sạch + 40 instance); dữ liệu gốc tải bằng script"],
    ["results/", "runs/ (mỗi dòng một lần chạy), convergence/, tables/, figures/, logs/ (+ môi trường)"],
    ["notebooks/, tests/", "Notebook minh họa end-to-end; kiểm thử tính đúng của bộ giải mã và luật online"],
    ["report/, slides/, demo/", "Báo cáo, slide (sinh từ kết quả), demo Streamlit và demo dòng lệnh"],
], "Cấu trúc repository", widths=[2.6, 9.4], font_size=20, left_cols=[1])
assert lab == APX_TAB["repo"], lab
D.bullets([
    "Cài đặt: Python 3.12, `pip install -r requirements.txt`. Dữ liệu: `python scripts/00_download_data.py` (kiểm tra "
    "SHA-256) rồi `python scripts/01_prepare_data.py`.",
    "Chạy toàn bộ: `./run_all.sh` (Linux/macOS) hoặc `run_all.ps1` (Windows), khoảng 1.5 giờ trên CPU 6 lõi.",
    "Kiểm chứng: `python tests/test_correctness.py` và `python scripts/11_verify_data.py`. Demo: `streamlit run "
    "demo/app.py` hoặc `python demo/quick_demo.py`.",
])
D.h2("Phụ lục B. Cấu hình và khối lượng thực nghiệm")
lab = D.table(["Thí nghiệm", "Script", "Số lần chạy", "Kết quả thô"], RUN_ROWS,
              "Khối lượng thực nghiệm (mọi lần chạy đều được lưu)", widths=[3.4, 3.2, 1.5, 3.9], font_size=19)
assert lab == APX_TAB["runs"], lab
cfg_show = {"budget": EXPC["budget"], "log_every": EXPC["log_every"], "GA (tuned)": TUNED["GA"],
            "SA (tuned)": TUNED["SA"], "main": EXPC["main"], "robustness": EXPC["robustness"],
            "budget_sensitivity": EXPC["budget_sensitivity"],
            "scalability": {k: EXPC["scalability"][k] for k in ("cpsat_time_limit", "cpsat_long_time_limit",
                                                                 "cpsat_long_max_n")},
            "tradeoff": {k: EXPC["tradeoff"][k] for k in ("mu", "eps_fracs", "cpsat_time_limit")}}
D.code([f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in cfg_show.items()],
       title="configs/experiments.json + configs/tuned.json (rút gọn)")
D.h2("Phụ lục C. Mã giả")
D.code([
    "SGS(π, r, p, g, G):                        # trả về thời điểm bắt đầu S",
    "  profile ← {[0, ∞): 0}                      # mức dùng GPU theo thời gian (bậc thang)",
    "  for j in π:",
    "      t ← r[j]",
    "      while ∃ đoạn s giao [t, t+p[j]) có usage(s) + g[j] > G:",
    "          t ← điểm cuối của đoạn đầu tiên bị vượt",
    "      S[j] ← t;  profile[t, t+p[j]) += g[j]",
    "  return S",
], title="Thuật toán 1 – Serial SGS (O(n²))")
D.code([
    "SA(B, T0, ratio = 1e-3):",
    "  π ← π_SAF;  α ← ratio^(1/B);  T ← T0",
    "  for it = 1 .. B−1:",
    "      π' ← chèn hoặc đổi chỗ (π)              # hai vị trí ngẫu nhiên",
    "      Δ ← (f(π') − f(π)) / max(f(π), 1)        # thay đổi tương đối",
    "      if Δ ≤ 0 or U(0,1) < exp(−Δ/T):  π ← π'",
    "      cập nhật best;  T ← α·T",
    "  return best",
], title=f"Thuật toán 2 – Simulated Annealing (T0 = {sa['T0']})")
D.code([
    "GA(B, N, pc, pm, k, elite):",
    "  P ← {π_FIFO, π_SJF, π_SAF} ∪ (N−3 hoán vị ngẫu nhiên)",
    "  while số lần đánh giá < B:",
    "      for i = 1 .. N − elite:",
    "          cha, mẹ ← tournament(P, k) × 2",
    "          con ← OX(cha, mẹ) với xác suất pc, ngược lại con ← cha",
    "          với xác suất pm: con ← chèn hoặc đổi chỗ(con)",
    "      P ← elite cá thể tốt nhất của P ∪ các con",
    "  return π tốt nhất từng gặp",
], title=f"Thuật toán 3 – GA (N = {ga['pop_size']}, pm = {ga['pm']})")
D.code([
    "ONLINE(rule, r, p, g, G):                  # rule ∈ {FIFO, SJF, SAF}",
    "  t ← min r",
    "  while còn job chưa xếp:",
    "      free ← G − Σ g[j] của các job đang chạy tại t",
    "      for j in các job ĐÃ ĐẾN chưa xếp, theo thứ tự rule:",
    "          if g[j] ≤ free:  S[j] ← t;  free ← free − g[j]",
    "      t ← sự kiện kế tiếp (job đến hoặc kết thúc)",
    "  return S",
], title="Thuật toán 4 – Luật online (không giữ chỗ, không biết job tương lai)")
D.h2("Phụ lục D. Bảng bổ sung")
t1b_rows = []
for gt in ["MISC", "T4", "P100", "V100", "V100M32"]:
    if gt in T1b.index:
        r = T1b.loc[gt]
        t1b_rows.append([gt, f"{int(r['so_job']):,}", f"{r['trung_vi_thoi_luong_phut']:.1f}",
                         f"{r['p90_thoi_luong_gio']:.1f}", f"{r['gpu_tb']:.2f}", f"{100 * r['ti_le_nhieu_gpu']:.0f}%"])
lab = D.table(["Loại GPU", "Số job", "Trung vị p (phút)", "P90 p (giờ)", "GPU TB/job", "Job > 1 GPU"], t1b_rows,
              "Thống kê dữ liệu sạch theo loại GPU (MISC = GPU đời cũ)", widths=[1.6, 1.6, 1.8, 1.5, 1.5, 1.5],
              font_size=19)
assert lab == APX_TAB["gpu"], lab
irows = [[r["name"].replace("test_V100_n100_", ""), f"{r['cap_gpus']:.0f}", f"{r['u_peak_pct'] / 100:.0f}",
          f"{r['arrival_span_h']:.1f}", f"{r['sum_gpu_hours']:,.0f}", f"{r['median_p_s'] / 60:.1f}",
          f"{r['max_g_pct'] / 100:.0f}"] for _, r in test.iterrows()]
lab = D.table(["Cửa sổ", "G (GPU)", "U_{peak} (GPU)", "Thời gian đến (giờ)", "Tổng GPU-giờ", "Trung vị p (phút)",
               "g_{max} (GPU)"], irows, "10 cửa sổ test (pool V100, n = 100, κ = 0.5)",
              widths=[1.4, 1.2, 1.4, 1.7, 1.6, 1.7, 1.4], font_size=19)
assert lab == APX_TAB["inst"], lab


def _mins(cell):
    s = str(cell)
    if "±" in s:
        a, b = s.split("±")
        return f"{60 * float(a):.1f} ± {60 * float(b):.1f}"
    try:
        return f"{60 * float(s):.1f}"
    except ValueError:
        return s


short = {"SAF online": "SAF onl.", "SJF online": "SJF onl.", "FIFO online": "FIFO onl.", "SAF + backfill": "SAF+BF",
         "SJF + backfill": "SJF+BF", "FIFO + backfill": "FIFO+BF", "FIFO (không backfill)": "FIFO"}
prow = []
for _, r in T4.iterrows():
    prow.append([r["instance"].replace("test_V100_n100_", ""), f"{r['G (GPU)']:.0f}",
                 *[_mins(r[k]) for k in ["SAF + backfill", "SAF online"]],
                 f"{_mins(r['Luật tốt nhất (từng instance)'])} ({short.get(r['Luật tốt nhất là'], r['Luật tốt nhất là'])})",
                 *[_mins(r[k]) for k in ["Random Search", "GA", "SA", "CP-SAT (60 s)"]],
                 f"{60 * r['Cận dưới CP-SAT (giờ)']:.1f}"])
lab = D.table(["Cửa sổ", "G", "SAF+BF", "SAF online", "Luật tốt nhất", "RS", "GA", "SA", "CP-SAT 60s", "Cận dưới"],
              prow, "Chờ TB (phút) theo cửa sổ test: trung bình ± độ lệch chuẩn qua 20 seed",
              widths=[0.8, 0.6, 1.0, 1.0, 1.7, 1.6, 1.6, 1.6, 1.1, 1.0], font_size=17,
              note="CP-SAT 60 s đều dừng ở trạng thái FEASIBLE (chưa chứng minh tối ưu).")
assert lab == APX_TAB["per"], lab
grows = []
for pool, name in [("V100 (test)", "V100 – huấn luyện (10)"), ("T4", "T4 – suy luận (5)"), ("P100", "P100 (5)")]:
    w = T7[(T7["pool"] == pool) & (T7["mkey"] == "SA")].iloc[0]
    grows.append([name] + [f"{g7(pool, m):.3f}" for m in ["FIFO", "SJF", "SAF-online", "RS", "GA", "SA", "CPSAT-60s"]]
                 + [f"{int(w.thang_moi_luat)}/{int(w.so_instance)}"
                    + (f" (+{int(w.hoa_luat_tot_nhat)} hòa)" if int(w.hoa_luat_tot_nhat) else "")])
lab = D.table(["Pool", "FIFO+BF", "SJF+BF", "SAF online", "RS", "GA", "SA", "CP-SAT", "SA thắng mọi luật"], grows,
              "Tổng quát hóa: tỉ lệ chờ TB so với SAF + backfill theo pool (tham số giữ nguyên từ V100)",
              widths=[2.8, 1.1, 1.1, 1.2, 1.0, 1.0, 1.0, 1.1, 1.7], font_size=18,
              note="CP-SAT: 60 s trên V100, 30 s trên T4/P100 (8 luồng).")
assert lab == APX_TAB["gen"], lab
_cap = pd.read_csv(RUNS / "robustness.csv")
crows = []
for k in sorted(T8b.kappa.unique()):
    capk = _cap[(_cap.exp == "capacity") & (_cap.kappa == k)].cap_gpus.mean()
    crows.append([f"κ = {k:g} (G ≈ {capk:.0f} GPU)"]
                 + [f"{60 * nb(k, m):.1f}" for m in ["FIFO", "SJF", "SAF", "SAF-online", "GA", "SA"]]
                 + [f"{100 * (1 - nb(k, 'SA', 'ratio_safon')):.0f}% ({int(nb(k, 'SA', 'thang_SAF_online'))}/10)"])
lab = D.table(["Năng lực", "FIFO+BF", "SJF+BF", "SAF+BF", "SAF online", "GA", "SA", "SA so với SAF online (thắng)"],
              crows, "Chờ TB (phút) theo độ chặt ràng buộc năng lực (10 cửa sổ test)",
              widths=[2.9, 1.1, 1.1, 1.1, 1.2, 1.0, 1.0, 2.2], font_size=18)
assert lab == APX_TAB["cap"], lab
srows = []
for n in sorted(T6.n.unique()):
    s = T6[T6.n == n].set_index("mkey")
    b = T6b[T6b.n == n].iloc[0]
    srows.append([str(n), f"{float(TM[TM.n == n].decode_us.iloc[0]):.0f}", f"{tm(n, 'SA'):.2f}",
                  f"{s.loc['GA', 'ratio_saf']:.3f}", f"{s.loc['SA', 'ratio_saf']:.3f}",
                  f"{s.loc['SA', 'ratio_safon']:.3f}", f"{s.loc['CPSAT-60s', 'ratio_saf']:.3f}",
                  f"{SA_CP_N.loc[n]:.3f}", f"{int(b.cp_optimal)}/3; gap {100 * b.cp_gap:.0f}%"])
lab = D.table(["n", "Giải mã (µs)", "SA (s)", "GA / SAF", "SA / SAF", "SA / SAF online", "CP-SAT / SAF", "SA / CP-SAT",
               "CP-SAT 60 s tối ưu; gap"], srows, "Khả năng mở rộng theo số job n (3 cửa sổ mỗi n; ngân sách 20,000)",
              widths=[0.7, 1.2, 0.9, 1.1, 1.1, 1.3, 1.3, 1.3, 2.1], font_size=18)
assert lab == APX_TAB["scal"], lab
lrows = [[r.instance.replace("scale_V100_", ""), r.cp_status, f"{60 * r.cp_long_wait_h:.2f}",
          f"{60 * r.cp_long_bound_h:.2f}", f"{r.cp_long_gap_pct:.0f}%", f"{60 * r.sa_mean_h:.2f}",
          "–" if pd.isna(r.sa_hit_opt) else f"{100 * r.sa_hit_opt:.0f}%", f"{r.sa_gap_to_best_pct:.2f}%"]
         for r in T6c.itertuples()]
lab = D.table(["Cửa sổ", "CP-SAT", "Nghiệm (phút)", "Cận dưới (phút)", "Gap CP-SAT", "SA TB (phút)", "SA đúng tối ưu",
               "SA − best"], lrows, f"CP-SAT chạy dài ({int(T6c.time_limit_s.iloc[0])} s × 8 luồng) trên cửa sổ n ≤ 50",
              widths=[1.8, 1.5, 1.4, 1.4, 1.2, 1.3, 1.4, 1.2], font_size=18)
assert lab == APX_TAB["long"], lab
names = {"GA-full": "GA đầy đủ", "GA-noseed": "GA – bỏ gieo nghiệm luật", "GA-nocx": "GA – bỏ lai ghép OX",
         "GA-noelite": "GA – bỏ elitism", "SA-full": "SA đầy đủ", "SA-noseed": "SA – khởi tạo ngẫu nhiên",
         "HC (T0=0)": "SA – bỏ ủ nhiệt (leo đồi)"}
arows = [[names.get(v, v), f"{T9.loc[v, 'mean']:.4f}", f"{T9.loc[v, 'cv_seed_pct']:.1f}%",
          "–" if pd.isna(T9.loc[v, "p_vs_full"]) else f"{T9.loc[v, 'p_vs_full']:.3f}"] for v in T9.index]
lab = D.table(["Biến thể", "Chờ / SAF+BF", "CV seed", "p (so với bản đầy đủ)"], arows,
              "Ablation trên 10 cửa sổ test × 10 seed (Wilcoxon ghép cặp)", widths=[4.2, 1.6, 1.4, 2.2], font_size=19,
              width_frac=0.8)
assert lab == APX_TAB["abl"], lab
brows = []
for b in sorted(T10.budget.unique()):
    brows.append([f"{int(b):,}"] + [f"{t10(m, b)[0]:.3f}" for m in ["GA", "SA"]]
                 + [f"{t10(m, b)[1]:.2f}" for m in ["GA", "SA"]])
lab = D.table(["Ngân sách", "GA (chờ / SAF)", "SA (chờ / SAF)", "GA (s)", "SA (s)"], brows,
              "Chất lượng và thời gian theo ngân sách đánh giá (10 cửa sổ test × 10 seed)",
              widths=[1.6, 1.8, 1.8, 1.3, 1.3], font_size=19, width_frac=0.75)
assert lab == APX_TAB["budget"], lab
D.h2("Phụ lục E. Hình bổ sung")
apx_figs = [
    ("F00", "F00_pipeline.png", "Pipeline: dữ liệu thật → instance → bộ tối ưu ↔ bộ giải mã SGS → kiểm tra ràng buộc → "
     "đánh giá", 16),
    ("F01", "F01_data_overview.png", "Đặc trưng dữ liệu: (a) ECDF thời lượng, (b) số GPU yêu cầu, (c) nhịp nộp job theo "
     "giờ (UTC+8)", 16.5),
    ("F04", "F04_main_boxplot.png", "Phân bố tỉ lệ chờ/SAF + backfill của từng lần chạy (10 cửa sổ test × 20 seed)", 14),
    ("F06", "F06_cpsat_anytime.png", "CP-SAT theo thời gian: nghiệm tốt nhất và cận dưới, so với GA và SAF", 15),
    ("F07", "F07_usage_profile.png", f"Hồ sơ dùng GPU trên cửa sổ {IT['instance']} (G = {IT['cap_gpus']:.0f} GPU): "
     "SAF + backfill và GA", 14),
    ("F08", "F08_job_timeline.png", "Timeline từng job: đoạn đỏ là thời gian chờ – SAF + backfill so với GA", 15),
    ("F09", "F09_scalability.png", "(a) Runtime một lần chạy theo n (log–log); (b) chất lượng ở ngân sách cố định", 16),
    ("F10", "F10_generalization.png", "Tổng quát hóa sang pool T4, P100 (tham số giữ nguyên)", 14),
    ("F12", "F12_sensitivity.png", "Độ nhạy tham số trên tập tune (5 cửa sổ × 5 seed): tỉ lệ chờ/SAF", 12.5),
    ("F13", "F13_ablation_budget.png", "(a) Ablation GA/SA; (b) chất lượng theo ngân sách đánh giá", 16),
]
for key, path, cap, w in apx_figs:
    lab = D.fig(path, cap, width_cm=w)
    assert lab == APX_FIG[key], (lab, key)
D.h2("Phụ lục F. Công cụ hỗ trợ (AI assistance)")
D.p("Bài làm có sử dụng trợ lý AI **Claude (Anthropic, qua Claude Code)** để hỗ trợ viết và rà soát mã nguồn, đối chiếu "
    "sản phẩm với đề bài, bổ sung baseline online và bước chọn phương pháp trên tập tune, viết kiểm thử và script kiểm "
    "chứng dữ liệu, soạn thảo báo cáo, slide và README. Sinh viên chịu trách nhiệm toàn bộ về tính đúng, nguồn dữ liệu "
    "và khả năng giải thích. Các bước kiểm chứng có trong repository: kiểm thử tính đúng (tests/test_correctness.py), "
    "đối chiếu dữ liệu với trace gốc (scripts/11_verify_data.py), chạy lại thực nghiệm với seed cố định, và mọi số liệu "
    "trong báo cáo được sinh tự động từ file kết quả (scripts/09_analysis.py → report/build_report.py).")

D.h1_plain("TÀI LIỆU THAM KHẢO")
REFS = [
    "Q. Weng, W. Xiao, Y. Yu, W. Wang, C. Wang, J. He, Y. Li, L. Zhang, W. Lin, Y. Ding, \"MLaaS in the Wild: Workload "
    "Analysis and Scheduling in Large-Scale Heterogeneous GPU Clusters,\" in *Proc. 19th USENIX Symposium on Networked "
    "Systems Design and Implementation (NSDI)*, 2022.",
    "Alibaba Group, \"Alibaba Cluster Trace Program – cluster-trace-gpu-v2020,\" GitHub. "
    "https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2020 (truy cập 11/2026).",
    "J. Gu, M. Chowdhury, K. G. Shin, Y. Zhu, M. Jeon, J. Qian, H. Liu, C. Guo, \"Tiresias: A GPU Cluster Manager for "
    "Distributed Deep Learning,\" in *Proc. USENIX NSDI*, 2019.",
    "M. Jeon, S. Venkataraman, A. Phanishayee, J. Qian, W. Xiao, F. Yang, \"Analysis of Large-Scale Multi-Tenant GPU "
    "Clusters for DNN Training Workloads,\" in *Proc. USENIX Annual Technical Conference (ATC)*, 2019.",
    "W. Xiao et al., \"Gandiva: Introspective Cluster Scheduling for Deep Learning,\" in *Proc. USENIX OSDI*, 2018.",
    "R. Kolisch, \"Serial and parallel resource-constrained project scheduling methods revisited: Theory and "
    "computation,\" *European Journal of Operational Research*, vol. 90, no. 2, pp. 320–333, 1996.",
    "J. K. Lenstra, A. H. G. Rinnooy Kan, P. Brucker, \"Complexity of machine scheduling problems,\" *Annals of Discrete "
    "Mathematics*, vol. 1, pp. 343–362, 1977.",
    "R. L. Graham, E. L. Lawler, J. K. Lenstra, A. H. G. Rinnooy Kan, \"Optimization and approximation in deterministic "
    "sequencing and scheduling: a survey,\" *Annals of Discrete Mathematics*, vol. 5, pp. 287–326, 1979.",
    "A. W. Mu'alem, D. G. Feitelson, \"Utilization, predictability, workloads, and user runtime estimates in scheduling "
    "the IBM SP2 with backfilling,\" *IEEE Transactions on Parallel and Distributed Systems*, vol. 12, no. 6, pp. 529–543, "
    "2001.",
    "D. A. Lifka, \"The ANL/IBM SP scheduling system,\" in *Job Scheduling Strategies for Parallel Processing (JSSPP)*, "
    "LNCS 949, Springer, 1995, pp. 295–303.",
    "D. E. Goldberg, *Genetic Algorithms in Search, Optimization and Machine Learning*. Addison-Wesley, 1989.",
    "L. Davis, \"Applying adaptive algorithms to epistatic domains,\" in *Proc. 9th International Joint Conference on "
    "Artificial Intelligence (IJCAI)*, 1985, pp. 162–164.",
    "S. Kirkpatrick, C. D. Gelatt, M. P. Vecchi, \"Optimization by simulated annealing,\" *Science*, vol. 220, no. 4598, "
    "pp. 671–680, 1983.",
    "L. Perron, F. Didier, \"CP-SAT,\" Google OR-Tools, v9.15. https://developers.google.com/optimization/cp/cp_solver",
    "Y. Y. Haimes, L. S. Lasdon, D. A. Wismer, \"On a bicriterion formulation of the problems of integrated system "
    "identification and system optimization,\" *IEEE Transactions on Systems, Man, and Cybernetics*, vol. SMC-1, no. 3, "
    "pp. 296–297, 1971.",
    "J. Bergstra, Y. Bengio, \"Random search for hyper-parameter optimization,\" *Journal of Machine Learning Research*, "
    "vol. 13, pp. 281–305, 2012.",
    "F. Wilcoxon, \"Individual comparisons by ranking methods,\" *Biometrics Bulletin*, vol. 1, no. 6, pp. 80–83, 1945.",
    "S. Holm, \"A simple sequentially rejective multiple test procedure,\" *Scandinavian Journal of Statistics*, vol. 6, "
    "no. 2, pp. 65–70, 1979.",
    "S. K. Lam, A. Pitrou, S. Seibert, \"Numba: A LLVM-based Python JIT compiler,\" in *Proc. 2nd Workshop on the LLVM "
    "Compiler Infrastructure in HPC (LLVM-HPC)*, 2015.",
    "W. E. Smith, \"Various optimizers for single-stage production,\" *Naval Research Logistics Quarterly*, vol. 3, "
    "no. 1–2, pp. 59–66, 1956.",
    "Q. Hu, P. Sun, S. Yan, Y. Wen, T. Zhang, \"Characterization and Prediction of Deep Learning Workloads in Large-Scale "
    "GPU Datacenters,\" in *Proc. International Conference for High Performance Computing, Networking, Storage and "
    "Analysis (SC)*, 2021.",
    "A. Sprecher, R. Kolisch, A. Drexl, \"Semi-active, active, and non-delay schedules for the resource-constrained "
    "project scheduling problem,\" *European Journal of Operational Research*, vol. 80, no. 1, pp. 94–102, 1995.",
    "S. Hartmann, \"A competitive genetic algorithm for resource-constrained project scheduling,\" *Naval Research "
    "Logistics*, vol. 45, no. 7, pp. 733–750, 1998.",
]
for i, ref in enumerate(REFS, 1):
    D.add(type="ref", text=f"[{i}] {ref}")
# mọi tài liệu đều được trích dẫn trong thân bài
_all = json.dumps(D.front + D.body, ensure_ascii=False)
_missing = [i for i in range(1, len(REFS) + 1) if f"[{i}]" not in _all.replace(f'"[{i}] ', "")]
assert not _missing, f"Tài liệu chưa được trích dẫn: {_missing}"


# =====================================================================================
# Số liệu cho slide (cùng nguồn với báo cáo)
# =====================================================================================
def _num(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else float(x)


SLIDE = {
    "github_url": GH, "release_tag": TAG, "student": PROJ["student"], "lhp": PROJ["lhp"], "gvhd": PROJ["gvhd"],
    "funnel": funnel,
    "v100": {k: _num(v100[k]) for k in ["trung_vi_thoi_luong_phut", "p90_thoi_luong_gio", "ti_le_nhieu_gpu", "so_job"]},
    "main": {k: {"label": T3.loc[k, "Phương pháp"], "wait_min": _num(60 * T3.loc[k, "Chờ TB (giờ)"]),
                 "ratio": _num(T3.loc[k, "Chờ TB / SAF"]), "ratio_on": _num(T3.loc[k, "Chờ TB / SAF online"]),
                 "red_saf": _num(red_saf(k)), "red_on": _num(red_on(k)), "red_best": _num(red_best(k)),
                 "red_fifo": _num(red_fifo(k)), "wins_best": wins_best(k),
                 "runtime": _num(T3.loc[k, "Runtime TB (s)"]), "cv": _num(T3.loc[k, "CV giữa seed (%)"]),
                 "maxwait_h": _num(T3.loc[k, "Chờ max (giờ)"])} for k in T3.index},
    "tests": {r["So sánh (A vs B)"]: {"p_holm": _num(r["p-value (Holm)"]), "wins": int(r["A tốt hơn ở (số instance /10)"]),
                                       "med_rel": _num(r["Trung vị chênh lệch tương đối (A-B)/B (%)"])}
              for _, r in T5.iterrows()},
    "validation": {k: {"label": T12.loc[k, "Phương pháp"], "wait_min": _num(T12.loc[k, "Chờ TB (phút)"]),
                       "ratio_on": _num(T12.loc[k, "Chờ / SAF online"]),
                       "wins_best": int(T12.loc[k, "Thắng luật tốt nhất (/5)"])} for k in T12.index},
    "chosen": chosen,
    "cross_mean": CROSS_MEAN, "cpsat_catch_med_s": _num(np.nanmedian(CATCH)), "sa_s_100": SA100, "decode_us_100": DEC100,
    "cpsat_long": {"limit_s": int(T6c.time_limit_s.iloc[0]), "n": len(T6c), "optimal": len(opt),
                   "sa_hit": _num(opt.sa_hit_opt.mean()), "sa_gap_nonopt": _num(nonopt.sa_gap_to_best_pct.mean())},
    "noise": {f"{s:g}": {m: _num(na(s, m)) for m in ["SAF", "SAF-online", "GA", "SA", "FIFO"]} for s in sig},
    "capacity": {f"{k:g}": {"sa_vs_on": _num(1 - nb(k, "SA", "ratio_safon")), "wins": int(nb(k, "SA", "thang_SAF_online")),
                            "safon_min": _num(60 * nb(k, "SAF-online"))} for k in sorted(T8b.kappa.unique())},
    "gen": {p: _num(g7(p, "SA", "ratio_safon")) for p in ["T4", "P100"]},
    "tradeoff": {"cp_ok": int(st.isin(["OPTIMAL", "FEASIBLE"]).sum()), "cp_n": len(cp),
                 "ga_feas": _num(ga_e.feasible_rate.mean()), "lex_red": [min(red_lex), max(red_lex)],
                 "price": [min(price), max(price)]},
    "interpret": IT, "total_runs": TOTAL_RUNS,
    "sa_vs_cpsat_400": _num(SA_CP_N.loc[400]),
    "tuned": TUNED, "budget": EXPC["budget"],
}
(ROOT / "slides" / "slide_data.json").write_text(json.dumps(SLIDE, ensure_ascii=False, indent=1), encoding="utf-8")

# =====================================================================================
# Bảng kết quả trong README (tiếng Anh, cùng nguồn)
# =====================================================================================
LABEL_EN = {"FIFO-strict": "FIFO (no backfill)", "FIFO": "FIFO + backfill", "SJF": "SJF + backfill",
            "SAF": "SAF + backfill", "FIFO-online": "FIFO online", "SJF-online": "SJF online",
            "SAF-online": "SAF online", "BEST-RULE": "Best rule per window (oracle)", "RS": "Random Search",
            "GA": "Genetic Algorithm", "SA": "Simulated Annealing", "CPSAT-eqtime": "CP-SAT (same time as GA)",
            "CPSAT-60s": "CP-SAT (60 s × 8 threads)"}
_md = ["| Method | Mean wait (min) | vs SAF + backfill | vs SAF online | CV across seeds | Runtime (s) |",
       "|---|---|---|---|---|---|"]
for k in order:
    r = T3.loc[k]
    cv = f"{r['CV giữa seed (%)']:.1f}%" if r["Số lần chạy"] > 10 else "–"
    name = f"**{LABEL_EN[k]}**" if k == "SA" else LABEL_EN[k]
    _md.append(f"| {name} | {60 * r['Chờ TB (giờ)']:.1f} | {r['Chờ TB / SAF']:.3f} | {r['Chờ TB / SAF online']:.3f} | "
               f"{cv} | {r['Runtime TB (s)']:.2f} |")
_md.append("")
_md.append(f"On the 10 test windows, **Simulated Annealing reduces the mean wait by {red_on('SA'):.1f}% vs. the strongest "
           f"online rule (SAF online)** and by {red_best('SA'):.1f}% vs. the best rule picked per window in hindsight, "
           f"winning 10/10 windows (Wilcoxon + Holm p {pstr(max(p_son, p_sbr))}); vs. SAF + backfill the reduction is "
           f"{red_saf('SA'):.1f}%. Every schedule is feasible. CP-SAT with 60 s × 8 threads is only "
           f"{abs(md_cs):.1f}% better than SA at ~1,000× the CPU time. SA was selected on the tune split before the test "
           "split was used (see `results/tables/T12_validation_selection.csv`).")
_vmd = ["| Method (tune split, 5 windows) | Mean wait (min) | vs SAF online | Wins vs best rule |", "|---|---|---|---|"]
for k in ["SAF", "SAF-online", "BEST-RULE", "RS", "GA", "SA", "CPSAT-eqtime"]:
    r = T12.loc[k]
    name = f"**{LABEL_EN[k]}**" if k == chosen else LABEL_EN[k]
    wins = "–" if k == "BEST-RULE" else f"{int(r['Thắng luật tốt nhất (/5)'])}/5"
    _vmd.append(f"| {name} | {r['Chờ TB (phút)']:.1f} | {r['Chờ / SAF online']:.3f} | {wins} |")
_vmd += ["", f"Selected method: **{LABEL_EN[chosen]}**."]


def _fill(text, tag, lines):
    a, b = f"<!-- {tag} -->", f"<!-- /{tag} -->"
    if a not in text:
        return text
    i, j = text.index(a), text.index(b)
    return text[:i] + a + chr(10) + chr(10).join(lines) + chr(10) + text[j:]


_rd = (ROOT / "README.md").read_text(encoding="utf-8")
_rd = _fill(_fill(_rd, "RESULTS_TABLE", _md), "VALIDATION_TABLE", _vmd)
(ROOT / "README.md").write_text(_rd, encoding="utf-8")

content = {"meta": {"title": PROJ["title"],
                    "header": "Bài tập lớn Nhập môn Tối ưu hóa – Lập lịch job AI trên cụm GPU dùng chung",
                    "filename": f"{REPORT_NAME}.docx"},
           "cover": cover, "front": D.front, "body": D.body}
(ROOT / "report" / "report_content.json").write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
print("Đã ghi report/report_content.json:", len(D.body), "khối")
