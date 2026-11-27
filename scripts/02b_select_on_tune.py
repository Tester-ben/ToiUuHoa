"""Bước 2b – CHỌN PHƯƠNG PHÁP trên tập TUNE (validation), trước khi nhìn tập test.

Đề bài yêu cầu không dùng test set để chọn hyperparameter hoặc quyết định phương pháp thắng. Vì vậy mọi ứng viên
được so sánh trên 5 cửa sổ tune (ngày 6–20) với đúng protocol của thí nghiệm chính:
  - 7 luật điều phối: FIFO không backfill; FIFO/SJF/SAF + backfill (qua SGS); FIFO/SJF/SAF online;
  - RS, GA, SA (cấu hình đã chỉnh ở bước 2), cùng ngân sách 20,000 đánh giá, 5 seed;
  - CP-SAT "cùng thời gian" (1 luồng, giới hạn = thời gian trung vị của GA trên cửa sổ đó) – ứng viên triển khai
    duy nhất của nhóm solver có chi phí tương đương.
Phương pháp có tỉ lệ chờ TB thấp nhất trên tập tune được CHỌN; tập test (bước 3) chỉ dùng để xác nhận.
Kết quả: results/runs/validation_selection.csv (scripts/09_analysis.py lập bảng T12).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gpusched.experiment import run_tasks  # noqa: E402
from gpusched.instance import instances_of  # noqa: E402
from gpusched.utils import RESULTS, setup_console  # noqa: E402


def main():
    setup_console()
    cfg = json.loads((ROOT / "configs" / "experiments.json").read_text(encoding="utf-8"))
    tuned = json.loads((ROOT / "configs" / "tuned.json").read_text(encoding="utf-8"))
    insts = instances_of("tune")
    seeds = range(cfg["tuning"]["seeds"])
    tasks = []
    for name in insts:
        for m in ["FIFO-strict", "FIFO", "SJF", "SAF", "FIFO-online", "SJF-online", "SAF-online"]:
            tasks.append({"exp": "validation", "instance": name, "method": m, "seed": 0, "keep_hist": False})
        for s in seeds:
            base = {"exp": "validation", "instance": name, "seed": s, "budget": cfg["budget"], "keep_hist": False}
            tasks.append({**base, "method": "RS"})
            tasks.append({**base, "method": "GA", "ga": tuned["GA"]})
            tasks.append({**base, "method": "SA", "sa": tuned["SA"]})
    print(f"Chọn phương pháp trên tập tune: {len(insts)} cửa sổ, {len(tasks)} lần chạy")
    df, _ = run_tasks(tasks, workers=cfg["workers"], desc="validation")
    ga_time = df[df.method == "GA"].groupby("instance")["runtime_s"].median()
    cp = [{"exp": "validation", "instance": name, "method": "CPSAT", "seed": 0, "variant": "CPSAT-eqtime",
           "time_limit": round(float(ga_time[name]), 3), "workers": 1} for name in insts]
    df2, _ = run_tasks(cp, workers=1, desc="validation-cpsat")
    out = pd.concat([df, df2], ignore_index=True)
    assert bool(out["feasible"].all()), "Có lịch không khả thi!"
    out.to_csv(RESULTS / "runs" / "validation_selection.csv", index=False)
    key = out["method"].where(out["method"] != "CPSAT", "CPSAT-eqtime")
    print(out.assign(key=key).groupby("key").avg_wait_h.mean().sort_values().round(4).to_string())
    print("Xong.")


if __name__ == "__main__":
    main()
