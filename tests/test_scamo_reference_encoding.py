from contextlib import redirect_stdout
from io import StringIO
from itertools import permutations
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pysat.solvers import Solver
from scamo_reference_encoding import BRIDGE, find_max_k


@unittest.skipUnless(BRIDGE.is_file(), "Build the upstream SCL clause generator first")
class ScamoReferenceTests(unittest.TestCase):
    def test_matches_brute_force(self):
        instances = [
            (3, [(1, 2), (1, 3), (2, 3)]),
            (4, [(1, 2)]),
            (5, [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1)]),
            (6, [(1, 2), (1, 3), (1, 4), (3, 5), (5, 6)]),
        ]
        for V, edges in instances:
            with self.subTest(V=V, edges=edges), redirect_stdout(StringIO()):
                result = find_max_k(edges, V)
                optimum = max(
                    min(abs(labels[u - 1] - labels[v - 1]) for u, v in edges)
                    for labels in permutations(range(1, V + 1))
                )
                self.assertEqual(result["max_k"], optimum)
                self.assertEqual(sorted(result["labels"]), list(range(1, V + 1)))

    def test_restarts_glucose_at_each_threshold(self):
        with patch("scamo_reference_encoding.Solver", wraps=Solver) as solver:
            with redirect_stdout(StringIO()):
                result = find_max_k([(1, 2), (1, 3), (2, 3)], 6)
        self.assertEqual(result["max_k"], 2)
        self.assertEqual(solver.call_count, 2)
        self.assertTrue(all(call.kwargs == {"name": "g3"} for call in solver.call_args_list))
