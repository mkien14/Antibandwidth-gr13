import math
import re
import sys
import zipfile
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
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments/benchmark"))

from audit_scamo_structure import audit
from graph_io import load_graph
import order_encoding
import pairwise_encoding
from scamo_encoding import (
    _CounterPool, _add_distance_constraints, _add_nsc_assignment_constraints,
    _build_scamo_blocks, _new_window_pairs,
)

RESULTS = ROOT / "experiments/results/kaggle"
CSV = RESULTS / "report_scl_nsc/results.csv"
V3_DIAGNOSTICS = RESULTS / "abp_kaggle_300s_24g_scamo_v3/sat-diagnostics.csv"
SCAMO_ZIP = RESULTS / "report_scl_nsc/checkpoint-abp_kaggle_300s_24g_scl_nsc_refactor.zip"
FIGURES = ROOT / "report/figures"
TABLE = ROOT / "report/sections/encoding_size_table.tex"
DATA = ROOT / "experiments/benchmark/visualize/encoding_size.csv"
METHODS = ["pairwise", "order", "scamo"]
LABELS = {"pairwise": "Pairwise", "order": "Order", "scamo": "SCAMO"}
COLORS = {"pairwise": "#0072B2", "order": "#D55E00", "scamo": "#009E73"}
MARKERS = {"pairwise": "o", "order": "s", "scamo": "^"}


def save(fig, name):
    cns.savefig(FIGURES / f"{name}.pdf", fig=fig)
    cns.savefig(FIGURES / f"{name}.png", fig=fig, dpi=300, transparent=False)
    plt.close(fig)


def inspect_sat_log(lines):
    info = dict(encoding_reported_s=None, solving_reported_s=None,
                variables=None, last_valid_k=None)
    for line in lines:
        if not line.endswith("\n"):
            continue
        for marker, field, convert in [
            ("ABP ENCODING_TIME ", "encoding_reported_s", float),
            ("ABP SOLVING_TIME ", "solving_reported_s", float),
            ("ABP VARIABLES ", "variables", int),
        ]:
            if line.startswith(marker):
                try:
                    info[field] = convert(line[len(marker):].strip())
                except ValueError:
                    pass
        match = re.fullmatch(r"ABP SAT k=(\d+) valid=True\s*", line)
        if match:
            info["last_valid_k"] = max(info["last_valid_k"] or 0, int(match[1]))
    return info


def load_time_breakdown(results):
    v3 = pd.read_csv(V3_DIAGNOSTICS, encoding="utf-8-sig")
    v3 = v3[v3.method.isin(["pairwise", "order"])]
    rows = []
    for row in v3.itertuples():
        rows.append(dict(instance=row.instance, method=row.method,
                         encoding_s=row.encoding_reported_s or 0.0,
                         solving_s=row.solving_reported_s or 0.0,
                         time_s=row.time_s, variables=row.variables,
                         log_k=row.last_valid_k))
    with zipfile.ZipFile(SCAMO_ZIP) as archive:
        for name in archive.namelist():
            match = re.search(r"logs/results/(.+)\.scamo\.run1\.log$", name)
            if not match:
                continue
            text = archive.read(name).decode("utf-8", errors="replace")
            info = inspect_sat_log(text.splitlines(keepends=True))
            instance = match[1]
            time_s = results.loc[(instance, "scamo"), "time_s"]
            rows.append(dict(instance=instance, method="scamo",
                             encoding_s=info["encoding_reported_s"] or 0.0,
                             solving_s=info["solving_reported_s"] or 0.0,
                             time_s=time_s, variables=info["variables"],
                             log_k=info["last_valid_k"]))
    times = pd.DataFrame(rows).set_index(["instance", "method"]).sort_index()
    if len(times) != 72:
        raise ValueError(f"Expected 72 SAT runs with logs, found {len(times)}")
    for key, row in times.iterrows():
        expected = results.loc[key]
        csv_k = None if pd.isna(expected.best_k) else int(expected.best_k)
        log_k = None if pd.isna(row.log_k) else int(row.log_k)
        if csv_k != log_k or not math.isclose(row.time_s, expected.time_s, rel_tol=1e-9):
            raise ValueError(f"Log and report CSV disagree for {key}: {log_k} vs {csv_k}")
    times[["encoding_s", "solving_s"]] = times[["encoding_s", "solving_s"]].fillna(0.0)
    times["other_s"] = (times.time_s - times.encoding_s - times.solving_s).clip(lower=0)
    times["status"] = results.loc[times.index, "status"]
    return times


