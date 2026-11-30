# Behavior record template

| Field | What to record |
|---|---|
| Identity | Behavior ID, subsystem, owner, status and affected rules versions |
| Reference | ROM digest/revision, routine or observation, emulator and evidence location |
| Given | Initial map/party/battle state, RNG seed/index, relevant content IDs |
| When | Ordered commands and simulation ticks |
| Then | Ordered events and changed fields with exact values and integer semantics |
| Variants | Boundary cases, Classic expectation, Enhanced override and rationale |
| Verification | Synthetic case ID, private parity case ID, first divergence and reviewer |
| Confidence | Observed, inferred or unresolved, with a test to resolve uncertainty |

A behavior is ready for implementation when the inputs and expected outputs distinguish a passing result from a nearby failure.
