from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    build = here / "build"
    build.mkdir(exist_ok=True)
    name = "scl_clauses.exe" if sys.platform == "win32" else "scl_clauses"
    sources = [
        "glucose_bridge.cpp",
        "src/ladder_encoder.cpp",
        "src/encoder.cpp",
        "src/clause_cont.cpp",
        "src/utils.cpp",
        "src/math_extension.cpp",
    ]
    with TemporaryDirectory(dir=build) as temporary:
        output = Path(temporary) / name
        subprocess.run(
            ["g++", "-std=c++11", "-O3", "-DNDEBUG", *sources,
             "-o", str(output.relative_to(here))],
            cwd=here,
            check=True,
        )
        output.replace(build / name)
    print(f"Built third_party/AntiBandwidthSCL/build/{name}")
