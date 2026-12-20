import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import psutil

from merge_checkpoints import unpack

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "experiments" / "benchmark"))
import run_sat_vs_ilp_cp as runner

EXPERIMENT = "sat_variants_1800s_24g"
MANIFEST = "abp-sat-variants.manifest.json"
METHODS = ("order_nonincremental", "scamo_reference")
PACKAGES = {"python-sat": "1.9.dev15", "psutil": "7.2.2"}
TIME_LIMIT = 1800
MEMORY_LIMIT_MB = 24576
BATCHES = (
    ("494_bus", "bcsstk06", "pores_1"),
    ("662_bus", "ash85", "ibm32"),
    ("can__715", "curtis54"),
    ("dwt__592", "bcspwr01"),
    ("impcol_d", "bcspwr02"),
    ("nos6", "bcsstk07", "impcol_b"),
    ("685_bus", "dwt__234", "bcsstk01"),
    ("sherman4", "will57"),
    ("dwt__503", "bcspwr03"),
    ("can__445", "nos4"),
)


def identity(root, batch):
    dataset = sorted(path.name for path in (root / "data" / "hb").glob("*.rnd"))
    assigned = sorted(f"{name}.mtx.rnd" for group in BATCHES for name in group)
    if len(dataset) != 24 or assigned != dataset:
        raise ValueError("Lịch chạy phải phủ đúng 24 đồ thị, mỗi đồ thị một lần.")
    if not 0 <= batch < len(BATCHES):
        raise ValueError("BATCH_INDEX phải từ 0 đến 9.")
    return {"experiment": EXPERIMENT, "index": batch,
            "instances": [f"{name}.mtx.rnd" for name in BATCHES[batch]]}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def write_csv(path, rows, fields):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def checkpoint(results, archive):
    temporary = archive.with_suffix(".tmp")
    with ZipFile(temporary, "w", ZIP_DEFLATED) as zip_file:
        for path in sorted(results.rglob("*")):
            if path.is_file():
                zip_file.write(path, (Path(results.name) / path.relative_to(results)).as_posix())
    temporary.replace(archive)


def check_identity(directory, experiment, batch):
    for filename, expected in (("experiment.json", experiment), ("batch.json", batch)):
        if json.loads((directory / filename).read_text(encoding="utf-8")) != expected:
            raise ValueError(f"{directory.name}: {filename} không khớp đợt đang chạy.")


def summarize(results):
    diagnostics = []
    for row in read_rows(results / "results.csv"):
        log = results / "logs" / "results" / f'{row["instance"]}.{row["method"]}.run{row["run"]}.log'
        best, status, error = runner.read_log(log)
        expected = int(row["best_k"]) if row["best_k"] else None
        if not log.is_file() or best != expected or (row["status"] == "Optimal" and status != "Optimal"):
            raise ValueError(f"Kết quả và log không khớp: {log.name}")
        if error and row["status"] == "Optimal":
            raise ValueError(f"Log báo lỗi: {log.name}")
        fields = dict(encoding_reported_s=None, solving_reported_s=None, variables=None,
                      last_phase=None, last_valid_k=best)
        markers = {"ENCODING_TIME": ("encoding_reported_s", float),
                   "SOLVING_TIME": ("solving_reported_s", float), "VARIABLES": ("variables", int)}
        with log.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                match = re.fullmatch(r"ABP (\S+) (\S+)[^\n]*\n", line)
                if match:
                    marker, value = match.groups()
                    if marker in markers:
                        name, convert = markers[marker]
                        fields[name] = convert(value)
                    elif marker == "PHASE":
                        fields["last_phase"] = value
        recorded = (fields["encoding_reported_s"] or 0) + (fields["solving_reported_s"] or 0)
        diagnostics.append({**row, **fields, "unattributed_s": round(max(0, float(row["time_s"]) - recorded), 3)})
    if diagnostics:
        write_csv(results / "sat-diagnostics.csv", diagnostics, list(diagnostics[0]))


def read_rows(path):
    runner.read_completed_runs(path)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def preflight(root, memory_limit):
    subprocess.run([sys.executable, str(root / "third_party/AntiBandwidthSCL/build_glucose.py")], check=True)
    with TemporaryDirectory(prefix="abp-preflight-") as folder:
        graph = Path(folder) / "cycle5.rnd"
        graph.write_text("cycle5\n5 5 5\n1 2\n2 3\n3 4\n4 5\n5 1\n", encoding="ascii")
        runner.TIME_LIMIT = 30
        runner.MEMORY_LIMIT_MB = memory_limit
        for method in METHODS:
            log = Path(folder) / f"{method}.log"
            result = runner.run_one(graph, method, log)
            if (result["status"], result["best_k"]) != ("Optimal", 2):
                excerpt = log.read_text(encoding="utf-8", errors="replace")[-2000:]
                raise RuntimeError(f"Kiểm tra {method} thất bại: {result}\n{excerpt}")
    print("Kiểm tra cycle5 · Cả hai phương pháp đạt k=2.", flush=True)


