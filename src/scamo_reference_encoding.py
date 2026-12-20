from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from pysat.solvers import Solver

from scamo_encoding import _decode_model, _upper_bound


BRIDGE_NAME = "scl_clauses.exe" if sys.platform == "win32" else "scl_clauses"
BRIDGE = Path(__file__).resolve().parents[1] / "third_party" / "AntiBandwidthSCL" / "build" / BRIDGE_NAME


def _load_clauses(solver, graph_path, k):
    command = [str(BRIDGE), str(k), graph_path.name]
    expected = None
    count = 0
    with subprocess.Popen(
        command, cwd=graph_path.parent, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, encoding="ascii",
    ) as encoder:
        try:
            for line in encoder.stdout:
                if line.startswith("c ABP clause count "):
                    expected = int(line.split()[-1])
                elif line.startswith("c") or not line.strip():
                    continue
                else:
                    clause = [int(token) for token in line.split()]
                    if clause[-1] != 0:
                        raise ValueError("SCL clause is missing its zero terminator")
                    solver.add_clause(clause[:-1])
                    count += 1
        except BaseException:
            encoder.kill()
            raise
        if encoder.wait():
            raise RuntimeError(f"SCL encoder exited with code {encoder.returncode} at k={k}")

    if count != expected:
        raise RuntimeError(f"Incomplete SCL output at k={k}: read {count} of {expected} clauses")
    return count


def find_max_k(edges, V):
    total_start = perf_counter()
    edges = list(edges)
    if V < 1 or any(not (1 <= u <= V and 1 <= v <= V) or u == v for u, v in edges):
        raise ValueError("Invalid graph")
    labels = list(range(1, V + 1))
    max_k = min((abs(u - v) for u, v in edges), default=V - 1)
    solving_time = 0.0
    variables = 0
    clauses = 0

    start = perf_counter()
    print(f"ABP PHASE encoding {start}", flush=True)
    distinct_edges = {(min(u, v), max(u, v)) for u, v in edges}
    upper_bound = _upper_bound(distinct_edges, V)
    if max_k < upper_bound and not BRIDGE.is_file():
        raise FileNotFoundError("Run python third_party/AntiBandwidthSCL/build_glucose.py")
    print(f"ABP UPPER_BOUND {upper_bound}", flush=True)
    if max_k > 0:
        print(f"ABP SAT k={max_k} valid=True", flush=True)

    with TemporaryDirectory(prefix="abp-scl-") as directory:
        graph_path = Path(directory) / "instance.rnd"
        with graph_path.open("w", encoding="ascii") as graph:
            graph.write(f"instance\n{V} {V} {len(edges)}\n")
            graph.writelines(f"{u} {v}\n" for u, v in edges)
        encoding_time = perf_counter() - start
        print(f"ABP ENCODING_TIME {encoding_time}", flush=True)
        k = max_k + 1
        while k <= upper_bound:
            start = perf_counter()
            print(f"ABP PHASE encoding {start}", flush=True)
            with Solver(name="g3") as solver:
                clauses = _load_clauses(solver, graph_path, k)
                variables = max(0, solver.nof_vars())
                encoding_time += perf_counter() - start

                start = perf_counter()
                print(f"ABP ENCODING_TIME {encoding_time}\nABP VARIABLES {variables}\nABP PHASE solving {start}", flush=True)
                is_sat = solver.solve()
                solving_time += perf_counter() - start
                print(f"ABP SOLVING_TIME {solving_time}\nABP PHASE decoding {perf_counter()}", flush=True)
                if not is_sat:
                    print(f"ABP UNSAT k={k}", flush=True)
                    break

                labels = _decode_model(solver.get_model(), V)
                actual_k = min((abs(labels[u - 1] - labels[v - 1]) for u, v in edges),
                               default=V - 1)
                valid = sorted(labels) == list(range(1, V + 1)) and actual_k >= k
                print(f"ABP SAT k={actual_k} valid={valid}", flush=True)
                if not valid:
                    raise ValueError("Solver returned an invalid labeling")
                max_k = actual_k
                k = actual_k + 1

    print(f"ABP PHASE done {perf_counter()}", flush=True)
    return {
        "max_k": max_k,
        "labels": labels,
        "variables": variables,
        "clauses": clauses,
        "encoding_time": encoding_time,
        "solving_time": solving_time,
        "total_time": perf_counter() - total_start,
        "status": "optimal",
    }
