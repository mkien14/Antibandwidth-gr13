import ast
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from sync_notebook import HERE, read_cells


class KaggleNotebookTests(unittest.TestCase):
    def setUp(self):
        self.cells = read_cells()

    def test_notebook_has_expected_cells_and_no_outputs(self):
        notebook = json.loads((HERE / "abp_kaggle.ipynb").read_text(encoding="utf-8"))
        self.assertEqual(notebook["cells"], self.cells)
        self.assertEqual(len(self.cells), 19)
        for cell in notebook["cells"]:
            if cell["cell_type"] == "code":
                self.assertEqual(cell["outputs"], [])
                self.assertIsNone(cell["execution_count"])

    def source_environment(self, root):
        input_dir, work = root / "input", root / "working"
        input_dir.mkdir()
        work.mkdir()
        return dict(INPUT=input_dir, WORK=work, SETUP=work / "setup",
                    PROJECT=work / "abp_source", SOURCE_LOCATION=None,
                    EXPECTED_SCAMO_SHA256=hashlib.sha256(b"new scamo\n").hexdigest(),
                    Path=Path, BATCH_INDEX=0, BATCH_SIZE=6, RUNS=1,
                    METHODS=["pairwise", "order", "scamo", "cplex_cp", "cplex_mip", "gurobi", "cp_sat"],
                    TIME_LIMIT=300)

    def make_source(self, path, module=b"new scamo\n"):
        (path / "src").mkdir(parents=True)
        (path / "src" / "scamo_encoding.py").write_bytes(module)
        (path / "benchmark").mkdir()
        (path / "benchmark" / "run_sat_vs_ilp_cp.py").touch()
        (path / "data" / "hb").mkdir(parents=True)
        for i in range(24):
            (path / "data" / "hb" / f"graph{i:02d}.rnd").touch()

    def run_source_cell(self, env):
        with redirect_stdout(io.StringIO()):
            exec("".join(self.cells[3]["source"]), env)

    def test_source_selection_ignores_old_copy_and_preserves_results(self):
        with tempfile.TemporaryDirectory() as folder:
            env = self.source_environment(Path(folder))
            self.make_source(env["INPUT"] / "old" / "abp_source", b"old scamo\n")
            expected = env["INPUT"] / "new" / "abp_source"
            self.make_source(expected)
            result = env["WORK"] / "results.csv"
            result.write_bytes(b"preserved")
            self.run_source_cell(env)
            self.assertEqual(env["source"], expected)
            self.assertEqual(len(env["instances"]), 6)
            self.assertEqual(env["attempts"], 42)
            self.assertEqual(result.read_bytes(), b"preserved")
            self.assertEqual((env["PROJECT"] / "src" / "scamo_encoding.py").read_bytes(), b"new scamo\n")

    def test_ambiguous_or_wrong_source_does_not_silently_choose(self):
        with tempfile.TemporaryDirectory() as folder:
            env = self.source_environment(Path(folder))
            a, b = env["INPUT"] / "a", env["INPUT"] / "b"
            self.make_source(a)
            self.make_source(b)
            with self.assertRaises(ValueError):
                self.run_source_cell(env)
            env["SOURCE_LOCATION"] = a
            self.run_source_cell(env)
            (a / "src" / "scamo_encoding.py").write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                self.run_source_cell(env)

    def test_source_zip_and_path_traversal(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            env = self.source_environment(root)
            source = root / "original"
            self.make_source(source)
            archive_path = env["INPUT"] / "abp_kaggle_source.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                for path in source.rglob("*"):
                    if path.is_file():
                        archive.write(path, "abp_source/" + path.relative_to(source).as_posix())
            self.run_source_cell(env)
            self.assertTrue((env["PROJECT"] / "benchmark" / "run_sat_vs_ilp_cp.py").is_file())
            with zipfile.ZipFile(archive_path, "a") as archive:
                archive.writestr("../escape.txt", "bad")
            with self.assertRaises(ValueError):
                env["extract_zip"](archive_path, root / "unpacked")
            self.assertFalse((root / "escape.txt").exists())

    def test_sat_diagnostics_keep_completed_totals_and_ignore_partial_line(self):
        tree = ast.parse("".join(self.cells[-1]["source"]))
        definitions = [node for node in tree.body if isinstance(node, (ast.Import, ast.FunctionDef))]
        env = {}
        exec(compile(ast.Module(body=definitions, type_ignores=[]), "diagnostics", "exec"), env)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scamo.log"
            path.write_text("ABP ENCODING_TIME 10.5\nABP VARIABLES 100\n"
                            "ABP PHASE solving 100\nABP SOLVING_TIME 4\n"
                            "ABP SAT k=7 valid=True\nABP SAT k=99 valid=False\n"
                            "ABP PHASE solving 110\nABP SOLVING_TIME 50", encoding="utf-8")
            result = env["inspect_sat_log"](path)
            self.assertEqual(result, dict(encoding_reported_s=10.5, solving_reported_s=4.0,
                                         variables=100, last_phase="solving", last_valid_k=7))
            self.assertEqual(env["inspect_sat_log"](path.with_name("absent"))["last_phase"], "missing_log")

    def test_sat_diagnostics_detect_csv_log_disagreement(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            results = work / "results"
            log_folder = results / "logs" / "results"
            log_folder.mkdir(parents=True)
            csv_path = results / "results.csv"
            csv_path.write_text(
                "instance,method,run,best_k,time_s,memory_mb,status\n"
                "662_bus.mtx.rnd,scamo,1,,301.053,11247,Timeout\n",
                encoding="utf-8",
            )
            (log_folder / "662_bus.mtx.rnd.scamo.run1.log").write_text(
                "ABP SAT k=30 valid=True\nABP PHASE solving 100\n", encoding="utf-8"
            )
            env = dict(RESULTS=results, CSV_PATH=csv_path, WORK=work,
                       export_checkpoint=lambda: None, FileLink=lambda path: path,
                       display=lambda value: None)
            output = io.StringIO()
            with redirect_stdout(output):
                exec("".join(self.cells[-1]["source"]), env)
            self.assertIn("CSV và log không khớp", output.getvalue())
            self.assertIn("('662_bus.mtx.rnd', 'scamo', '1'), None, 30", output.getvalue())


class MergeCheckpointTests(unittest.TestCase):
    SETTINGS = dict(source_sha256="abc", time_limit=1800, memory_limit_mb=24576, runs=1,
                    methods=["order", "gurobi"], python="3.13.18",
                    packages={"python-sat": "1.9.dev15", "gurobipy": "13.0.3"})

    def make_checkpoint(self, path, rows, settings=None, name="exp"):
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr(f"{name}/experiment.json", json.dumps(settings or self.SETTINGS))
            archive.writestr(f"{name}/environment-{path.stem}.json", "{}")
            lines = ["instance,method,run,best_k,time_s,memory_mb,status"]
            for instance, method, status in rows:
                lines.append(f"{instance},{method},1,5,1800.1,10,{status}")
                archive.writestr(f"{name}/logs/results/{instance}.{method}.run1.log", status)
            archive.writestr(f"{name}/results.csv", "\n".join(lines) + "\n")
        return path

    def merge(self, sources, output, **options):
        from merge_checkpoints import merge
        with redirect_stdout(io.StringIO()):
            return merge(sources, output, ["a.rnd", "b.rnd"], **options)

    def test_merges_disjoint_batches_with_logs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first = self.make_checkpoint(root / "c0.zip", [("a.rnd", "gurobi", "Timeout"),
                                                            ("a.rnd", "order", "Optimal")])
            second = self.make_checkpoint(root / "c1.zip", [("b.rnd", "order", "Timeout"),
                                                             ("b.rnd", "gurobi", "Timeout")])
            rows, missing = self.merge([first, second], root / "out")
            self.assertEqual(missing, [])
            with open(root / "out" / "results.csv", encoding="utf-8-sig") as stream:
                lines = stream.read().splitlines()
            self.assertEqual([line.split(",")[:2] for line in lines[1:]],
                             [["a.rnd", "order"], ["a.rnd", "gurobi"], ["b.rnd", "order"], ["b.rnd", "gurobi"]])
            self.assertEqual(len(list((root / "out" / "logs" / "results").iterdir())), 4)
            self.assertEqual(len(list((root / "out").glob("environment-*.json"))), 2)

    def test_rejects_duplicates_missing_runs_and_other_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            full = [("a.rnd", "order", "Optimal"), ("a.rnd", "gurobi", "Error"),
                    ("b.rnd", "order", "Timeout"), ("b.rnd", "gurobi", "Timeout")]
            first = self.make_checkpoint(root / "c0.zip", full)
            with self.assertRaisesRegex(ValueError, "Thiếu 2"):
                self.merge([self.make_checkpoint(root / "half.zip", full[:2])], root / "o1")
            rerun = self.make_checkpoint(root / "rerun.zip", [("a.rnd", "gurobi", "Timeout")],
                                         dict(self.SETTINGS, methods=["gurobi"],
                                              packages={"gurobipy": "13.0.3"}))
            with self.assertRaisesRegex(ValueError, "có trong cả"):
                self.merge([first, rerun], root / "o2")
            rows, _ = self.merge([first, rerun], root / "o3", replace_errors=True)
            self.assertEqual(rows[("a.rnd", "gurobi", 1)]["status"], "Timeout")
            other = self.make_checkpoint(root / "other.zip", full, dict(self.SETTINGS, time_limit=300))
            with self.assertRaisesRegex(ValueError, "experiment.json"):
                self.merge([first, other], root / "o4")


if __name__ == "__main__":
    unittest.main()
