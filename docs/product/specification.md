# Product specification

### 2.1. Product vision

Create a modern, visually rich interpretation of the original Final Fantasy adventure while preserving its fundamental identity: four-member parties, turn-based combat, character classes, exploration, equipment progression and a world gradually unlocked through story events.

The project should modernize the experience without transforming it into a different genre.

The original campaign follows four companions facing an apparent prediction of their own choices. Preserve genuine victories, give optional routes lasting consequences and keep required discoveries accessible along the main path. See the [campaign narrative brief](../../specs/campaign-narrative/README.md) for writer-facing spoilers and open decisions.

### 2.2. Product pillars

**Faithfulness**

Preserve the original world progression, character classes and fundamental RPG systems.

**Modern playability**

Reduce unnecessary friction, improve combat pacing, controls and accessibility.

**Visual modernization**

Reinterpret the original tile-based world as handcrafted three-dimensional environments with pixel-art characters.

**Extensibility**

Support mods, replacement assets, balancing changes and potentially entirely original RPG campaigns.

**Portability**

One source of game rules shared by desktop, mobile and browser implementations.

### 2.3. Functional requirements

| ID | Module | Requirements | Priority |
|--------|--------|--------|--------|
| FR-01 | ROM importer | Validate and decode supported ROM | P0 |
| FR-02 | Party creation | Four characters, six original classes | P0 |
| FR-03 | World exploration | Movement, collision, transitions | P0 |
| FR-04 | Interaction | NPCs, dialogue, treasure, triggers | P0 |
| FR-05 | Battle | Turn-based combat, spells, items, fleeing | P0 |
| FR-06 | Progression | EXP, levels, statistics, class promotion | P0 |
| FR-07 | Inventory | Items, equipment, buying and selling | P0 |
| FR-08 | Quest system | Original story flags and progression | P0 |
| FR-09 | Save system | Versioned saves and backups | P0 |
| FR-10 | Rendering | HD-2D environments and characters | P0 |
| FR-11 | Input | Keyboard, controller, touch | P0 |
| FR-12 | Settings | Graphics, audio, accessibility, controls | P1 |
| FR-13 | Enhanced rules | Configurable quality-of-life improvements | P1 |
| FR-14 | Localization | English, Vietnamese initially | P1 |
| FR-15 | Modding | External content replacement packs | P2 |
| FR-16 | Platform services | Platform-specific storage and lifecycle | P1 |

Vietnamese localization is a proposed addition rather than an explicit requirement. It should be relatively inexpensive if the localization architecture is established early.

### 2.4. Enhanced gameplay rules

For Project Crystal’s original campaign, follow the [approved design decisions](../../specs/chapter-01/design-decisions.md). Both profiles share authored encounters, original HD-2D art and turn-based battle staging. The encounter split is an approved target. Existing prototype behavior and reference evidence remain unchanged.

Avoid redesigning the balancing system during the initial port. Establish original behavior first, then apply explicitly specified enhancements.

| Feature | Original behavior | Proposed enhancement |
|--------|--------|--------|
| Invalid attack target | Can waste a physical attack | Automatic retargeting |
| Magic bugs | Original implementation | Correct documented bugs |
| Inventory | Hardware-driven limitations | Improved capacity and organization |
| Combat pacing | Fixed speed | 1×, 2× and 4× |
| [Reactive defense](../../specs/chapter-01/enhanced-combat.md) | Keep Classic behavior | Turn-based Guard, Cover and Reflect, optional Deflect and Perfect Guard, and bounded Counterattack |
| Ordinary encounters in the original campaign | Classic uses random checks in eligible areas | Enhanced uses visible, avoidable enemies |
| Progression | Fixed rewards | Optional EXP and gold modifiers |
| Saving | Restricted locations | Field saves outside combat |
| Exploration | Limited guidance | Optional minimap and quest journal |
| Equipment | Limited comparison | Preview statistical changes |
| Difficulty | Single baseline | Classic, Normal and Veteran |

Retain the original spell-charge system initially rather than immediately converting it to MP. This preserves an important part of the original game's class and resource-management design.

Every enhancement should have its own specification, tests and versioned rules identifier.

---

## 3. Non-functional requirements

| Requirement | Target |
|--------|--------|
| Desktop frame rate | 60 FPS at 1080p |
| Desktop higher refresh | Optional 120 FPS rendering |
| Mobile frame rate | Stable 30 FPS minimum, 60 preferred |
| Web frame rate | Stable 30 FPS on supported devices |
| Desktop memory | Target below 1 GB |
| Mobile memory | Target below 512 MB |
| Initial loading | Target below 5 seconds on desktop |
| Map transition | Target below 500 ms when preloaded |
| Offline play | Required after content import |
| Game logic | Deterministic under identical supported inputs |
| Save reliability | Atomic writes and recoverable backups |
| Resolution | Responsive UI across aspect ratios |
| Accessibility | Scalable text, remappable input, reduced motion |
| Telemetry | None by default |
| Network dependency | None for single-player gameplay |

Performance figures are engineering targets, not measured results.

Rendering can run at any supported frame rate, but gameplay progression must not depend on rendering speed.
