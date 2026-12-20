import argparse
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[3]
FIELDS = ["instance", "method", "run", "best_k", "time_s", "memory_mb", "status"]
METHOD_ORDER = ["pairwise", "order", "scamo", "cplex_cp", "cplex_mip", "gurobi", "cp_sat",
                "order_nonincremental", "scamo_reference"]


def unpack(source, folder):
    source = Path(source)
    if source.is_dir():
        matches = list(source.rglob("experiment.json"))
    else:
        target = Path(tempfile.mkdtemp(dir=folder))
        with zipfile.ZipFile(source) as archive:
            for name in archive.namelist():
                parts = PurePosixPath(name).parts
                if name.startswith("/") or ".." in parts:
                    raise ValueError(f"{source}: đường dẫn ZIP không hợp lệ {name}")
            archive.extractall(target)
        matches = list(target.rglob("experiment.json"))
    if len(matches) != 1 or not (matches[0].parent / "results.csv").is_file():
        raise ValueError(f"{source}: cần đúng một experiment.json cạnh results.csv")
    return matches[0].parent


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"{path}: cột {reader.fieldnames}, cần {FIELDS}")
        return list(reader)


def shared_settings(settings):
    return {key: value for key, value in settings.items() if key not in ("methods", "packages")}


def merge(sources, output, instances, allow_incomplete=False, replace_errors=False, copy_logs=True):
    output = Path(output)
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"{output} đã có dữ liệu, chọn thư mục mới")
    with tempfile.TemporaryDirectory() as folder:
        experiments = [(Path(source), unpack(source, folder)) for source in sources]
        reference, packages, methods = None, {}, []
        rows, origin = {}, {}
        diagnostics = {}
        for source, directory in experiments:
            settings = json.loads((directory / "experiment.json").read_text(encoding="utf-8"))
            if reference is None:
                reference = settings
            elif shared_settings(settings) != shared_settings(reference):
                raise ValueError(f"{source}: experiment.json khác {experiments[0][0]}")
            for name, version in settings["packages"].items():
                if packages.setdefault(name, version) != version:
                    raise ValueError(f"{source}: {name} {version} khác {packages[name]}")
            methods += [m for m in settings["methods"] if m not in methods]
            for row in read_rows(directory / "results.csv"):
                key = (row["instance"], row["method"], int(row["run"]))
                if key in rows:
                    old = rows[key]
                    if replace_errors and old["status"] == "Error" and row["status"] != "Error":
                        pass
                    elif replace_errors and row["status"] == "Error" and old["status"] != "Error":
                        continue
                    else:
                        raise ValueError(f"{key} có trong cả {origin[key][0]} và {source}")
                rows[key], origin[key] = row, (source, directory)
            if (directory / "sat-diagnostics.csv").is_file():
                with open(directory / "sat-diagnostics.csv", encoding="utf-8-sig", newline="") as stream:
                    reader = csv.DictReader(stream)
                    for row in reader:
                        diagnostics[(row["instance"], row["method"], int(row["run"]), str(source))] = (
                            reader.fieldnames, row)

        methods.sort(key=lambda m: METHOD_ORDER.index(m) if m in METHOD_ORDER else len(METHOD_ORDER))
        expected = {(i, m, r) for i in instances for m in methods for r in range(1, reference["runs"] + 1)}
        missing, extra = sorted(expected - rows.keys()), sorted(rows.keys() - expected)
        if extra:
            raise ValueError(f"Lượt không thuộc thí nghiệm: {extra[:5]}")
        if missing and not allow_incomplete:
            raise ValueError(f"Thiếu {len(missing)} lượt, ví dụ {missing[:5]}")

        keys = sorted(rows, key=lambda k: (k[0], methods.index(k[1]), k[2]))
        output.mkdir(parents=True, exist_ok=True)
        with open(output / "results.csv", "w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows[key] for key in keys)

        merged = dict(reference, methods=methods, packages=packages)
        (output / "experiment.json").write_text(json.dumps(merged, indent=2), encoding="utf-8")

        if copy_logs:
            logs = output / "logs" / "results"
            logs.mkdir(parents=True)
            for key in keys:
                instance, method, run = key
                name = f"{instance}.{method}.run{run}.log"
                log = origin[key][1] / "logs" / "results" / name
                if log.is_file():
                    shutil.copy2(log, logs / name)
                else:
                    print(f"Thiếu log: {name}", file=sys.stderr)

        sources_info = []
        for source, directory in experiments:
            for environment in sorted(directory.glob("environment-*.json")):
                shutil.copy2(environment, output / environment.name)
            digest = hashlib.sha256(source.read_bytes()).hexdigest() if source.is_file() else None
            count = sum(1 for key in keys if origin[key][0] == source)
            sources_info.append(dict(source=source.name, sha256=digest, rows=count))
        (output / "merge-sources.json").write_text(json.dumps(sources_info, indent=2), encoding="utf-8")

        kept = [value for (i, m, r, s), value in diagnostics.items()
                if (i, m, r) in origin and str(origin[(i, m, r)][0]) == s]
        if kept:
            fields = kept[0][0]
            with open(output / "sat-diagnostics.csv", "w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(row for _, row in sorted(
                    kept, key=lambda v: (v[1]["instance"], methods.index(v[1]["method"]), int(v[1]["run"]))))

    statuses = {}
    for row in rows.values():
        statuses[row["status"]] = statuses.get(row["status"], 0) + 1
    print(f"Đã ghép {len(rows)}/{len(expected)} lượt từ {len(sources)} checkpoint vào {output}")
    print("Trạng thái:", dict(sorted(statuses.items())))
    errors = sorted(k for k, row in rows.items() if row["status"] in ("Error", "MemoryLimit"))
    if errors:
        print("Lượt Error/MemoryLimit cần xem log:", errors)
    if missing:
        print(f"Còn thiếu {len(missing)} lượt:", missing)
    return rows, missing


def main():
    parser = argparse.ArgumentParser(description="Ghép checkpoint Kaggle của các đợt thành một bộ kết quả.")
    parser.add_argument("sources", nargs="+", help="checkpoint-*.zip hoặc thư mục chứa experiment.json")
    parser.add_argument("--output", required=True, help="thư mục mới cho kết quả ghép")
    parser.add_argument("--allow-incomplete", action="store_true", help="vẫn ghi khi còn thiếu lượt")
    parser.add_argument("--replace-errors", action="store_true",
                        help="lượt trùng: giữ bản không phải Error (khi chạy lại riêng các lượt lỗi)")
    parser.add_argument("--summary-only", action="store_true", help="giữ log thô trong các checkpoint")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    instances = sorted(path.name for path in (ROOT / "data" / "hb").glob("*.rnd"))
    try:
        merge(args.sources, args.output, instances, args.allow_incomplete, args.replace_errors,
              copy_logs=not args.summary_only)
    except ValueError as error:
        raise SystemExit(f"Lỗi: {error}")


if __name__ == "__main__":
    main()