def window_sum(V, k):
    return sum(V - j + 1 for j in range(2, k + 1))


def pairwise_size(V, E, k):
    variables = V * V
    assignment = V * V * (V - 1) + 2 * V
    distance = 2 * E * window_sum(V, k)
    return dict(variables=variables, single=assignment + distance,
                cumulative=assignment + distance, cumulative_variables=variables)


def order_size(V, E, k):
    variables = V * (V - 1)
    assignment = V * (V - 2) + math.comb(V, 2) * V
    single = assignment + (E * (V - k + 1) if k > 1 else 0)
    cumulative = assignment + E * window_sum(V, k)
    return dict(variables=variables, single=single, cumulative=cumulative,
                cumulative_variables=variables)


def scamo_size(path, V, edges, k):
    edges = sorted({tuple(sorted(edge)) for edge in edges})
    assignment_aux = 2 * V * (V - 1)
    assignment = 2 * V * (4 * V - 4)
    if k < 2:
        base = V * V + assignment_aux
        return dict(variables=base, single=assignment, cumulative=assignment,
                    cumulative_variables=base)
    pool = _CounterPool(V, edges, V * V + assignment_aux + 1)
    blocks = _build_scamo_blocks(pool, k)
    pairs = _new_window_pairs(pool, blocks, k, k, k - 1)
    aux = pool.next_var - pool.base
    single = assignment + 3 * aux + len(pairs) * len(edges)
    counts = audit(path, [k])["counts"][0]
    return dict(variables=V * V + assignment_aux + aux, single=single,
                cumulative=assignment + counts["scamo_distance_clauses"],
                cumulative_variables=V * V + assignment_aux + counts["scamo_auxiliary_variables"])


class CountingSolver:
    def __init__(self):
        self.clauses = 0
        self.top = 0

    def add_clause(self, clause):
        self.clauses += 1
        self.top = max([self.top, *map(abs, clause)])

    def append_formula(self, clauses):
        for clause in clauses:
            self.add_clause(clause)


def check_formulas(instances=("ibm32.mtx.rnd", "curtis54.mtx.rnd", "will57.mtx.rnd")):
    for name in instances:
        path = ROOT / "data/hb" / name
        V, edges = load_graph(path)
        unique = sorted({tuple(sorted(edge)) for edge in edges})
        for k in (2, 5, 9):
            pw = CountingSolver()
            pairwise_encoding._add_assignment_constraints(pw, V)
            for j in range(2, k + 1):
                pairwise_encoding._add_distance_constraints(pw, edges, V, j)
            od = CountingSolver()
            order_encoding._add_assignment_constraints(od, V)
            for j in range(2, k + 1):
                order_encoding._add_distance_constraints(od, edges, V, j)
            sc = CountingSolver()
            next_var, _ = _add_nsc_assignment_constraints(sc, V)
            cache = {}
            for j in range(2, k + 1):
                next_var, _ = _add_distance_constraints(sc, unique, V, j, next_var, cache)
            E = len(edges)
            expected = [
                (pw.clauses, pairwise_size(V, E, k)["cumulative"]),
                (od.clauses, order_size(V, E, k)["cumulative"]),
                (sc.clauses, scamo_size(path, V, unique, k)["cumulative"]),
                (sc.top, scamo_size(path, V, unique, k)["cumulative_variables"]),
            ]
            for actual, formula in expected:
                if actual != formula:
                    raise AssertionError(f"Formula mismatch on {name}, k={k}: {actual} != {formula}")


def load_sizes(results):
    kref = results.groupby(level="instance").best_k.max().astype(int)
    rows = []
    for instance, k in kref.items():
        path = ROOT / "data/hb" / instance
        V, edges = load_graph(path)
        E = len(edges)
        sizes = {"pairwise": pairwise_size(V, E, k), "order": order_size(V, E, k),
                 "scamo": scamo_size(path, V, edges, k)}
        for method, size in sizes.items():
            rows.append(dict(instance=instance, vertices=V, edges=E, k_ref=k,
                             method=method, **size))
    return pd.DataFrame(rows)


def short(name):
    return name.removesuffix(".mtx.rnd")


