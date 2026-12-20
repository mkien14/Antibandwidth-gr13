from time import perf_counter

from pysat.solvers import Solver

from order_encoding import _add_assignment_constraints, _add_distance_constraints, varmap


def find_max_k(edges, V):
    total_start = perf_counter()
    edges = list(edges)
    if V < 1 or any(not (1 <= u <= V and 1 <= v <= V) or u == v for u, v in edges):
        raise ValueError("Invalid graph")

    max_k = 0
    labels = [1] if V == 1 else None
    encoding_time = 0.0
    solving_time = 0.0
    clauses = 0
    variables = 0

    for k in range(1, V):
        start = perf_counter()
        print(f"ABP PHASE encoding {start}", flush=True)
        with Solver(name="g3") as solver:
            clauses = _add_assignment_constraints(solver, V)
            if k > 1:
                clauses += _add_distance_constraints(solver, edges, V, k)
            encoding_time += perf_counter() - start
            variables = max(0, solver.nof_vars())

            start = perf_counter()
            print(f"ABP ENCODING_TIME {encoding_time}\nABP VARIABLES {variables}\nABP PHASE solving {start}", flush=True)
            is_sat = solver.solve()
            solving_time += perf_counter() - start
            print(f"ABP SOLVING_TIME {solving_time}\nABP PHASE decoding {perf_counter()}", flush=True)
            if not is_sat:
                print(f"ABP UNSAT k={k}", flush=True)
                break

            positive = {lit for lit in solver.get_model() if lit > 0}
            labels = [
                next((i for i in range(1, V) if varmap(u, i, V) in positive), V)
                for u in range(V)
            ]
            valid = (sorted(labels) == list(range(1, V + 1))
                     and all(abs(labels[u - 1] - labels[v - 1]) >= k for u, v in edges))
            print(f"ABP SAT k={k} valid={valid}", flush=True)
            if not valid:
                raise ValueError("Solver returned an invalid labeling")
            max_k = k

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
