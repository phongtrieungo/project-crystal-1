# Verification strategy

| Layer | Fixture and check | Passing result |
|---|---|---|
| Unit | Synthetic party, battle, inventory and map cases. Include integer bounds, exhausted charges, fallen targets and blocked tiles. | Expected fields, events and rejection reasons match the behavior record. |
| ABI/integration | Headless create/load/dispatch/step/snapshot/save/restore/destroy, including invalid command and malformed save. | Errors preserve the previous valid state. Restored session continues the same event sequence. |
| Differential | Privately replay an NES observation using the same revision, starting state, RNG and commands. | Classic matches at each semantic checkpoint. Each Enhanced difference maps to a tested rule ID. |
| Determinism | Repeat on native and browser targets with different frame pacing. Hash a canonical serialization excluding pointers, padding and render time. | Same tick yields the same hash. Log the first divergence. |
| Rendering/input | Original synthetic scene with wall, doorway, NPC and battle target. Exercise keyboard, controller and touch layouts, scaled text and reduced motion. | Interactions remain reachable and readable in each quality profile. Review intentional visual baseline changes. |
| Saves/platform | Interrupt writes, restore backup, migrate prior schema, reject incompatible content, resume on mobile and reload browser storage. | Last valid state remains recoverable. Report unsupported storage explicitly. |
| Performance | Profile a fixed walk and battle on named hardware with resolution, profile, build and sample frame times. | Compare FPS, memory, initial load and transition timings with the [product targets](product/specification.md). |

Public CI runs synthetic unit, contract, save and integration cases on clean builds. Run platform smoke checks for each claimed export. Private parity runs record only cleared hashes, pass/fail counts and behavior IDs for review. Missing ROM-dependent coverage is reported as skipped or blocked. The milestone report includes a manual start-to-bridge playthrough and a replay that resumes from a field save.
