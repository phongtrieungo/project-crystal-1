# System design

## Candidate stack

The table describes the integration to evaluate in discovery. Each tool and version requires validation before pinning.

| Layer | Candidate |
|---|---|
| Game rules | C99 core, isolated behind a versioned ABI |
| Presentation | Godot 4, typed GDScript and custom 3D shaders |
| Binding | C++17 GDExtension, with platform-specific linkage |
| Content pipeline | Python 3, JSON Schema, Blender and LibreSprite |
| Builds | CMake, SCons where required, Emscripten for browser experiments |
| Verification | Upstream suite, CTest, GdUnit4 or GUT, GitHub Actions |
| Dependencies | Pin Git revisions, toolchains and export templates after selection |



### 5.1. Dependency direction

The game core must never depend on Godot, SDL, operating-system UI libraries, graphics hardware or touch controls.

The renderer consumes state and emits player commands.

For example, when the player presses the attack button:

Player selects Attack

Submit BattleCommand

Core validates and resolves action

Core emits BattleEvents

Animation

Damage UI

Sound effect

The graphical frontend does not calculate damage. It merely presents the authoritative result.

### 5.2. Proposed native core API

This is the target adapter interface, not a claim about the existing FF1-recomp API.

```c
typedef struct CrystalCore CrystalCore;

CrystalCore* crystal_create(
    const CrystalConfig* config
);

CrystalResult crystal_load_rom(
    CrystalCore* core,
    const uint8_t* bytes,
    size_t length
);

CrystalResult crystal_dispatch(
    CrystalCore* core,
    const CrystalCommand* command
);

CrystalResult crystal_step(
    CrystalCore* core,
    uint32_t ticks
);

CrystalResult crystal_get_snapshot(
    CrystalCore* core,
    CrystalSnapshot* output
);

size_t crystal_poll_events(
    CrystalCore* core,
    CrystalEvent* output,
    size_t capacity
);

CrystalResult crystal_serialize(
    CrystalCore* core,
    CrystalBuffer* output
);

CrystalResult crystal_deserialize(
    CrystalCore* core,
    const uint8_t* bytes,
    size_t length
);

void crystal_destroy(CrystalCore* core);
```

Additional ABI requirements:

- Explicit memory ownership and deallocation functions.
- Versioned public structures.
- Fixed-width integer types.
- No platform-specific pointers exposed in save files.
- No exceptions crossing the C boundary.
- Initially single-threaded execution.
- Explicit error codes and documented lifecycle rules.
- Stable semantic identifiers for items, actors, maps and events.

This interface makes it possible to replace the upstream core in the future without rewriting the frontend.

### Platform-specific constraints

| Platform | Native integration | Rendering baseline |
|--------|--------|--------|
| macOS | ARM64 dynamic library | Forward+ or Compatibility |
| Windows | x86-64 DLL | Forward+ |
| Linux | x86-64 shared library | Forward+ |
| Android | ARM64 native library | Mobile or Compatibility |
| iOS | Signed/static integration as required | Mobile |
| Web | WebAssembly-compatible extension or custom build | Compatibility |

The browser is the most important architectural risk.

Godot web exports have more restricted rendering and native-extension requirements than desktop builds. A desktop GDExtension cannot simply be copied into a browser export.

Accordingly, WebAssembly feasibility must be tested before the engine architecture is finalized.

### Graphics quality profiles

| Feature | Low / Web | Mobile | Desktop High |
|--------|--------|--------|--------|
| Resolution scale | 75–100% | 80–100% | 100%+ |
| Shadows | Baked or minimal | Limited | Dynamic |
| Bloom | Optional | Low | High |
| Depth of field | Disabled | Optional | Enabled |
| Volumetric fog | Disabled | Disabled | Optional |
| Water reflections | Approximate | Approximate | Enhanced |
| Particle count | Low | Medium | High |
| Render distance | Short | Medium | Long |

## Planned repository layout

| Path | Owner and boundary |
|---|---|
| `core/` | Headless world, battle, party, inventory, events, RNG and saves. Wrap a pinned upstream revision only after ADR-001. |
| `integration/` | C ABI adapter and engine-specific bindings. Translate commands, snapshots and error codes. |
| `game/` | Scenes, camera, audio, UI, shaders, input mapping and platform lifecycle. |
| `tools/` | Local importer, semantic map converter, trace comparator and schema validation. |
| `specs/` | Versioned behavior contracts, rules profiles and content schemas. |
| `tests/` | Unit, integration, parity, golden and export smoke cases. |
| `research/` | Public audit methods and sanitized observation records. Keep private inputs outside the checkout. |
| `.github/workflows/` | Future synthetic fixture checks and reproducible export jobs. |

The importer validates the input revision before decoding into local content packs. Version pack manifests and give original assets stable semantic keys. A scene may override materials and geometry while retaining core collision and trigger coordinates. Save envelopes identify schema, content revision, rules version and RNG state. Validate into a temporary instance before replacing live state. Platform storage owns atomic replacement, previous-good backup and recovery.
