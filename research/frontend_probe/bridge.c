/* Disposable frontend transport probe. All outcomes come from the public core. */
#include "crystal_core.h"

#include <stdio.h>

static CrystalCore *core;
static char message[512];

const char *probe_exchange(int intent)
{
    CrystalResult status;
    if (intent == 0) {
        crystal_destroy(core);
        core = NULL;
        const CrystalConfig config = {
            CRYSTAL_CONFIG_SIZE, CRYSTAL_ABI_VERSION, CRYSTAL_LANTERN_FORD_V1, CRYSTAL_CLASSIC_V1, 7
        };
        const CrystalPartySubmission party = {CRYSTAL_PARTY_SUBMISSION_SIZE, 4,
            {{CRYSTAL_WARDEN_V1, "Ira"}, {CRYSTAL_SPARK_V1, "Neri"},
             {CRYSTAL_RANGER_V1, "Toma"}, {CRYSTAL_MEDIC_V1, "Vale"}}};
        status = crystal_create(&config, &core);
        if (status == CRYSTAL_OK) {
            status = crystal_dispatch_party(core, &party);
        }
    } else if (intent == 5) {
        const CrystalBattleCommand command = {CRYSTAL_BATTLE_COMMAND_SIZE, CRYSTAL_BATTLE_ATTACK, 0, CRYSTAL_MOTE_V1};
        status = crystal_dispatch_battle(core, &command);
    } else {
        const uint32_t directions[] = {0, CRYSTAL_TOWN_NORTH, CRYSTAL_TOWN_EAST,
                                       CRYSTAL_TOWN_SOUTH, CRYSTAL_TOWN_WEST};
        if (intent < 1 || intent > 4) {
            return "{\"error\":\"unknown intent\"}";
        }
        const CrystalTownCommand command = {CRYSTAL_TOWN_COMMAND_SIZE, CRYSTAL_TOWN_MOVE, directions[intent], 0};
        status = crystal_dispatch_town(core, &command);
    }
    if (status == CRYSTAL_OK) {
        status = crystal_step(core);
    }
    CrystalPartySnapshot party;
    CrystalBattleSnapshot battle;
    CrystalSnapshot snapshot;
    CrystalSemanticEvent events[CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK];
    uint32_t count;
    if (crystal_get_party(core, &party, sizeof(party)) != CRYSTAL_OK ||
        crystal_get_battle(core, &battle, sizeof(battle)) != CRYSTAL_OK ||
        crystal_get_snapshot(core, &snapshot, sizeof(snapshot)) != CRYSTAL_OK ||
        crystal_poll_semantic_events(core, events, CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK,
                                     sizeof(events[0]), &count) != CRYSTAL_OK) {
        return "{\"error\":\"native state unavailable\"}";
    }
    int length = snprintf(message, sizeof(message),
        "{\"status\":%d,\"tick\":%u,\"place\":%u,\"target\":%u,\"hp\":%u,\"rng\":%u,\"events\":[",
        status, snapshot.tick, party.place, battle.target, battle.target_hp, party.rng_draws);
    for (uint32_t i = 0; i < count; ++i) {
        length += snprintf(message + length, sizeof(message) - (size_t)length, "%s[%u,%u,%u]",
            i ? "," : "", events[i].event.kind, events[i].subject, events[i].value);
    }
    snprintf(message + length, sizeof(message) - (size_t)length, "]}");
    return message;
}

void probe_destroy(void)
{
    crystal_destroy(core);
    core = NULL;
}
