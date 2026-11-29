from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import cnsplots as cns

ROOT = Path(__file__).resolve().parents[3]
CSV = ROOT / "experiments/results/kaggle/report_scl_nsc/results.csv"
FIGURES = ROOT / "report/figures"
METHODS = ["order", "cplex_cp", "cplex_mip", "gurobi", "cp_sat"]
LABELS = {"order": "SAT Order", "cplex_cp": "CPLEX CP", "cplex_mip": "CPLEX MIP",
          "gurobi": "Gurobi", "cp_sat": "CP-SAT"}
COLORS = {"order": "#0072B2", "cplex_cp": "#D55E00", "cplex_mip": "#CC79A7",
          "gurobi": "#E69F00", "cp_sat": "#009E73"}


def save(fig, name):
    cns.savefig(FIGURES / f"{name}.pdf", fig=fig)
    cns.savefig(FIGURES / f"{name}.png", fig=fig, dpi=300, transparent=False)
    plt.close(fig)


def main():
    df = pd.read_csv(CSV)
    df = df[df.method.isin(METHODS)].copy()
    if len(df) != 120 or df.instance.nunique() != 24 or set(df.run) != {1}:
        raise ValueError("Expected 24 instances and one run for each of five methods")
    if df.duplicated(["instance", "method", "run"]).any() or set(df.status) != {"Optimal", "Timeout"}:
        raise ValueError("Unexpected duplicate or status in the results")
    FIGURES.mkdir(parents=True, exist_ok=True)
    cns.setup_matplotlib()
    plt.rcParams["font.family"] = "DejaVu Sans"
    names = [LABELS[m] for m in METHODS]
    counts = pd.crosstab(df.method, df.status).reindex(index=METHODS, columns=["Optimal", "Timeout"], fill_value=0)

    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    y = np.arange(len(METHODS))
    ax.barh(y, counts["Optimal"], color="#0072B2", label="Optimal")
    ax.barh(y, counts["Timeout"], left=counts["Optimal"], color="#D8DDE2", label="Timeout")
    for i, method in enumerate(METHODS):
        for value, left, color in [(counts.loc[method, "Optimal"], 0, "white"),
                                   (counts.loc[method, "Timeout"], counts.loc[method, "Optimal"], "#222222")]:
            if value:
                ax.text(left + value / 2, i, str(value), ha="center", va="center", color=color, fontsize=9)
    ax.set_yticks(y, names)
    ax.invert_yaxis()
    ax.set_xlim(0, 24)
    ax.set_xticks([0, 6, 12, 18, 24])
    ax.set_xlabel("Number of instances")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 1.16), ncol=2, frameon=False)
    fig.subplots_adjust(left=.20, right=.98, top=.83, bottom=.20)
    save(fig, "optimal_timeout_comparison")

    fig, ax = plt.subplots(figsize=(6.2, 3.7))
    for method in METHODS:
        times = np.sort(df.loc[(df.method == method) & (df.status == "Optimal"), "time_s"].to_numpy())
        if len(times):
            ax.plot(np.arange(1, len(times)+1), times, color=COLORS[method], marker="o",
                    markersize=3.5, linewidth=1.3, label=LABELS[method])
    ax.set_yscale("log")
    ax.set_xlabel("Number of instances proved optimal")
    ax.set_ylabel("Runtime (seconds, log scale)")
    ax.set_xticks(range(1, 10))
    ax.grid(axis="y", color="#dddddd", linewidth=.6)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    fig.subplots_adjust(left=.17, right=.97, top=.96, bottom=.18)
    save(fig, "cactus_runtime_comparison")

    means = df.groupby("method").memory_mb.mean().reindex(METHODS)
    fig, ax = plt.subplots(figsize=(6.6, 3.3))
    ax.barh(y, means, color=[COLORS[m] for m in METHODS])
    for i, value in enumerate(means):
        ax.text(value + 45, i, f"{value:,.2f}", va="center", fontsize=8)
    ax.set_yticks(y, names)
    ax.invert_yaxis()
    ax.set_xlim(0, max(means) * 1.26)
    ax.set_xlabel("Mean sampled peak process-tree RSS (MiB)")
    fig.subplots_adjust(left=.20, right=.97, top=.96, bottom=.20)
    save(fig, "memory_comparison")
    print("Wrote five-method comparison figures.")


if __name__ == "__main__":
    main()
