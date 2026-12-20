from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from run_sat_variants import MANIFEST, ROOT, identity

HERE = Path(__file__).resolve().parent
NOTEBOOK = HERE / "sat_variants_kaggle.ipynb"
ARCHIVE = HERE / "abp_sat_variants_source.zip"


def package():
    for batch in range(10):
        identity(ROOT, batch)
    vendor = ROOT / "third_party" / "AntiBandwidthSCL"
    python_sources = ["graph_io.py", "order_encoding.py", "order_nonincremental_encoding.py",
                      "scamo_encoding.py", "scamo_reference_encoding.py"]
    reference_sources = ["ladder_encoder", "encoder", "clause_cont", "utils", "math_extension"]
    files = [
        *(ROOT / "src" / name for name in python_sources),
        *(ROOT / "data" / "hb").glob("*.rnd"),
        ROOT / "experiments" / "benchmark" / "run_sat_vs_ilp_cp.py",
        HERE / "run_sat_variants.py", HERE / "merge_checkpoints.py",
        *(vendor / "src" / f"{name}.{ext}" for name in reference_sources for ext in ("cpp", "h")),
        *(vendor / name for name in ("glucose_bridge.cpp", "build_glucose.py", "LICENSE")),
    ]
    contents = {path.relative_to(ROOT).as_posix(): path.read_bytes() for path in sorted(files)}
    manifest = json.dumps({name: sha256(data).hexdigest() for name, data in contents.items()},
                          indent=2, sort_keys=True).encode()
    source_hash = sha256(manifest).hexdigest()
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    config = notebook["cells"][1]
    source, replacements = re.subn(r'EXPECTED_SOURCE_SHA256 = "[^"]+"',
                                    f'EXPECTED_SOURCE_SHA256 = "{source_hash}"',
                                    "".join(config["source"]))
    if replacements != 1:
        raise ValueError("Cell cấu hình phải có một giá trị EXPECTED_SOURCE_SHA256.")
    config["source"] = source.splitlines(keepends=True)
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            compile("".join(cell["source"]), str(NOTEBOOK), "exec")
    temporary = ARCHIVE.with_suffix(".tmp")
    with ZipFile(temporary, "w", ZIP_DEFLATED) as archive:
        for name, data in sorted({**contents, MANIFEST: manifest}.items()):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    temporary.replace(ARCHIVE)
    NOTEBOOK.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{ARCHIVE.name}: {len(contents)} file, SHA-256 manifest {source_hash}")


if __name__ == "__main__":
    package()
