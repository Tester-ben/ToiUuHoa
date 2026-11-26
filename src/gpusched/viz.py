"""Phong cách biểu đồ thống nhất (matplotlib) – màu theo PHƯƠNG PHÁP, cố định trên mọi hình.

Bảng màu: 3 slot categorical đầu (đã kiểm tra CVD all-pairs bằng validator) cho GA / SA / RS;
CP-SAT là đường tham chiếu màu mực đậm; các baseline là thang xám (định danh bằng nhãn trục/nhãn trực tiếp).
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"

COLOR = {
    "GA": "#2a78d6",
    "SA": "#eb6834",
    "RS": "#1baf7a",
    "CPSAT-60s": INK,
    "CPSAT-eqtime": "#6f6e69",
    "FIFO-strict": "#cfcec7",
    "FIFO": "#b2b1aa",
    "SJF": "#94938c",
    "SAF": "#6f6e69",
}
LABEL = {
    "FIFO-strict": "FIFO (không backfill)",
    "FIFO": "FIFO + backfill",
    "SJF": "SJF + backfill",
    "SAF": "SAF + backfill",
    "RS": "Random Search",
    "GA": "GA",
    "SA": "SA",
    "CPSAT-eqtime": "CP-SAT (cùng thời gian)",
    "CPSAT-60s": "CP-SAT (60 s)",
}
ORDER = ["FIFO-strict", "FIFO", "SJF", "SAF", "RS", "GA", "SA", "CPSAT-eqtime", "CPSAT-60s"]
GPU_COLOR = {"V100": "#2a78d6", "T4": "#eb6834", "P100": "#1baf7a"}


def setup():
    plt.rcParams.update({
        "font.family": ["Segoe UI", "DejaVu Sans"],
        "font.size": 9.5,
        "axes.edgecolor": AXIS,
        "axes.linewidth": 0.8,
        "axes.labelcolor": INK2,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.titlecolor": INK,
        "axes.titlelocation": "left",
        "xtick.color": AXIS,
        "ytick.color": AXIS,
        "xtick.labelcolor": INK2,
        "ytick.labelcolor": INK2,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "grid.linestyle": "-",
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
        "legend.frameon": False,
        "legend.fontsize": 8.5,
        "lines.linewidth": 1.6,
        "lines.solid_capstyle": "round",
        "lines.solid_joinstyle": "round",
    })


def save(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
