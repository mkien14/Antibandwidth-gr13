import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from graph_io import load_graph

CSV = ROOT / "experiments/results/kaggle/abp_kaggle_1800s_24g_all/results.csv"
BOUNDS = ROOT / "experiments/benchmark/visualize/hb_bounds.csv"
DATASET_TABLE = ROOT / "report/sections/dataset_table.tex"
GAP_TABLE = ROOT / "report/sections/ub_gap_table.tex"
METHODS = ["pairwise", "order", "scamo", "cplex_cp", "cplex_mip", "gurobi", "cp_sat"]
LABELS = {"pairwise": "SAT Pairwise", "order": "SAT Order", "scamo": "SAT SCAMO",
          "cplex_cp": "CPLEX CP", "cplex_mip": "CPLEX MIP", "gurobi": "Gurobi",
          "cp_sat": "OR-Tools CP-SAT"}


def tex(name):
    return name.removesuffix(".mtx.rnd").replace("_", r"\_")


def load():
    bounds = pd.read_csv(BOUNDS).set_index("instance")
    results = pd.read_csv(CSV, encoding="utf-8-sig")
    if len(results) != 168 or set(results.method) != set(METHODS):
        raise ValueError("Expected 24 instances and seven methods")
    for instance, row in bounds.iterrows():
        V, edges = load_graph(ROOT / "data/hb" / instance)
        if (V, len(edges)) != (row.vertices, row.edges):
            raise ValueError(f"Size of {instance} differs from the published table")
    results = results.join(bounds[["lb", "ub"]], on="instance")
    if (results.best_k > results.ub).any():
        raise ValueError("A recorded value exceeds the published upper bound")
    optimal = results[results.status == "Optimal"]
    if ((optimal.best_k < optimal.lb) | (optimal.best_k > optimal.ub)).any():
        raise ValueError("A proven optimum lies outside the published bounds")
    results["gap"] = 100 * (results.ub - results.best_k) / results.ub
    return bounds, results


def write_dataset_table(bounds, results):
    best = results.groupby("instance").best_k.max()
    proven = results[results.status == "Optimal"].groupby("instance").best_k.max()
    lines = []
    for instance, row in bounds.sort_values(["vertices", "instance"]).iterrows():
        value = f"{int(best[instance])}"
        if instance in proven.index:
            value += "$^{*}$"
        lines.append(f"{tex(instance)} & {row.vertices} & {row.edges} & "
                     f"{row.lb} & {row.ub} & {value} \\\\")
    lines.append(r"\bottomrule")
    DATASET_TABLE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_gap_table(results):
    lines = []
    summary = []
    for method in METHODS:
        data = results[results.method == method]
        recorded = data.dropna(subset=["best_k"])
        row = dict(method=method, recorded=len(recorded),
                   at_ub=int((recorded.gap == 0).sum()),
                   at_lb=int((recorded.best_k >= recorded.lb).sum()),
                   mean=recorded.gap.mean(), median=recorded.gap.median())
        summary.append(row)
        lines.append(f"{LABELS[method]} & {row['recorded']} & {row['at_lb']} & "
                     f"{row['at_ub']} & {row['mean']:.1f} & {row['median']:.1f} \\\\")
    lines.append(r"\bottomrule")
    GAP_TABLE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return pd.DataFrame(summary).set_index("method")


def main():
    bounds, results = load()
    write_dataset_table(bounds, results)
    summary = write_gap_table(results)
    pd.set_option("display.width", 200)
    print(summary.round(2))
    pivot = results.pivot(index="instance", columns="method", values="gap").round(1)
    print(pivot[METHODS].to_string())
    print(f"Wrote {DATASET_TABLE.relative_to(ROOT)} and {GAP_TABLE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