def plot_time_share(times):
    instances = sorted(times.index.get_level_values("instance").unique())
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 6.4), sharey=True)
    y = np.arange(len(instances))
    parts = [("encoding_s", "#4C72B0", "Encoding"), ("solving_s", "#DD8452", "Solving"),
             ("other_s", "#C9CED4", "Unattributed")]
    for ax, method in zip(axes, METHODS):
        data = times.xs(method, level="method").reindex(instances)
        left = np.zeros(len(instances))
        for column, color, _ in parts:
            share = 100 * data[column] / data.time_s
            ax.barh(y, share, left=left, color=color, height=.72)
            left += share.to_numpy()
        for i, status in enumerate(data.status):
            if status == "Optimal":
                ax.text(101.5, i, "O", va="center", fontsize=6.5, color="#222222")
        ax.set_title(LABELS[method], fontsize=9)
        ax.set_xlim(0, 108)
        ax.set_xticks([0, 50, 100])
        ax.set_xlabel("Share of run time (%)", fontsize=8)
    axes[0].set_yticks(y, [short(s) for s in instances], fontsize=7)
    axes[0].invert_yaxis()
    handles = [Patch(color=color, label=label) for _, color, label in parts]
    fig.legend(handles=handles, loc="upper center", ncol=3, frameon=False, fontsize=8,
               bbox_to_anchor=(.55, 1.0))
    fig.subplots_adjust(left=.14, right=.98, top=.91, bottom=.08, wspace=.12)
    save(fig, "encoding_time_share")


def plot_sizes(sizes):
    order = sizes.drop_duplicates("instance").sort_values(["vertices", "instance"]).instance.tolist()
    x = np.arange(len(order))
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4))
    for ax, column, title in [(axes[0], "variables", "Variables"), (axes[1], "single", "Clauses")]:
        for method in METHODS:
            data = sizes[sizes.method == method].set_index("instance").reindex(order)
            ax.plot(x, data[column], marker=MARKERS[method], markersize=3.2, linewidth=.9,
                    color=COLORS[method], label=LABELS[method])
        ax.set_yscale("log")
        ax.set_title(title, fontsize=9)
        ax.set_xticks(x, [short(s) for s in order], rotation=90, fontsize=6)
        ax.grid(axis="y", color="#dddddd", linewidth=.6)
    axes[0].legend(frameon=False, fontsize=7.5, loc="upper left")
    fig.subplots_adjust(left=.08, right=.99, top=.92, bottom=.27, wspace=.2)
    save(fig, "encoding_size")


def fmt(value):
    if value >= 1e6:
        return f"{value / 1e6:,.1f}M"
    if value >= 1e3:
        return f"{value / 1e3:,.1f}k"
    return f"{value:,.0f}"


def write_table(sizes):
    lines = []
    for method in METHODS:
        data = sizes[sizes.method == method]
        cells = [LABELS[method]]
        for column in ("variables", "single", "cumulative"):
            cells += [fmt(data[column].median()), fmt(data[column].max())]
        lines.append(" & ".join(cells) + r" \\")
    lines.append(r"\bottomrule")
    TABLE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    results = pd.read_csv(CSV).set_index(["instance", "method"]).sort_index()
    check_formulas()
    times = load_time_breakdown(results)
    sizes = load_sizes(results)

    for (instance, method), row in times.iterrows():
        if method == "scamo" or pd.isna(row.variables):
            continue
        size = sizes[(sizes.instance == instance) & (sizes.method == method)].iloc[0]
        if int(row.variables) != size.variables:
            raise AssertionError(f"Logged variables differ for {instance}/{method}")

    FIGURES.mkdir(parents=True, exist_ok=True)
    cns.setup_matplotlib()
    plt.rcParams["font.family"] = "DejaVu Sans"
    plot_time_share(times)
    plot_sizes(sizes)
    write_table(sizes)
    sizes.to_csv(DATA, index=False)

    pd.set_option("display.width", 200)
    times = times.assign(enc_share=times.encoding_s / times.time_s,
                         solve_share=times.solving_s / times.time_s)
    print("Median shares by method and status:")
    print(times.groupby(["method", "status"])[["enc_share", "solve_share"]].median().round(3))
    print(times.groupby(["method", "status"]).size())
    print("\nFormula sizes (median / max):")
    print(sizes.groupby("method")[["variables", "single", "cumulative", "cumulative_variables"]]
          .agg(["median", "max"]))
    print(f"\nWrote {DATA.relative_to(ROOT)} and {TABLE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