def run_batch(batch_index, work, restore=None, root=ROOT, time_limit=TIME_LIMIT, memory_limit=MEMORY_LIMIT_MB):
    batch = identity(root, batch_index)
    memory = psutil.virtual_memory()
    if memory.available <= memory_limit * 1024**2:
        raise RuntimeError(f"RAM khả dụng {memory.available / 1024**3:.2f} GiB, cần lớn hơn {memory_limit / 1024:.0f} GiB.")
    packages = {name: version(name) for name in PACKAGES}
    if packages != PACKAGES:
        raise RuntimeError(f"Phiên bản thư viện cần {PACKAGES}, hiện có {packages}")
    compiler = subprocess.check_output(["g++", "-dumpfullversion"], text=True).strip()
    experiment = dict(source_sha256=sha256((root / MANIFEST).read_bytes()).hexdigest(),
                      time_limit=time_limit, memory_limit_mb=memory_limit, runs=1, methods=list(METHODS),
                      python=platform.python_version(), packages=packages, gxx=compiler)
    label = f"batch-{batch_index:02d}"
    results = work / EXPERIMENT / label
    archive = work / f"checkpoint-sat-variants-{label}.zip"
    csv_path = results / "results.csv"
    if restore and not csv_path.exists():
        with TemporaryDirectory() as folder:
            restored = unpack(restore, folder)
            check_identity(restored, experiment, batch)
            shutil.copytree(restored, results, dirs_exist_ok=True)
    if not csv_path.exists():
        results.mkdir(parents=True, exist_ok=True)
        write_json(results / "experiment.json", experiment)
        write_json(results / "batch.json", batch)
        write_csv(csv_path, [], runner.FIELDS)
    check_identity(results, experiment, batch)
    planned = [(name, method, 1) for name in batch["instances"] for method in METHODS]
    rows = read_rows(csv_path)
    keys = [(row["instance"], row["method"], int(row["run"])) for row in rows]
    if len(keys) != len(set(keys)) or not set(keys).issubset(planned):
        raise ValueError("CSV có lượt trùng hoặc lượt nằm ngoài đợt đang chạy.")
    if any(row["status"] not in {"Optimal", "Timeout", "MemoryLimit", "Error"} for row in rows):
        raise ValueError("CSV có trạng thái không hợp lệ.")
    if any(row["status"] == "Error" for row in rows):
        checkpoint(results, archive)
        write_csv(csv_path, [row for row in rows if row["status"] != "Error"], runner.FIELDS)

    cpuinfo = Path("/proc/cpuinfo")
    cpu = next((line.split(":", 1)[1].strip() for line in cpuinfo.read_text().splitlines()
                if line.startswith("model name")), platform.processor()) if cpuinfo.exists() else platform.processor()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    write_json(results / f"environment-{timestamp}.json",
               dict(batch_index=batch_index, cpu_model=cpu, logical_cpus=psutil.cpu_count(),
                    total_ram_gib=round(memory.total / 1024**3, 2), platform=platform.platform()))

    completed, _ = runner.read_completed_runs(csv_path)
    pending = [key for key in planned if key not in completed]
    print(f"Đợt {batch_index:02d} · {len(pending)}/{len(planned)} lượt còn lại.", flush=True)
    print(", ".join(batch["instances"]), flush=True)
    print(f"Ngân sách thời gian giải còn lại: {len(pending) * time_limit / 3600:.1f} giờ.", flush=True)
    checkpoint(results, archive)
    try:
        if pending:
            preflight(root, memory_limit)
        runner.TIME_LIMIT = time_limit
        runner.MEMORY_LIMIT_MB = memory_limit
        runner.OUTPUT = csv_path
        runner.RUNS = 1
        for index, (instance, method, run) in enumerate(pending, start=1):
            print(f"[{index}/{len(pending)}] {instance} · {method}", flush=True)
            runner.INSTANCES = [instance]
            runner.METHODS = [method]
            runner.main()
            checkpoint(results, archive)
            saved, _ = runner.read_completed_runs(csv_path)
            if (instance, method, run) not in saved:
                raise RuntimeError("Lượt cuối chưa ghi kết quả. Có thể tiếp tục từ checkpoint.")
            last = read_rows(csv_path)[-1]
            if last["status"] == "Error":
                raise RuntimeError(f"Lỗi khi chạy {instance} · {method}. Kiểm tra log trong checkpoint.")
        summarize(results)
    finally:
        checkpoint(results, archive)
        print(f"Checkpoint: {archive}", flush=True)
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chạy một đợt benchmark Order và SCL.")
    parser.add_argument("--batch", required=True, type=int)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--restore", type=Path)
    args = parser.parse_args()
    run_batch(args.batch, args.work.resolve(), args.restore)
