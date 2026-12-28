"""Vẽ ba biểu đồ vector cho trang 7–9 từ kết quả của chay.py."""

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
OUT = HERE / "figures"
DATA = HERE.parents[1] / "ket_qua"
INK, BLUE, TEAL, ORANGE = "#102F50", "#003F88", "#00776C", "#B55418"
GRID = "#D9E2EC"
FAMILY = "Segoe UI"
GROUPS = ["Phần mềm", "Bán dẫn", "Nền tảng số", "Y tế & Công nghiệp"]


def number(value, signed=False):
    text = f"{value:+.2f}" if signed else f"{value:.2f}"
    return text.replace(".", ",").replace("-", "−")


def axes(left, bottom, top, grid="y"):
    fig, ax = plt.subplots(figsize=(14, 4.95))
    fig.subplots_adjust(left=left, bottom=bottom, right=0.98, top=top)
    for edge in ax.spines.values():
        edge.set_visible(False)
    ax.tick_params(length=0, pad=8)
    ax.set_axisbelow(True)
    ax.grid(axis=grid, color=GRID, linewidth=1)
    return fig, ax


def export(fig, name):
    fig.savefig(OUT / name, metadata={"CreationDate": None})
    plt.close(fig)


def by_sector(data):
    return [next(v for k, v in data.items() if k.startswith(g)) for g in GROUPS]


def investment(results):
    fig, ax = axes(0.065, 0.115, 0.81)
    groups = by_sector(results["thay_doi_theo_nganh"])
    for offset, key, label, color in [
        (-0.25, "capex", "CapEx / doanh thu", BLUE),
        (0, "rd", "R&D / doanh thu", TEAL),
        (0.25, "bien_ln", "Biên lợi nhuận ròng", ORANGE),
    ]:
        values = [g[f"delta_{key}_tb_dpt"] for g in groups]
        bars = ax.bar(np.arange(4) + offset, values, width=0.215, color=color, label=label)
        ax.bar_label(bars, labels=[number(v, True) for v in values], padding=4,
                     fontsize=17, color=INK, fontweight="bold")
    ax.set_xticks(range(4), GROUPS)
    ax.set_xlim(-0.48, 3.48)
    ax.set_ylim(-6.8, 15)
    ax.set_yticks([-5, 0, 5, 10, 15])
    ax.axhline(0, lw=1.2, color="#7B90A6")
    ax.set_ylabel("Điểm phần trăm", labelpad=8)
    ax.legend(ncols=3, loc="lower center", bbox_to_anchor=(0.5, 1.03))
    export(fig, "dau_tu.pdf")


def filings(results):
    fig, ax = axes(0.22, 0.22, 0.85, "x")
    data = by_sector(results["ho_so_genai_theo_nganh"]["theo_nganh"])
    order = sorted(range(4), key=lambda i: -data[i]["tong_ho_so"])
    values = [data[i]["ho_so_trung_binh_moi_dn"] for i in order]
    bars = ax.barh(range(4), values, height=0.56, color=BLUE)
    ax.bar_label(bars, labels=[number(v) for v in values], padding=8,
                 fontsize=19, fontweight="bold", color=INK)
    ax.set_yticks(range(4), [GROUPS[i] for i in order])
    ax.invert_yaxis()
    ax.set_xlim(0, 20)
    ax.set_xticks(range(0, 21, 4))
    ax.set_xlabel("Số hồ sơ bình quân mỗi doanh nghiệp", labelpad=8)
    ax.legend(handles=[Patch(color=BLUE, label="Hồ sơ 10-K, 10-Q và 8-K đề cập GenAI")],
              loc="lower left", bbox_to_anchor=(-0.01, 1.01))
    export(fig, "ho_so.pdf")


def scatter(df):
    fig, ax = axes(0.081, 0.21, 0.83)
    x, y = df["tong_ho_so_genai_23_26"], df["delta_capex_pct"]
    ax.scatter(x, y, s=94, c=BLUE, edgecolors="white", linewidths=0.85,
               label="Mỗi điểm là một doanh nghiệp", alpha=0.85, zorder=3)
    ends = np.array([0, x.max()])
    ax.plot(ends, np.polyval(np.polyfit(x, y, 1), ends), lw=2.8,
            color=ORANGE, label="Đường hồi quy tuyến tính")
    for name, label in [("ORCL", "Oracle"), ("TXN", "Texas Instruments"), ("IBM", "IBM")]:
        i = df.index[df.symbol == name][0]
        left = name == "IBM"
        ax.annotate(label, xy=(x[i], y[i]), xytext=(0, -11) if left else (11, 0),
                    ha="center" if left else "left", va="top" if left else "center",
                    color=INK, textcoords="offset points", fontsize=17, weight="bold")
    ax.set_xticks(range(0, 41, 5))
    ax.set_xlim(-0.8, 40)
    ax.set_ylim(-10, 40)
    ax.axhline(0, lw=1.2, color="#7B90A6")
    ax.set_ylabel("Thay đổi CapEx / doanh thu\n(điểm phần trăm)", fontsize=16)
    ax.set_xlabel("Số hồ sơ đề cập GenAI trong giai đoạn 2023–2026", labelpad=8)
    ax.legend(ncols=2, loc="lower center", bbox_to_anchor=(0.5, 1.005))
    export(fig, "tuong_quan.pdf")


if __name__ == "__main__":
    font_manager.findfont(FAMILY, fallback_to_default=False)
    mpl.rcParams.update({
        "pdf.fonttype": 42, "font.family": FAMILY, "font.size": 19,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
        "ytick.color": INK, "legend.frameon": False, "legend.handlelength": 1.35,
    })
    results = json.loads((DATA / "tom_tat.json").read_text(encoding="utf-8"))["ket_qua"]
    OUT.mkdir(exist_ok=True)
    investment(results)
    filings(results)
    scatter(pd.read_csv(DATA / "bang" / "b2_thay_doi_theo_doanh_nghiep.csv"))
