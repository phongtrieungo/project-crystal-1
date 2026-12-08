# Lantern Ford town movement and transactions

[P04 · #59](https://github.com/phongtrieungo/project-crystal-1/issues/59) delivers the town portion of the original Classic@1 Lantern Ford fixture under [PH2-P04](../../specs/phase-02/README.md). The opening-slice contract owns the layout, identifiers, dialogue and prices. Encounter resolution, quest state and presentation have separate deliveries.

## Core boundary

Send a `CrystalTownCommand` through the public native ABI. The core validates the current place, direction, target, funds and slot before a fixed tick commits the command. The party snapshot supplies the current place and coin balance. The town snapshot supplies the open-shop state, unequipped items and weapon slot of each party member. At the public boundary, a party member is identified by the zero-based slot established in P03. The fixture adapter translates the wire protocol's actor name when it identifies one slot.

Town commands publish one ordered event through the semantic event poll. The base event polling function reads the same queue and still reports event kind and tick in the original structure. Moving away from the vendor closes the shop. A valid purchase debits and increments inventory atomically. Equip moves a blade from inventory to the chosen slot without debiting funds. Rejected commands preserve tick, RNG, location, resources and the event queue. Weapon power in physical attacks belongs to P05.

## Save compatibility

P04 introduced the 260-byte Lantern Ford V3 canonical payload. See the [seeded encounter entry](seeded-encounters.md#checkpoint-compatibility) for the current writer and V3 compatibility. Its first 232 bytes use the [P03 layout](party-creation.md) with schema word 3. Seven little-endian 32-bit words follow for shop-open state, unequipped reed blades, iron lanterns and the four ordered slot item IDs. Core restore validates the complete candidate before publishing state. The Lantern Ford slot store accepts valid P03 V2 envelopes and writes V3 for new saves, with previous-good recovery across the format change. The native V2 writer remains available for P03 starting state. Corridor retains its original V1 ABI and canonical bytes.

## Verify the delivery

Run `make phase02-town-check` to execute the original party case and PH2-P04 against the delivered native adapter. Run `python3 tests/phase-02/verify_town.py` on a clean revision for machine-readable evidence. That runner reads an independently authored P03 V2 disk checkpoint, compares full canonical bytes around rejected moves and transactions, restores purchased equipment and shop state in a new process, repeats the bytes in a second run, and recovers a previous-good V2 checkpoint after corrupting the new primary. A deliberately altered native build that debits one coin on a rejected purchase must fail at PH2-P04 step 21. The intact candidate must pass the same oracle.
