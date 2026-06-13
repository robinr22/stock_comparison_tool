import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.gridspec as gridspec
import numpy as np
import pandas as pd
import os
from datetime import datetime
from load_data import get_ticker_input, load_stocks
from analyse import run_analysis


C = {
    "t1":  "#008CFF",
    "t2":  "#F55D2F",
    "sp":  "#8157CA",
    "vix": "#E52421",
}

GRAY = "#888888"


def style(ax):
    ax.set_facecolor("white")
    ax.tick_params(colors="#444444", labelsize=8)
    for spine in ax.spines.values():
        spine.set_edgecolor("#dddddd")
    ax.grid(True, color="#f0f0f0", linewidth=0.5)


def shade_stress(ax, phases):
    for start, end in phases:
        ax.axvspan(start, end, alpha=0.07, color=C["vix"], linewidth=0)


def make_chart(ticker1, ticker2, prices, results):
    sp500   = results["sp500"]
    vix     = results["vix"]
    p1      = results["p1"]
    p2      = results["p2"]
    phases  = results["phases"]
    stress1 = results["stress1"]
    stress2 = results["stress2"]

    norm = (prices[[ticker1, ticker2]] / prices[[ticker1, ticker2]].iloc[0]) * 100
    sp_n = (sp500 / sp500.iloc[0]) * 100

    fig = plt.figure(figsize=(15, 10))
    fig.patch.set_facecolor("white")

    gs = gridspec.GridSpec(2, 2, figure=fig,
                           hspace=0.38, wspace=0.3,
                           left=0.06, right=0.97,
                           top=0.93,  bottom=0.07)

    ax_main  = fig.add_subplot(gs[0, :])   #top: full-width price chart
    ax_stress = fig.add_subplot(gs[1, 0])  #bottom-left: return per stress phase
    ax_dd     = fig.add_subplot(gs[1, 1])  #bottom-right: drawdown per stress phase

    start_str = prices.index[0].strftime("%b %Y")
    end_str   = prices.index[-1].strftime("%b %Y")
    fig.suptitle(f"{ticker1}  vs  {ticker2}  vs  S&P 500   ({start_str} – {end_str})",
                 fontsize=12, color="#222222", y=0.97)

    # --- main chart ---
    style(ax_main)
    ax_main.plot(norm.index, norm[ticker1], color=C["t1"], linewidth=1.7,
                 label=f"{ticker1}  {p1['total_return']*100:+.1f}%")
    ax_main.plot(norm.index, norm[ticker2], color=C["t2"], linewidth=1.7,
                 label=f"{ticker2}  {p2['total_return']*100:+.1f}%")
    ax_main.plot(sp_n.index, sp_n.values,   color=C["sp"], linewidth=1.1,
                 linestyle="--", alpha=0.75, label="S&P 500")
    ax_main.axhline(100, color="#cccccc", linewidth=0.6, linestyle=":")
    shade_stress(ax_main, phases)

    ax_vix = ax_main.twinx()
    ax_vix.set_facecolor("white")
    ax_vix.fill_between(vix.index, vix.values, alpha=0.06, color=C["vix"])
    ax_vix.plot(vix.index, vix.values, color=C["vix"], linewidth=0.8, alpha=0.4, label="VIX")
    ax_vix.axhline(25, color=C["vix"], linewidth=0.5, linestyle="--", alpha=0.3)
    ax_vix.set_ylabel("VIX", color=C["vix"], fontsize=8)
    ax_vix.tick_params(axis="y", colors=C["vix"], labelsize=7)
    for spine in ax_vix.spines.values():
        spine.set_edgecolor("#dddddd")

    h1, l1 = ax_main.get_legend_handles_labels()
    h2, l2 = ax_vix.get_legend_handles_labels()
    ax_main.legend(h1 + h2, l1 + l2, facecolor="white", edgecolor="#dddddd",
                   fontsize=8, loc="upper left", framealpha=0.95)
    ax_main.set_ylabel("indexed (base = 100)", fontsize=8, color="#444444")
    ax_main.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.0f"))
    plt.setp(ax_main.xaxis.get_majorticklabels(), rotation=20, ha="right", fontsize=7.5)

    #stress phase return bars
    style(ax_stress)

    labels = [f"{s['start'].strftime('%b %y')}\n–{s['end'].strftime('%b %y')}"
              for s in stress1]
    r1 = [s["return"] * 100 for s in stress1]
    r2 = [s["return"] * 100 for s in stress2]
    x  = np.arange(len(labels))
    w  = 0.35

    ax_stress.bar(x - w/2, r1, w, color=C["t1"], alpha=0.85, label=ticker1)
    ax_stress.bar(x + w/2, r2, w, color=C["t2"], alpha=0.85, label=ticker2)
    ax_stress.axhline(0, color="#aaaaaa", linewidth=0.8)
    ax_stress.set_xticks(x)
    ax_stress.set_xticklabels(labels, fontsize=7)
    ax_stress.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax_stress.set_title(f"return during stress phases  (VIX ≥ 25)",
                        fontsize=9, color="#333333", pad=6)
    ax_stress.legend(fontsize=8, facecolor="white", edgecolor="#dddddd")

    #value labels on bars
    for xi, (v1, v2) in enumerate(zip(r1, r2)):
        for xi_off, val, col in [(xi - w/2, v1, C["t1"]), (xi + w/2, v2, C["t2"])]:
            ax_stress.text(xi_off, val + (0.5 if val >= 0 else -1.5),
                           f"{val:.1f}%", ha="center", va="bottom" if val >= 0 else "top",
                           fontsize=6.5, color=col)

    #stress  phase max drawdown bars
    style(ax_dd)

    d1 = [s["drawdown"] * 100 for s in stress1]
    d2 = [s["drawdown"] * 100 for s in stress2]

    ax_dd.bar(x - w/2, d1, w, color=C["t1"], alpha=0.85, label=ticker1)
    ax_dd.bar(x + w/2, d2, w, color=C["t2"], alpha=0.85, label=ticker2)
    ax_dd.axhline(0, color="#aaaaaa", linewidth=0.8)
    ax_dd.set_xticks(x)
    ax_dd.set_xticklabels(labels, fontsize=7)
    ax_dd.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax_dd.set_title("max drawdown during stress phases",
                    fontsize=9, color="#333333", pad=6)
    ax_dd.legend(fontsize=8, facecolor="white", edgecolor="#dddddd")

    for xi, (v1, v2) in enumerate(zip(d1, d2)):
        for xi_off, val, col in [(xi - w/2, v1, C["t1"]), (xi + w/2, v2, C["t2"])]:
            ax_dd.text(xi_off, val - 0.8, f"{val:.1f}%",
                       ha="center", va="top", fontsize=6.5, color=col)

    folder = f"results_{ticker1}_{ticker2}_{datetime.now().strftime('%Y-%m-%d_%H-%M')}"
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "chart.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"  saved -> {path}\n")


if __name__ == "__main__":
    t1, t2    = get_ticker_input()
    _, prices = load_stocks(t1, t2)
    results   = run_analysis(t1, t2, prices)
    make_chart(t1, t2, prices, results)
