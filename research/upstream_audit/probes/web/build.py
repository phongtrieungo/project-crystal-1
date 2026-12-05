"""Build native reference and the WebAssembly audit module for the pinned source."""
from pathlib import Path
import re
import shutil
import subprocess
import sys

candidate, site = (Path(arg).resolve() for arg in sys.argv[1:])
probe = Path(__file__).resolve().parent
site.mkdir(parents=True, exist_ok=True)

def run(*args):
    subprocess.run(args, check=True)

common = ["-std=c99", "-I", str(candidate / "src"), "-I", str(candidate / "data/generated"), str(probe / "trace.c")]
native_sources = [candidate / "src/rng.c", candidate / "src/rom.c"]
run("clang", "-arch", "arm64", "-Wall", "-Wextra", "-Werror",
    *common, *native_sources, "-o", site.parent / "native")
with (site.parent / "native.txt").open("wb") as output:
    subprocess.run([site.parent / "native"], check=True, stdout=output)

# Select the source set of the pinned ff1core target, without its platform linker flags.
cmake = (candidate / "CMakeLists.txt").read_text()
sources = re.search(r"set\(SOURCES\n(.*?)\)", cmake, re.S).group(1).split()
frontend = {"src/main.c", "src/audio.c", "src/input.c"}
sources = [source for source in sources if source.startswith("src/") and source not in frontend]
sources += ["src/romdata_storage.c", "src/romdata.c", "src/ff1core.c",
            "src/view3d_world.c", "src/view3d_battle.c"]
exports = [
    "_probe_reset", "_probe_tick", "_probe_ticks", "_probe_digest", "_probe_trace",
    "_ff1_load_rom", "_ff1_init", "_ff1_frame", "_ff1_quit",
]
run("emcc", "--no-entry", "-O2", *common, "-DCRYSTAL_FULL_CORE",
    *(candidate / source for source in sources),
    "-sMODULARIZE=1", "-sEXPORT_NAME=createCrystalProbe",
    "-sEXPORTED_FUNCTIONS=" + ",".join(exports), "-sEXPORTED_RUNTIME_METHODS=ccall",
    "-o", site / "probe.js")
for name in ("standalone.html", "bridge.js"):
    shutil.copyfile(probe / name, site / name)
