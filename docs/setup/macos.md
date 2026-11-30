# macOS discovery setup

These commands are a runbook for a later discovery session on an Apple Silicon Mac. Open Terminal in a native arm64 session. Install Apple's command line tools if absent, finish the installer, then verify the toolchain.

```sh
xcode-select -p || xcode-select --install
```

```sh
uname -m
xcrun --find clang
clang --version
git --version
```

If Homebrew is absent, use its installer. In a fresh Apple Silicon shell, load its environment before installing packages. [Homebrew installation](https://brew.sh/)

```sh
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

```sh
eval "$(/opt/homebrew/bin/brew shellenv)"
brew install cmake ninja python cc65 pkgconf sdl3 scons emscripten
brew install --cask godot
cmake --version
ninja --version
python3 --version
ca65 --version
pkg-config --modversion sdl3
scons --version
emcc --version
/Applications/Godot.app/Contents/MacOS/Godot --version
```

Use a private research directory outside the project. Clone once and inventory the revision before running any upstream build instructions. Record the compiler, architecture, package versions and commit in the audit report. Match the Godot export templates and Emscripten version to the engine revision selected for the browser probe.

```sh
cd ~/Projects/project-crystal
git status --short --branch
crystal_lab="$HOME/Projects/project-crystal-research"
mkdir -p "$crystal_lab"/{references,inputs,evidence,build}
git clone https://github.com/elripalda/ff1-recomp.git "$crystal_lab/references/ff1-recomp"
git clone https://github.com/Entroper/FF1Disassembly.git "$crystal_lab/references/FF1Disassembly"
git -C "$crystal_lab/references/ff1-recomp" rev-parse HEAD
git -C "$crystal_lab/references/ff1-recomp" status --short
brew list --versions > "$crystal_lab/evidence/brew-versions.txt"
```

Place your own reference image at the following private path for ROM-dependent probes. Record the whole-file digest and upstream's exact header/revision convention separately.

```sh
shasum -a 256 "$crystal_lab/inputs/reference.nes"
```

Read the pinned checkout's README, build definitions, test entry points and license before running its documented build. If a dependency or target differs, record the actual command and failure in the [audit](../../research/upstream_audit/plan.md). The package list equips the experiments; successful installation alone proves no platform support.
