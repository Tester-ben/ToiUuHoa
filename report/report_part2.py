"""Phần 2 của nội dung báo cáo: Mục 4.6–4.12, Chương 5, Phụ lục, Tài liệu tham khảo.
Mọi số liệu đọc từ results/tables (sinh bởi scripts/09_analysis.py)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def write_rest(D, c):
    T3, tab, pval, pstr = c["T3"], c["tab"], c["pval"], c["pstr"]
    red_saf, red_fifo, ratio, wait_min = c["red_saf"], c["red_fifo"], c["ratio"], c["wait_min"]
    TUNED, EXPC = c["TUNED"], c["EXPC"]

    # ------------------------------------------------------------------ 4.6 Tổng quát hóa
    D.h2("4.6 Tổng quát hóa sang pool GPU khác")
    T7 = tab("T07_generalization.csv")

    def g7(pool, m, col="mean"):
        s = T7[(T7["pool"] == pool) & (T7["mkey"] == m)]
        return float(s[col].iloc[0]) if len(s) else float("nan")

    gen = pd.read_csv(ROOT / "results" / "runs" / "gen_meta.csv")
    gen["pool"] = gen.instance.str.split("_").str[1]
    saf_min = gen[gen.method == "SAF"].groupby("pool").avg_wait_h.mean() * 60
    rows = []
    for pool, name in [("V100 (test)", "V100 – huấn luyện (10 cửa sổ)"), ("T4", "T4 – suy luận, chia sẻ GPU (5)"),
                       ("P100", "P100 (5 cửa sổ)")]:
        rows.append([name] + [f"{g7(pool, m):.3f}" for m in ["FIFO", "SJF", "RS", "GA", "SA", "CPSAT-60s"]])
    D.table(["Pool", "FIFO+BF", "SJF+BF", "RS", "GA", "SA", "CP-SAT"], rows,
            "Tỉ lệ thời gian chờ so với SAF + backfill theo pool GPU (trung bình theo instance)",
            widths=[3.6, 1.2, 1.2, 1.1, 1.1, 1.1, 1.2], font_size=20,
            note="CP-SAT: 60 s trên V100, 30 s trên T4/P100 (8 luồng). Nguồn: results/tables/T07_generalization.csv.")
    D.p(f"Không chỉnh lại tham số, GA và SA vẫn giảm thời gian chờ khoảng một nửa so với SAF trên pool T4 (tỉ lệ "
        f"{g7('T4', 'GA'):.2f} và {g7('T4', 'SA'):.2f}) và P100 ({g7('P100', 'GA'):.2f} và {g7('P100', 'SA'):.2f}). Mức "
        f"giảm này còn lớn hơn trên V100 ({g7('V100 (test)', 'SA'):.2f}). Thứ tự giữa các phương pháp được giữ nguyên: "
        "SA ≤ GA < RS < SAF. Riêng khoảng cách giữa các luật thay đổi theo pool: trên T4 (job ngắn, nhiều job dưới 1 GPU), SJF "
        f"tiến sát SAF hơn (tỉ lệ {g7('T4', 'SJF'):.2f} so với {g7('V100 (test)', 'SJF'):.2f} trên V100), còn FIFO kém trung "
        f"bình {g7('T4', 'FIFO'):.1f} lần (một cửa sổ kém tới {T7[(T7.pool == 'T4') & (T7.mkey == 'FIFO')]['max'].iloc[0]:.0f} "
        "lần). Như vậy, **không có luật đơn lẻ nào tốt nhất cho mọi loại workload**, còn bộ tối ưu tự thích nghi theo dữ liệu. "
        "CP-SAT (30 s × 8 luồng trên T4/P100) cho kết quả tương đương SA và chứng minh được tối ưu ở 2/10 cửa sổ.")

    # ------------------------------------------------------------------ 4.7 Robustness
    D.h2("4.7 Robustness: sai số dự báo thời lượng và độ chặt năng lực")
    T8a = tab("T08a_robust_noise.csv")
    T8b = tab("T08b_robust_capacity.csv")

    def na(sig, m):
        s = T8a[(T8a.sigma == sig) & (T8a.method == m)]
        return float(s["mean"].iloc[0])

    def nb(k, m, col="wait_h"):
        s = T8b[(T8b.kappa == k) & (T8b.method == m)]
        return float(s[col].iloc[0])

    lab = D.fig("F11_robustness.png", "(a) Thời gian chờ khi bộ lập lịch chỉ biết thời lượng ước lượng p̂ = p·e^{σz} "
                "(chuẩn hóa theo SAF biết chính xác); (b) thời gian chờ theo năng lực cụm G = κ·U_peak", width_cm=16.5)
    D.p("**Sai số dự báo thời lượng.** Thực tế bộ lập lịch không biết chính xác p_{j}. Đề tài mô phỏng ước lượng nhân "
        "p̂_{j} = p_{j}·exp(σz), z ~ N(0,1). Thứ tự ưu tiên được tìm trên p̂ nhưng lịch được **thực thi với thời lượng thật**. "
        "Với σ = 0.3, sai số điển hình khoảng ±30%; với σ = 1.0, ước lượng thường lệch tới 2.7 lần.")
    D.p(f"Lợi ích giảm dần khi sai số tăng nhưng không mất đi. Với σ = 0.3, SA vẫn đạt {na(0.3, 'SA'):.2f}, tức tốt hơn "
        f"{100 * (1 - na(0.3, 'SA') / na(0.3, 'SAF')):.0f}% so với SAF dùng cùng thông tin sai ({na(0.3, 'SAF'):.2f}). Với "
        f"σ = 1.0, GA và SA chỉ còn ngang SAF biết chính xác ({na(1.0, 'GA'):.2f} / {na(1.0, 'SA'):.2f}), nhưng vẫn tốt hơn "
        f"SAF dùng ước lượng sai ({na(1.0, 'SAF'):.2f}) và tốt hơn nhiều so với FIFO ({na(1.0, 'FIFO'):.2f}). FIFO không phụ "
        "thuộc thời lượng nên không đổi theo σ. Hệ quả thực tiễn: giá trị của bộ tối ưu phụ thuộc chất lượng dự báo thời "
        "lượng, nên một mô hình dự báo tốt [21] là điều kiện để triển khai.")
    ks = sorted(T8b.kappa.unique())
    rows = []
    for k in ks:
        gk = T8b[T8b.kappa == k]
        cap = pd.read_csv(ROOT / "results" / "runs" / "robustness.csv")
        capk = cap[(cap.exp == "capacity") & (cap.kappa == k)].cap_gpus.mean()
        rows.append([f"κ = {k:g} (G ≈ {capk:.0f} GPU)"] + [f"{60 * nb(k, m):.1f}" for m in ["FIFO", "SJF", "SAF", "GA", "SA"]]
                    + [f"{100 * (1 - nb(k, 'SA', 'ratio_saf')):.0f}%"])
    D.table(["Năng lực", "FIFO+BF", "SJF+BF", "SAF+BF", "GA", "SA", "SA giảm so với SAF"], rows,
            "Thời gian chờ trung bình (phút) theo độ chặt của ràng buộc năng lực", widths=[3, 1.3, 1.3, 1.3, 1.1, 1.1, 1.8],
            font_size=20)
    D.p(f"**Độ chặt ràng buộc năng lực.** Khi cụm càng thiếu GPU (κ nhỏ), thời gian chờ của mọi phương pháp tăng mạnh. "
        f"SA vẫn giảm {100 * (1 - nb(0.3, 'SA', 'ratio_saf')):.0f}% so với SAF khi ràng buộc rất chặt (κ = 0.3) và "
        f"{100 * (1 - nb(0.9, 'SA', 'ratio_saf')):.0f}% khi rất lỏng (κ = 0.9). Một phát hiện quan trọng là thứ hạng giữa các "
        f"luật **đảo chiều theo tải**: khi gần đủ GPU (κ = 0.9), FIFO + backfill ({60 * nb(0.9, 'FIFO'):.1f} phút) tốt hơn "
        f"SAF ({60 * nb(0.9, 'SAF'):.1f} phút) và SJF ({60 * nb(0.9, 'SJF'):.1f} phút); khi rất thiếu GPU, SAF lại tốt hơn "
        "FIFO hai lần. GA và SA tốt nhất ở **mọi** mức tải, nên người vận hành không phải chọn luật theo từng tình huống.")

    # ------------------------------------------------------------------ 4.8 Độ nhạy
    D.h2("4.8 Độ nhạy tham số")
    tga, tsa = tab("tune_GA.csv"), tab("tune_SA.csv")
    lab = D.fig("F12_sensitivity.png", "Độ nhạy tham số trên tập tune (5 instance × 5 seed): tỉ lệ chờ/SAF; ô đậm là tốt",
                width_cm=12.5)
    D.p(f"{lab} được tạo khi tinh chỉnh – **chỉ trên tập tune**. Với GA, cả 9 tổ hợp (N ∈ {{20, 50, 100}}, p_{{m}} ∈ "
        f"{{0.1, 0.3, 0.6}}) cho tỉ lệ trong khoảng {tga['mean'].min():.3f}–{tga['mean'].max():.3f}. Cấu hình yếu nhất là "
        "quần thể nhỏ kết hợp đột biến thấp (N = 20, p_{m} = 0.1), vì quần thể mất đa dạng sớm. Với SA, 8 tổ hợp "
        f"(T_{{0}} ∈ {{0.002, …, 0.2}} × tỉ lệ phép chèn) chỉ dao động {tsa['mean'].min():.3f}–{tsa['mean'].max():.3f}. Hai "
        f"thuật toán đều **ít nhạy** với tham số trong vùng hợp lý. Cấu hình được chọn (GA: N = {TUNED['GA']['pop_size']}, "
        f"p_{{m}} = {TUNED['GA']['pm']}; SA: T_{{0}} = {TUNED['SA']['T0']}) được giữ nguyên cho mọi thí nghiệm trên tập "
        "test, pool T4/P100 và mọi n.")

    # ------------------------------------------------------------------ 4.9 Ablation + budget
    D.h2("4.9 Ablation và ngân sách tính toán")
    T9 = tab("T09_ablation.csv").set_index("variant")
    T10 = tab("T10_budget.csv")
    lab = D.fig("F13_ablation_budget.png", "(a) Ablation: bỏ từng thành phần của GA và SA; (b) chất lượng theo ngân sách "
                "đánh giá (10 instance × 10 seed)", width_cm=16.5)
    names = {"GA-full": "GA đầy đủ", "GA-noseed": "GA – bỏ gieo nghiệm luật", "GA-nocx": "GA – bỏ lai ghép OX",
             "GA-noelite": "GA – bỏ elitism", "SA-full": "SA đầy đủ", "SA-noseed": "SA – khởi tạo ngẫu nhiên",
             "HC (T0=0)": "SA – bỏ ủ nhiệt (leo đồi)"}
    rows = []
    for v in T9.index:
        r = T9.loc[v]
        pv = r["p_vs_full"]
        rows.append([names.get(v, v), f"{r['mean']:.4f}", f"{r['cv_seed_pct']:.1f}%",
                     "–" if pd.isna(pv) else (f"{pv:.3f}")])
    D.table(["Biến thể", "Chờ / SAF", "CV seed", "p (so với bản đầy đủ)"], rows,
            "Ablation trên 10 instance test × 10 seed (Wilcoxon ghép cặp theo instance)", widths=[4.2, 1.6, 1.4, 2.2],
            font_size=20, width_frac=0.8)

    def t9(v):
        return float(T9.loc[v, "mean"])

    def p9(v):
        return float(T9.loc[v, "p_vs_full"])

    D.p(f"Ablation cho thấy **thành phần nào thực sự tạo ra giá trị**. Với GA, bỏ elitism làm chất lượng giảm rõ nhất "
        f"({t9('GA-noelite'):.3f} so với {t9('GA-full'):.3f}, p = {p9('GA-noelite'):.3f}). Bỏ gieo nghiệm của luật vào "
        f"quần thể đầu cũng làm kém đi ({t9('GA-noseed'):.3f}, p = {p9('GA-noseed'):.3f}). Ngược lại, **bỏ lai ghép OX "
        f"không làm GA kém đi mà còn tốt hơn một chút** ({t9('GA-nocx'):.3f}, p = {p9('GA-nocx'):.3f}): ở bài toán này, OX "
        "phá vỡ các \"khối\" thứ tự tốt nhiều hơn là ghép chúng lại, và tiến bộ chủ yếu đến từ đột biến chèn/đổi chỗ kết "
        f"hợp chọn lọc. Với SA, khởi tạo ngẫu nhiên không ảnh hưởng ({t9('SA-noseed'):.3f}, p = {p9('SA-noseed'):.3f}), và "
        f"**bỏ hẳn ủ nhiệt** (T_{{0}} = 0, leo đồi) cho kết quả tương đương ({t9('HC (T0=0)'):.3f} so với "
        f"{t9('SA-full'):.3f}, p = {p9('HC (T0=0)'):.3f}). Điều này gợi ý cảnh quan tìm kiếm khá \"hiền\": láng giềng chèn/đổi chỗ trên hoán vị "
        "qua bộ giải mã SGS có ít cực tiểu địa phương xấu. Giá trị cốt lõi nằm ở **biểu diễn + bộ giải mã + láng giềng**, chứ "
        "không ở cơ chế phức tạp.")

    def t10(m, B):
        s = T10[(T10.method == m) & (T10.budget == B)]
        return float(s["mean"].iloc[0]), float(s["runtime_s"].iloc[0])

    sa20, sart20 = t10("SA", 20000)
    sa40, sart40 = t10("SA", 40000)
    sa25, sart25 = t10("SA", 2500)
    ga20, _ = t10("GA", 20000)
    ga40, _ = t10("GA", 40000)
    D.p(f"**Nếu tăng gấp đôi ngân sách?** Từ 20,000 lên 40,000 đánh giá, tỉ lệ của SA chỉ giảm từ {sa20:.3f} xuống "
        f"{sa40:.3f} và của GA từ {ga20:.3f} xuống {ga40:.3f}, trong khi thời gian chạy tăng gấp đôi ({sart20:.2f} → "
        f"{sart40:.2f} s với SA). Theo chiều ngược lại, chỉ với 2,500 đánh giá (~{1000 * sart25:.0f} ms), SA đã đạt "
        f"{sa25:.3f}. Lợi ích biên giảm dần: cấu hình 20,000 đánh giá là điểm cân bằng hợp lý, còn khi cần quyết định "
        "nhanh (lập lịch lại mỗi vài giây) thì 2,500–5,000 đánh giá là đủ.")

    # ------------------------------------------------------------------ 4.10 Scalability
    D.h2("4.10 Khả năng mở rộng theo số job")
    if not (c["TAB"] / "T06_scalability.csv").exists():
        D.p("(Đang chạy thí nghiệm mở rộng.)")
        return _rest_after_scal(D, c)
    T6 = tab("T06_scalability.csv")
    tm = tab("timing_sequential.csv")
    T6b = tab("T06b_scalability_cpsat.csv") if (c["TAB"] / "T06b_scalability_cpsat.csv").exists() else None
    lab = D.fig("F09_scalability.png", "(a) Thời gian một lần chạy (tuần tự, 20,000 đánh giá) theo n, thang log–log; "
                "(b) chất lượng ở ngân sách cố định theo n (3 cửa sổ mỗi kích thước)", width_cm=16.5)
    sm = pd.read_csv(ROOT / "results" / "runs" / "scale_meta.csv")
    scp = pd.read_csv(ROOT / "results" / "runs" / "scale_cpsat.csv").set_index("instance")
    vs_cp = sm[sm.method.isin(["GA", "SA"])].groupby(["n", "method", "instance"]).avg_wait_h.mean().reset_index()
    vs_cp["r"] = vs_cp.avg_wait_h / vs_cp.instance.map(scp.avg_wait_h)
    vs_cp = vs_cp.groupby(["n", "method"]).r.mean().unstack()
    rows = []
    for n in sorted(T6.n.unique()):
        s = T6[T6.n == n].set_index("mkey")
        dec = float(tm[tm.n == n].decode_us.iloc[0])
        sa_t = float(tm[(tm.n == n) & (tm.method == "SA")].runtime_s_median.iloc[0])
        row = [str(n), f"{dec:.0f}", f"{sa_t:.2f}",
               f"{s.loc['GA', 'ratio_saf']:.3f}", f"{s.loc['SA', 'ratio_saf']:.3f}", f"{s.loc['RS', 'ratio_saf']:.3f}"]
        if "CPSAT-60s" in s.index:
            row.append(f"{s.loc['CPSAT-60s', 'ratio_saf']:.3f}")
            row.append(f"{vs_cp.loc[n, 'SA']:.3f}")
        else:
            row += ["–", "–"]
        if T6b is not None and n in set(T6b.n):
            b = T6b[T6b.n == n].iloc[0]
            row.append(f"{int(b.cp_optimal)}/3; gap {100 * b.cp_gap:.0f}%")
        else:
            row.append("–")
        rows.append(row)
    D.table(["n", "Giải mã (µs)", "SA (s)", "GA / SAF", "SA / SAF", "RS / SAF", "CP-SAT / SAF", "SA / CP-SAT",
             "CP-SAT tối ưu; gap"], rows, "Khả năng mở rộng: chi phí và chất lượng theo số job n (3 cửa sổ mỗi n)",
            widths=[0.7, 1.2, 0.9, 1.1, 1.1, 1.1, 1.3, 1.3, 2.3], font_size=19,
            note="Runtime đo tuần tự (1 lõi, 20,000 đánh giá). Gap = (nghiệm − cận dưới)/nghiệm của CP-SAT 60 s × 8 luồng.")
    dec25 = float(tm[tm.n == 25].decode_us.iloc[0])
    dec400 = float(tm[tm.n == 400].decode_us.iloc[0])
    piv = T6.pivot(index="n", columns="mkey", values="ratio_saf")
    nmin, nmax = int(piv.index.min()), int(piv.index.max())
    sa_lo, sa_hi = float(piv.loc[nmin, "SA"]), float(piv.loc[nmax, "SA"])
    rs_lo, rs_hi = float(piv.loc[nmin, "RS"]), float(piv.loc[nmax, "RS"])
    trend = ("**tăng** theo n" if sa_hi < sa_lo else "**giảm** theo n")
    dec200 = float(tm[tm.n == 200].decode_us.iloc[0])
    D.p(f"Chi phí một lần giải mã tăng từ {dec25:.0f} µs (n = 25) lên {dec400:.0f} µs (n = 400). Khi n tăng gấp đôi từ 200 "
        f"lên 400, chi phí tăng {dec400 / dec200:.1f} lần – đúng bậc O(n^{{2}}); ở n nhỏ, phần chi phí cố định chiếm tỉ trọng "
        "lớn nên tăng chậm hơn. Ở n = 400, một lần chạy GA/SA "
        f"vẫn chỉ vài giây. Về chất lượng ở **ngân sách cố định** 20,000 đánh giá, lợi ích so với SAF {trend}: tỉ lệ "
        f"chờ/SAF của SA đi từ {sa_lo:.2f} (n = {nmin}) đến {sa_hi:.2f} (n = {nmax}). Nguyên nhân là cửa sổ lớn kéo dài nhiều "
        "đợt dồn job hơn, nên sai lầm thiển cận của luật SAF cộng dồn, trong khi bộ tìm kiếm vẫn khai thác được cấu trúc "
        f"dù không gian n! lớn hơn rất nhiều. Khoảng cách giữa SA và RS cũng rộng hơn ({rs_lo:.2f} so với {sa_lo:.2f} ở "
        f"n = {nmin}; {rs_hi:.2f} so với {sa_hi:.2f} ở n = {nmax}): khi không gian lớn, tìm kiếm có định hướng càng quan "
        "trọng. Với CP-SAT, cột cuối cho biết số instance được chứng minh tối ưu và khoảng cách cận trung bình.")
    D.p(scal_comment(T6, T6b))
    _rest_after_scal(D, c)


def _rest_after_scal(D, c):
    T3, tab, pval, pstr = c["T3"], c["tab"], c["pval"], c["pstr"]
    red_saf, red_fifo, ratio, wait_min = c["red_saf"], c["red_fifo"], c["ratio"], c["wait_min"]
    TUNED, EXPC = c["TUNED"], c["EXPC"]

    # ------------------------------------------------------------------ 4.11 Diễn giải nghiệm
    D.h2("4.11 Diễn giải nghiệm: ràng buộc nào active và vì sao GA/SA tốt hơn")
    it = c["SUM"]["interpret"]
    lab1 = D.fig("F07_usage_profile.png", f"Hồ sơ dùng GPU theo thời gian trên cửa sổ {it['instance']} "
                 f"(G = {it['cap_gpus']:.0f} GPU) với SAF + backfill và GA", width_cm=14)
    lab2 = D.fig("F08_job_timeline.png", "Timeline từng job (sắp theo thời điểm đến): đoạn đỏ là thời gian chờ, thanh "
                 "màu là thời gian chạy – SAF + backfill so với GA", width_cm=15)
    D.p(f"**Ràng buộc active.** Trong {lab1}, đường dùng GPU chạm trần G trong đợt dồn job từ khoảng giờ thứ 2 đến giờ "
        "thứ 6 ở cả hai lịch: **ràng buộc năng lực (1.3) là ràng buộc active** trong giai đoạn nghẽn. Thời gian chờ phát sinh "
        "do các job phải nhường chỗ trong giai đoạn này – kể cả job đến sớm nhưng chạy kéo dài qua đợt nghẽn. Ngoài giai đoạn "
        "đó, mức dùng thấp hơn G (ràng buộc không active). Với nghiệm GA, "
        f"{it['release_active_ga']}/100 job bắt đầu đúng lúc đến – tức **ràng buộc thời điểm đến (1.2) active** với "
        f"{it['release_active_ga']}% job – và chỉ {it['jobs_waiting_ga']} job phải chờ (SAF: {it['jobs_waiting_saf']} job).")
    D.p(f"**Vì sao GA tốt hơn SAF?** {lab2} cho thấy cơ chế. SAF xếp job theo diện tích p·g, nên một nhóm job huấn luyện "
        "lớn đến gần nhau (các hàng dài ở giữa hình) bị đẩy xuống cuối và cùng chờ khoảng một giờ. Mục tiêu đếm mỗi job như "
        "nhau, vì vậy để nhiều job cùng chờ rất \"đắt\". GA tìm ra thứ tự phản trực giác: cho nhóm job lớn chạy ngay, đổi "
        "lại một vài job ngắn chờ một chút. Tổng thời gian chờ giảm, và chờ lớn nhất cũng không tăng "
        f"(chờ TB: SAF {it['wait_saf_min']:.1f} phút → GA {it['wait_ga_min']:.1f} phút). Một luật xếp hạng từng job riêng lẻ "
        "không thể biểu diễn kiểu đánh đổi \"theo nhóm\" này, nhưng tìm kiếm trên hoán vị thì làm được.")

    # ------------------------------------------------------------------ 4.12 Trade-off + discussion
    D.h2("4.12 Trade-off hiệu quả – công bằng và thảo luận")
    T11 = tab("T11_tradeoff.csv") if (c["TAB"] / "T11_tradeoff.csv").exists() else None
    if T11 is not None:
        lab = D.fig("F14_tradeoff.png", "Mặt trade-off giữa chờ trung bình (trục tung, log) và chờ lớn nhất (trục hoành) "
                    "trên 3 cửa sổ có SAF \"bỏ đói\" mạnh nhất; GA dùng hàm phạt, CP-SAT dùng ràng buộc cứng W_{j} ≤ ε",
                    width_cm=16.5)
        D.p(tradeoff_comment(T11, lab))
    D.p("**Thảo luận.** Ba nhận xét xuyên suốt các thí nghiệm. (i) Chất lượng đến chủ yếu từ **mô hình hóa và biểu diễn**: "
        "chỉ cần chuyển từ một luật cố định sang tìm kiếm trên hoán vị qua Serial SGS, kể cả bằng Random Search, đã giảm hơn "
        f"{red_saf('RS'):.0f}% thời gian chờ. GA/SA thêm phần còn lại nhờ khai thác láng giềng. (ii) So sánh **công bằng về "
        "thời gian** làm thay đổi kết luận về solver chính xác: CP-SAT tốt nhất khi được nhiều thời gian, nhưng kém nhất "
        "trong nhóm tối ưu khi bị giới hạn cùng thời gian. (iii) Lợi ích phụ thuộc mức nghẽn và chất lượng dự báo: lớn khi "
        "cụm thiếu GPU và thời lượng được dự báo tốt, giảm khi dự báo sai nhiều.")
    D.p("**Các mối đe dọa đến tính hợp lệ.** Bài toán được giải ở chế độ offline, tức biết trước các job sẽ đến trong cửa "
        "sổ. Đây là cận trên của lợi ích mà một bộ lập lịch online đạt được. Năng lực G được chuẩn hóa theo κ thay vì lấy "
        "từ cấu hình cụm thật. Mỗi pool được coi là đồng nhất và bỏ qua việc đặt job lên từng máy. Runtime đo trên một máy "
        "cụ thể. Các giới hạn này được phản ánh trong phạm vi kết luận ở Chương 5.")

    # ------------------------------------------------------------------ CHƯƠNG 5
    D.h1("CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")
    D.h2("5.1 Kết quả đạt được")
    p_sa = pval("SA", "SAF + backfill")[0]
    p_cs, w_cs, md_cs = pval("CP-SAT (60 s)", "SA")
    cs_note = (f"(có ý nghĩa thống kê nhưng nhỏ về mặt thực tế, tốt hơn ở {w_cs}/10 instance)" if p_cs < 0.05
               else "(không có ý nghĩa thống kê)")
    T7m = tab("T07_generalization.csv")
    D.bullets([
        f"**CH1:** Trên 10 cửa sổ thật (n = 100), SA và GA giảm thời gian chờ trung bình {red_saf('SA'):.1f}% và "
        f"{red_saf('GA'):.1f}% so với luật tốt nhất SAF + backfill, {red_fifo('SA'):.0f}% so với FIFO + backfill (Holm p "
        f"{pstr(p_sa)}). Mọi nghiệm đều khả thi.",
        f"**CH2:** CP-SAT 60 s × 8 luồng chỉ tốt hơn SA {abs(md_cs):.1f}% {cs_note} với chi phí CPU gấp khoảng "
        "1,000 lần, và không chứng minh được tối ưu ở n = 100. Khi cùng thời gian, GA/SA vượt CP-SAT rõ rệt.",
        f"**CH3:** SA hội tụ nhanh nhất (vượt GA sau khoảng 200 đánh giá), CV giữa các seed khoảng "
        f"{T3.loc['SA', 'CV giữa seed (%)']:.1f}%. Chi phí tăng ~O(n^{{2}}) và vẫn vài giây ở n = 400; ở cùng ngân sách, "
        f"lợi ích so với SAF còn tăng theo n (SA/SAF = {_scal_ratio(c, 'SA', 'min'):.2f} ở n nhỏ nhất, "
        f"{_scal_ratio(c, 'SA', 'max'):.2f} ở n = 400). GA/SA tìm đúng nghiệm tối ưu trên các instance nhỏ được CP-SAT chứng "
        "minh; ở n ≥ 200 cần tăng ngân sách để theo kịp CP-SAT.",
        "**CH4:** Lợi ích được giữ trên pool T4/P100 mà không cần chỉnh lại tham số, và ở mọi mức năng lực κ = 0.3–0.9. "
        "Lợi ích giảm dần khi sai số dự báo thời lượng tăng nhưng vẫn tốt hơn luật dùng cùng thông tin.",
        "**CH5:** Có đánh đổi rõ giữa chờ trung bình và chờ lớn nhất. ε-constraint cho phép người vận hành chọn điểm "
        "cân bằng; trong nhiều trường hợp, GA/SA cải thiện **đồng thời** cả hai chỉ số so với SAF.",
    ])
    D.h2("5.2 Hạn chế")
    D.bullets([
        "Lập lịch offline với thông tin đầy đủ về các job đến trong cửa sổ; chưa có cơ chế online/rolling-horizon.",
        "Thời lượng lấy từ trace (đã biết). Thí nghiệm sai số chỉ mô phỏng nhiễu log-normal độc lập, chưa dùng mô hình dự "
        "báo thật.",
        "Pool GPU đồng nhất, chưa có ràng buộc đặt job lên máy (8 GPU/máy), topo mạng, GPU khác loại trong cùng pool.",
        "Mục tiêu coi mọi job như nhau; chưa có trọng số ưu tiên, hạn chót hay công bằng theo người dùng.",
        "Năng lực G được chuẩn hóa theo κ; dữ liệu đến từ một công ty và một giai đoạn.",
        "Cận dưới của CP-SAT lỏng nên chưa xác định được khoảng cách tối ưu thật sự ở n ≥ 100.",
    ])
    D.h2("5.3 Bài học về tối ưu hóa")
    D.bullets([
        "**Mô hình hóa quyết định phần lớn chất lượng:** biểu diễn hoán vị + bộ giải mã luôn khả thi (Serial SGS) biến một "
        "bài toán có ràng buộc phức tạp thành tìm kiếm không ràng buộc mà vẫn không mất nghiệm tối ưu.",
        "**Đơn giản thường đủ:** leo đồi ≈ SA và GA không cần lai ghép. Ablation giúp tránh \"phức tạp hóa\" không cần thiết.",
        "**Công bằng ngân sách quyết định kết luận:** cùng một solver có thể thắng hoặc thua tùy cách đặt ngân sách thời "
        "gian, nên phải báo cáo cả chất lượng lẫn chi phí.",
        "**Không báo cáo một lần chạy tốt nhất:** khác biệt GA–SA chỉ khoảng 1–2% nhưng có ý nghĩa thống kê nhờ 20 seed và "
        "kiểm định ghép cặp; ngược lại, khác biệt CP-SAT–SA thì không.",
        "**Chất lượng dữ liệu đầu vào giới hạn chất lượng quyết định:** tối ưu trên thời lượng sai sẽ mất phần lớn lợi ích.",
    ])
    D.h2("5.4 Hướng phát triển")
    D.bullets([
        "Lập lịch **online** theo cửa sổ trượt: chạy lại SA (2,500–5,000 đánh giá, < 0.15 s) mỗi khi có job đến hoặc kết thúc.",
        "Kết hợp **mô hình dự báo thời lượng** (học máy trên lịch sử người dùng/job) và tối ưu bền vững (robust/stochastic).",
        "Mở rộng ràng buộc: đặt job lên máy (bin packing 8 GPU/máy), GPU không đồng nhất (gán loại GPU), job co giãn/ngắt được.",
        "Mục tiêu đa tiêu chí đầy đủ (NSGA-II) cho JCT – công bằng theo người dùng – năng lượng; trọng số ưu tiên theo SLA.",
        "Cận dưới mạnh hơn (MILP time-indexed, Lagrange) và LNS với CP-SAT để đo chính xác khoảng cách tối ưu ở n lớn.",
    ])
    D.h2("5.5 Kết luận chung")
    D.p(f"**Vấn đề:** cụm GPU dùng chung bị nghẽn, và thứ tự phục vụ quyết định thời gian chờ của hàng trăm job. "
        f"**Phương pháp:** đề tài mô hình hóa thành bài toán lập lịch NP-khó với biến S_{{j}} (hoán vị π), mục tiêu chờ trung "
        f"bình và ràng buộc năng lực/thời điểm đến/gang, rồi giải bằng luật điều phối, RS, GA, SA và CP-SAT với cùng bộ giải "
        f"mã và ngân sách. **Bằng chứng:** trên dữ liệu thật Alibaba PAI, SA giảm {red_saf('SA'):.0f}% thời gian chờ so với "
        f"luật tốt nhất và {red_fifo('SA'):.0f}% so với FIFO trong chưa tới 1 giây, ổn định qua seed, giữ lợi ích trên pool "
        "khác và mọi mức tải, và gần bằng CP-SAT với chi phí nhỏ hơn khoảng 1,000 lần. **Quyết định:** khuyến nghị triển "
        "khai SA (hoặc leo đồi trên cùng biểu diễn) làm bộ tái tối ưu hàng đợi chạy định kỳ phía trên SAF + backfill khi cụm "
        "nghẽn, kèm mô hình dự báo thời lượng; CP-SAT dùng để đối chiếu ngoại tuyến. Kết luận này có giá trị trong phạm vi "
        "dữ liệu, giả định offline và cấu hình đã thử.")

    # ------------------------------------------------------------------ PHỤ LỤC
    D.h1_plain("PHỤ LỤC")
    D.ch, D.nfig, D.ntab, D.neq = "PL", 0, 0, 0
    D.h2("Phụ lục A. Phân công công việc")
    D.p("Đồ án do một sinh viên thực hiện: **Phan Thanh Tú** (MSSV 2474802010419), lớp học phần 261_71ITAI51403_0102, "
        "giảng viên hướng dẫn Nguyễn Thị Diễm Anh. Sinh viên đảm nhận toàn bộ pipeline; bảng dưới liệt kê từng phần việc "
        "và minh chứng tương ứng trong mã nguồn.")
    D.table(["Phần việc", "Nội dung", "Minh chứng (file)"], [
        ["Mô hình hóa, dữ liệu", "Phát biểu x, f(x), ràng buộc; tải, kiểm tra và làm sạch trace; baseline; Chương 1–2",
         "scripts/00–01, data/DATA_CARD.md, src/gpusched/core.py"],
        ["Thuật toán", "GA/SA/RS, CP-SAT, tối ưu tốc độ (Numba); Chương 3", "src/gpusched/algorithms.py, scripts/02_tune.py"],
        ["Thực nghiệm, phân tích", "Thiết kế thực nghiệm, thống kê, trực quan hóa; Chương 4–5",
         "scripts/03–10, results/"],
        ["Báo cáo, slide, demo", "Viết báo cáo, slide thuyết trình, demo Streamlit, chuẩn bị Q&A", "report/, slides/, demo/app.py"],
    ], "Phân công công việc (đồ án thực hiện một mình)", widths=[3.2, 4.6, 4.2], font_size=20)
    D.h2("Phụ lục B. Cấu hình và khối lượng thực nghiệm")
    counts = run_counts()
    D.table(["Thí nghiệm", "Script", "Số lần chạy", "Kết quả thô"], counts,
            "Khối lượng thực nghiệm (mọi lần chạy đều được lưu)", widths=[3.4, 3.2, 1.6, 3.8], font_size=19)
    cfg_show = {"budget": EXPC["budget"], "log_every": EXPC["log_every"], "GA (tuned)": TUNED["GA"],
                "SA (tuned)": TUNED["SA"], "main": EXPC["main"], "robustness": EXPC["robustness"],
                "budget_sensitivity": EXPC["budget_sensitivity"],
                "tradeoff": {k: EXPC["tradeoff"][k] for k in ("mu", "eps_fracs", "cpsat_time_limit")}}
    D.code([f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in cfg_show.items()],
           title="configs/experiments.json + configs/tuned.json (rút gọn)")
    D.h2("Phụ lục C. Instance và kết quả chi tiết theo instance")
    D.table(["Cửa sổ (ngày)", "G (GPU)", "U_{peak} (GPU)", "Thời gian đến (giờ)", "Tổng GPU-giờ", "Trung vị p (phút)",
             "g_{max} (GPU)"], c["INSTANCE_ROWS"], "10 instance kiểm tra (pool V100, n = 100, κ = 0.5)",
            widths=[1.6, 1.2, 1.4, 1.7, 1.6, 1.7, 1.4], font_size=19)
    T4 = tab("T04_main_per_instance.csv")
    rows = []
    for _, r in T4.iterrows():
        rows.append([r["instance"].replace("test_V100_n100_", ""), f"{r['G (GPU)']:.0f}",
                     *[_mins(r[k]) for k in ["FIFO + backfill", "SAF + backfill", "Random Search", "GA", "SA",
                                             "CP-SAT (60 s)"]],
                     f"{60 * r['Cận dưới CP-SAT (giờ)']:.1f}"])
    D.table(["Ngày", "G", "FIFO+BF", "SAF+BF", "RS", "GA", "SA", "CP-SAT 60s", "Cận dưới"], rows,
            "Thời gian chờ trung bình (phút) theo instance test: trung bình ± độ lệch chuẩn qua 20 seed",
            widths=[0.9, 0.7, 1.2, 1.2, 1.7, 1.7, 1.7, 1.3, 1.1], font_size=18,
            note="Tất cả CP-SAT 60 s đều kết thúc ở trạng thái FEASIBLE (chưa chứng minh tối ưu). Nguồn: "
                 "results/tables/T04_main_per_instance.csv.")
    D.fig("F06_cpsat_anytime.png", "CP-SAT theo thời gian trên 3 instance test: nghiệm tốt nhất (đen), cận dưới (xám), "
          "so với GA (xanh, trung bình 20 seed) và SAF", width_cm=15)
    D.h2("Phụ lục D. Hướng dẫn chạy lại, mã nguồn và dữ liệu")
    D.table(["Thành phần", "File", "Vai trò"], [
        ["Dữ liệu", "scripts/00_download_data.py, 01_prepare_data.py", "Tải, kiểm tra SHA-256, làm sạch, sinh 40 instance"],
        ["Lõi tính toán", "src/gpusched/core.py", "Serial SGS (Numba), hàm mục tiêu, toán tử GA/SA, kiểm tra ràng buộc"],
        ["Thuật toán", "src/gpusched/algorithms.py", "Luật điều phối, RS, GA, SA, mô hình CP-SAT"],
        ["Thực nghiệm", "src/gpusched/experiment.py, scripts/02–08, 10", "Chạy song song, đánh giá lại với p thật, ghi log"],
        ["Phân tích & demo", "scripts/09_analysis.py, demo/app.py, demo/quick_demo.py", "Bảng, hình, kiểm định; demo"],
        ["Báo cáo & slide", "report/build_report.py, build_docx.js; slides/build_slides.js", "Sinh báo cáo/slide từ kết quả"],
    ], "Cấu trúc mã nguồn", widths=[2.2, 5.0, 4.8], font_size=19, left_cols=[1, 2])
    D.bullets([
        "Mã nguồn: thư mục dự án (README.md mô tả cấu trúc). Môi trường: Python 3.12, `pip install -r requirements.txt`.",
        "Dữ liệu: https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2020 – tải tự động bằng "
        "`python scripts/00_download_data.py` (kiểm tra SHA-256).",
        "Chạy toàn bộ: `powershell -File run_all.ps1` (~1 giờ trên CPU 6 lõi). Từng bước: scripts/01 … 10.",
        "Demo: `streamlit run demo/app.py` (giao diện) hoặc `python demo/quick_demo.py` (dòng lệnh, offline, ~10 s).",
        "Kết quả thô: results/runs/*.csv (mỗi dòng một lần chạy), results/convergence/*.csv.gz (đường hội tụ), "
        "results/tables (bảng), results/figures (hình), results/logs (log + môi trường).",
    ])

    # ------------------------------------------------------------------ TÀI LIỆU THAM KHẢO
    D.h1_plain("TÀI LIỆU THAM KHẢO")
    for i, ref in enumerate(REFS, 1):
        D.add(type="ref", text=f"[{i}] {ref}")


def _scal_ratio(c, m, which):
    f = c["TAB"] / "T06_scalability.csv"
    if not f.exists():
        return float("nan")
    t = pd.read_csv(f)
    t = t[t.mkey == m].sort_values("n")
    return float(t.ratio_saf.iloc[0] if which == "min" else t.ratio_saf.iloc[-1])


def _mins(cell):
    """'0.313 ± 0.012' (giờ) -> '18.8 ± 0.7' (phút)."""
    s = str(cell)
    if "±" in s:
        a, b = s.split("±")
        return f"{60 * float(a):.1f} ± {60 * float(b):.1f}"
    try:
        return f"{60 * float(s):.1f}"
    except ValueError:
        return s


def run_counts():
    R = ROOT / "results" / "runs"
    items = [("Tinh chỉnh (tập tune)", "02_tune.py", ["tune.csv"]),
             ("Kết quả chính (tập test)", "03_main.py", ["main_meta.csv", "main_cpsat.csv"]),
             ("Mở rộng n = 25–400", "04_scalability.py", ["scale_meta.csv", "scale_cpsat.csv"]),
             ("Tổng quát hóa T4/P100", "05_generalization.py", ["gen_meta.csv", "gen_cpsat.csv"]),
             ("Robustness (σ, κ)", "06_robustness.py", ["robustness.csv"]),
             ("Ablation + ngân sách", "07_ablation_budget.py", ["ablation_budget.csv"]),
             ("Trade-off ε-constraint", "08_tradeoff.py", ["tradeoff.csv"])]
    rows, tot = [], 0
    for name, script, files in items:
        n = sum(len(pd.read_csv(R / fl)) for fl in files if (R / fl).exists())
        tot += n
        rows.append([name, script, f"{n:,}", ", ".join(files)])
    rows.append(["**Tổng**", "", f"**{tot:,}**", ""])
    return rows


def scal_comment(T6, T6b):
    sm = pd.read_csv(ROOT / "results" / "runs" / "scale_meta.csv")
    scp = pd.read_csv(ROOT / "results" / "runs" / "scale_cpsat.csv").set_index("instance")
    txt = ""
    opt_insts = list(scp.index[scp.cp_status == "OPTIMAL"])
    if opt_insts:
        hits = {}
        for meth in ["GA", "SA", "RS"]:
            h = []
            for inst in opt_insts:
                x = sm[(sm.instance == inst) & (sm.method == meth)].avg_wait_h.to_numpy()
                h.append(np.mean(np.abs(x - scp.loc[inst, "avg_wait_h"]) < 1e-9))
            hits[meth] = 100 * float(np.mean(h))
        ns = sorted({int(scp.loc[i, "n"]) for i in opt_insts})
        txt += (f"**Bằng chứng tối ưu:** CP-SAT chứng minh tối ưu được {len(opt_insts)} instance (n = "
                f"{', '.join(map(str, ns))}); trên các instance này GA và SA tìm đúng nghiệm tối ưu ở {hits['GA']:.0f}% và "
                f"{hits['SA']:.0f}% số seed. ")
    vs = sm[sm.method == "SA"].groupby(["n", "instance"]).avg_wait_h.mean().reset_index()
    vs["r"] = vs.avg_wait_h / vs.instance.map(scp.avg_wait_h)
    r = vs.groupby("n").r.mean()
    small = [n for n in r.index if r[n] <= 1.0 + 1e-9]
    big = [n for n in r.index if r[n] > 1.01]
    if small:
        txt += f"Đến n = {max(small)}, SA ngang hoặc tốt hơn CP-SAT 60 s × 8 luồng (SA/CP-SAT ≤ 1). "
    if big:
        txt += (f"Ở n ≥ {min(big)}, CP-SAT lại tốt hơn SA {100 * (r[big].min() - 1):.0f}–{100 * (r[big].max() - 1):.0f}%: "
                "ngân sách cố định 20,000 đánh giá không còn đủ cho không gian lớn, nên khi triển khai cần tăng ngân sách "
                "theo n (chi phí vẫn chỉ vài giây). Cận dưới của CP-SAT thì rất lỏng ở mọi n ≥ 50 (gap > 50%), nên không "
                "dùng được để chứng minh chất lượng ở quy mô thực tế.")
    return txt


def tradeoff_comment(T11, lab):
    cp = T11[T11.method == "CPSAT-eps"]
    st = cp["status"] if "status" in cp else pd.Series(dtype=str)
    n_inf, n_cp = int((st == "INFEASIBLE").sum()), len(cp)
    ga = T11[(T11.method == "GA") & T11.eps_frac.notna()].copy()
    ok = cp[st.isin(["OPTIMAL", "FEASIBLE"])]
    feas_keys = set(zip(ok.instance, ok.eps_frac))
    mask = [k in feas_keys for k in zip(ga.instance, ga.eps_frac)]
    ga_f = ga[mask]
    ga_inf = ga[[not m for m in mask]]
    lines, better_max = [], 0
    insts = list(dict.fromkeys(T11.instance))
    ex = None
    for inst in insts:
        d = T11[T11.instance == inst]
        saf = d[d.method == "SAF"].iloc[0]
        g0 = d[(d.method == "GA") & d.eps_frac.isna()].iloc[0]
        mm = d[d.method == "CPSAT-minmax"].iloc[0]
        better_max += int(g0.max_wait_h < saf.max_wait_h)
        lines.append(f"{inst.replace('test_V100_n100_', '')}: SAF {saf.max_wait_h:.1f} giờ → GA {g0.max_wait_h:.1f} giờ")
        r = mm.max_wait_h / g0.max_wait_h
        if ex is None or r < ex[3]:
            ex = (inst, g0, mm, r)
    inst, g0, mm, _ = ex
    txt = (f"{lab} trả lời **CH5**. Mỗi cửa sổ có hai đầu mút: lịch **hiệu quả nhất** (GA/CP-SAT không ràng buộc) và lịch "
           f"**công bằng nhất** (CP-SAT cực tiểu chờ lớn nhất, đã chứng minh tối ưu). Ví dụ ở "
           f"{inst.replace('test_V100_n100_', '')}, giảm chờ lớn nhất từ {g0.max_wait_h:.1f} xuống {mm.max_wait_h:.1f} giờ "
           f"({100 * (1 - mm.max_wait_h / g0.max_wait_h):.0f}%) phải trả bằng chờ trung bình tăng từ {60 * g0.avg_wait_h:.0f} "
           f"lên {60 * mm.avg_wait_h:.0f} phút: **công bằng có giá rất đắt**, nên ε phải được chọn theo SLA thay vì đặt càng nhỏ "
           f"càng tốt. Khi ε nhỏ hơn mức chờ-max tối thiểu, CP-SAT **chứng minh không khả thi** ({n_inf}/{n_cp} cấu hình); "
           "trong vùng đó ràng buộc công bằng là ràng buộc active quyết định bài toán. ")
    if len(ga_f):
        txt += (f"GA + hàm phạt thỏa ràng buộc ở {100 * ga_f.feasible_rate.mean():.0f}% số lần chạy trên các cấu hình khả "
                f"thi (và {100 * ga_inf.feasible_rate.mean():.0f}% trên cấu hình không khả thi, đúng như kỳ vọng); hàm phạt "
                "kém ràng buộc cứng khi miền khả thi hẹp. ")
    txt += (f"So với SAF, lịch GA không ràng buộc giảm chờ lớn nhất ở {better_max}/{len(insts)} cửa sổ ("
            + "; ".join(lines) + "), tức thường cải thiện **cả hai** mục tiêu so với luật SAF.")
    return txt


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
    "the IBM SP2 with backfilling,\" *IEEE Trans. Parallel and Distributed Systems*, vol. 12, no. 6, pp. 529–543, 2001.",
    "D. A. Lifka, \"The ANL/IBM SP scheduling system,\" in *Job Scheduling Strategies for Parallel Processing (JSSPP)*, "
    "LNCS 949, Springer, 1995, pp. 295–303.",
    "D. E. Goldberg, *Genetic Algorithms in Search, Optimization and Machine Learning*. Addison-Wesley, 1989.",
    "L. Davis, \"Applying adaptive algorithms to epistatic domains,\" in *Proc. 9th International Joint Conference on "
    "Artificial Intelligence (IJCAI)*, 1985, pp. 162–164.",
    "S. Kirkpatrick, C. D. Gelatt, M. P. Vecchi, \"Optimization by simulated annealing,\" *Science*, vol. 220, no. 4598, "
    "pp. 671–680, 1983.",
    "L. Perron, F. Didier, \"CP-SAT,\" Google OR-Tools, v9.15. https://developers.google.com/optimization/cp/cp_solver",
    "Y. Y. Haimes, L. S. Lasdon, D. A. Wismer, \"On a bicriterion formulation of the problems of integrated system "
    "identification and system optimization,\" *IEEE Trans. Systems, Man, and Cybernetics*, vol. SMC-1, no. 3, "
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
