from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import cnsplots as cns
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[3]
CSV = ROOT / "experiments/results/kaggle/abp_kaggle_1800s_24g_all/results.csv"
FIGURES = ROOT / "report/figures"
TABLE = ROOT / "report/sections/sat_results_table.tex"
BOUNDS = ROOT / "experiments/benchmark/visualize/hb_bounds.csv"
METHODS = ["pairwise", "order", "scamo"]
LABELS = {"pairwise": "Pairwise", "order": "Order", "scamo": "SCAMO"}
COLORS = {"pairwise": "#0072B2", "order": "#D55E00", "scamo": "#009E73"}
LIMIT = 1800
MARKS = {"Optimal": "O", "Timeout": "T", "MemoryLimit": "M"}


def load_results():
    df = pd.read_csv(CSV, encoding="utf-8-sig")
    df = df[df.method.isin(METHODS)].copy()
    if df.duplicated(["instance", "method", "run"]).any():
        raise ValueError("Duplicate instance/method/run records")
    if len(df) != 72 or df.instance.nunique() != 24 or set(df.run) != {1}:
        raise ValueError("Expected one run for each of 24 instances and three methods")
    if set(df.status) - set(MARKS):
        raise ValueError("Unexpected status; review the analysis")
    if df[df.status == "Optimal"].best_k.isna().any():
        raise ValueError("An optimal run is missing its objective")
    return df.set_index(["instance", "method"]).sort_index()


def write_figures(data):
    cns.setup_matplotlib()
    plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix"})
    instances = sorted(data.index.get_level_values("instance").unique())
    names = [s.removesuffix(".mtx.rnd") for s in instances]
    values = np.array([[data.loc[(name, method), "best_k"] for method in METHODS]
                       for name in instances], dtype=float)
    ub = pd.read_csv(BOUNDS).set_index("instance").loc[instances, "ub"].to_numpy(dtype=float)
    if np.nanmax(values - ub[:, None]) > 0:
        raise ValueError("A recorded value exceeds the published upper bound")
    gap = 100 * (ub[:, None] - values) / ub[:, None]

    fig, ax = plt.subplots(figsize=(5.0, 7.7))
    cmap = plt.get_cmap("Blues_r").copy()
    cmap.set_bad("#ededed")
    mesh = ax.imshow(gap, vmin=0, vmax=100, aspect="auto", cmap=cmap)
    for i, name in enumerate(instances):
        for j, method in enumerate(METHODS):
            row = data.loc[(name, method)]
            k = row.best_k
            mark = MARKS[row.status]
            label = "–" if pd.isna(k) else f"{int(k)} {mark}"
            ax.text(j, i, label, ha="center", va="center", fontsize=7.2,
                    color="white" if np.isfinite(gap[i, j]) and gap[i, j] < 40 else "#161616")
    ax.set_xticks(range(3), [LABELS[m] for m in METHODS])
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(names)), names)
    ax.tick_params(axis="both", length=0, labelsize=7.5)
    ax.set_xticks(np.arange(-.5, 3, 1), minor=True)
    ax.set_yticks(np.arange(-.5, len(names), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=.7)
    ax.tick_params(which="minor", bottom=False, left=False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    cb = fig.colorbar(mesh, ax=ax, location="bottom", pad=.05, fraction=.035)
    cb.set_label(r"$\mathrm{Gap}_{UB}=(UB-k)/UB$ (%)", fontsize=8)
    fig.subplots_adjust(left=.23, right=.98, top=.97, bottom=.08)
    cns.savefig(FIGURES / "sat_best_k.pdf", fig=fig)
    cns.savefig(FIGURES / "sat_best_k.png", fig=fig, dpi=300, transparent=False)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.8, 7.8))
    offsets = [-.24, 0, .24]
    for j, method in enumerate(METHODS):
        for i, name in enumerate(instances):
            row = data.loc[(name, method)]
            marker = {"Optimal": "o", "Timeout": ">", "MemoryLimit": "X"}[row.status]
            x = LIMIT if row.status == "Timeout" else float(row.time_s)
            ax.scatter(x, i + offsets[j], s=24 if marker == "o" else 28,
                       marker=marker, color=COLORS[method],
                       edgecolors="white", linewidths=.35, zorder=3)
    ax.axvline(LIMIT, color="#555555", linewidth=.8, linestyle="--")
    ax.set_xscale("log")
    ax.set_xlim(.4, 3300)
    ax.set_xticks([1, 10, 100, 1000, 1800], ["1", "10", "100", "1000", "1800"])
    ax.set_yticks(range(len(names)), names)
    ax.set_ylim(len(names)-.5, -.5)
    ax.set_xlabel("Wall-clock time (seconds, log scale)")
    ax.tick_params(axis="y", labelsize=7.5, length=0)
    ax.grid(axis="y", color="#dddddd", linewidth=.5)
    fig.legend(handles=[Patch(color=COLORS[m], label=LABELS[m]) for m in METHODS] +
               [Line2D([], [], marker="o", color="#555", linestyle="None", label="Optimal"),
                Line2D([], [], marker=">", color="#555", linestyle="None", label=f"Timeout at {LIMIT} s"),
                Line2D([], [], marker="X", color="#555", linestyle="None", label="Memory limit")],
               loc="lower center", ncol=3, fontsize=7, frameon=False)
    fig.subplots_adjust(left=.20, right=.97, top=.98, bottom=.13)
    cns.savefig(FIGURES / "sat_runtime.pdf", fig=fig)
    cns.savefig(FIGURES / "sat_runtime.png", fig=fig, dpi=300, transparent=False)
    plt.close(fig)


def write_table(data):
    instances = sorted(data.index.get_level_values("instance").unique())
    lines = []
    for name in instances:
        label = name.removesuffix(".mtx.rnd").replace("_", r"\_")
        entries = []
        for method in METHODS:
            row = data.loc[(name, method)]
            k = "--" if pd.isna(row.best_k) else str(int(row.best_k))
            time = {"Optimal": f"{row.time_s:.2f}", "Timeout": "TO", "MemoryLimit": "ML"}[row.status]
            memory = f"{row.memory_mb:.0f}" if pd.notna(row.memory_mb) else "--"
            entries.extend([k, time, memory])
        lines.append(label + " & " + " & ".join(entries) + r" \\")
    TABLE.write_text("\n".join(lines) + "\n" + r"\bottomrule" + "\n", encoding="utf-8")


if __name__ == "__main__":
    FIGURES.mkdir(parents=True, exist_ok=True)
    data = load_results()
    write_figures(data)
    write_table(data)
    print("Wrote SAT comparison figures and table.")
