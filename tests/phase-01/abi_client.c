#include "crystal_core.h"

#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(condition) do { \
    if (!(condition)) { \
        fprintf(stderr, "line %d: %s\n", __LINE__, #condition); \
        exit(EXIT_FAILURE); \
    } \
} while (0)

int main(void)
{
    CHECK(sizeof(CrystalConfig) == CRYSTAL_CONFIG_SIZE);
    CHECK(sizeof(CrystalCommand) == CRYSTAL_COMMAND_SIZE);
    CHECK(sizeof(CrystalSnapshot) == CRYSTAL_SNAPSHOT_SIZE);
    CHECK(sizeof(CrystalEvent) == CRYSTAL_EVENT_SIZE);
    CHECK(offsetof(CrystalConfig, seed) == 16);
    CHECK(offsetof(CrystalSnapshot, target_hp) == 20);

    CrystalCore *core = NULL;
    CrystalConfig config = {
        sizeof(config), CRYSTAL_ABI_VERSION, CRYSTAL_CORRIDOR_V1, CRYSTAL_CLASSIC_V1, 0
    };
    CHECK(crystal_create(&config, &core) == CRYSTAL_OK);
    CHECK(core != NULL);
    CrystalCore *other = core;
    config.abi_version++;
    CHECK(crystal_create(&config, &other) == CRYSTAL_UNSUPPORTED_ABI);
    CHECK(other == NULL);
    config.abi_version = CRYSTAL_ABI_VERSION;
    config.size--;
    CHECK(crystal_create(&config, &other) == CRYSTAL_INVALID_ARGUMENT);
    CHECK(other == NULL);
    config.size = sizeof(config);
    config.profile = 0;
    CHECK(crystal_create(&config, &other) == CRYSTAL_UNSUPPORTED_FIXTURE);
    CHECK(other == NULL);
    config.profile = CRYSTAL_CLASSIC_V1;
    config.seed = UINT32_MAX;
    CHECK(crystal_create(&config, &other) == CRYSTAL_OK);
    config.seed = 17;

    CrystalSnapshot state;
    CHECK(crystal_get_snapshot(core, &state, sizeof(state) - 1) == CRYSTAL_INVALID_ARGUMENT);
    CHECK(crystal_get_snapshot(core, &state, sizeof(state)) == CRYSTAL_OK);
    CHECK(state.size == sizeof(state) && state.tick == 0 && state.mode == CRYSTAL_WORLD);
    CHECK(state.rng == 0 && state.x == 0 && state.target_hp == 0);

    uint8_t canonical[CRYSTAL_CANONICAL_STATE_SIZE];
    const uint8_t initial[] = {
        1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0,
        0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    };
    CHECK(sizeof(initial) == sizeof(canonical));
    CHECK(crystal_write_canonical_state(core, canonical, sizeof(canonical) - 1)
          == CRYSTAL_INVALID_ARGUMENT);
    CHECK(crystal_write_canonical_state(core, canonical, sizeof(canonical)) == CRYSTAL_OK);
    CHECK(memcmp(canonical, initial, sizeof(canonical)) == 0);

    CrystalCommand command = {sizeof(command), CRYSTAL_ATTACK};
    CrystalEvent events[CRYSTAL_MAX_EVENTS_PER_TICK];
    uint32_t count = UINT32_MAX;
    CHECK(crystal_dispatch(core, &command) == CRYSTAL_INVALID_COMMAND);
    CHECK(crystal_step(core) == CRYSTAL_NO_COMMAND);
    CHECK(crystal_poll_events(core, NULL, 0, sizeof(*events), &count) == CRYSTAL_OK);
    CHECK(count == 0);
    CHECK(crystal_get_snapshot(core, &state, sizeof(state)) == CRYSTAL_OK);
    CHECK(state.tick == 0 && state.x == 0 && state.mode == CRYSTAL_WORLD &&
          state.rng == 0 && state.target_hp == 0);

    command.kind = CRYSTAL_EAST;
    CHECK(crystal_dispatch(core, &command) == CRYSTAL_OK);
    CHECK(crystal_dispatch(core, &command) == CRYSTAL_BUSY);
    CHECK(crystal_write_canonical_state(core, canonical, sizeof(canonical)) == CRYSTAL_BUSY);
    CHECK(memcmp(canonical, initial, sizeof(canonical)) == 0);
    command.kind = CRYSTAL_ATTACK;
    state.x = 500;
    CHECK(crystal_get_snapshot(core, &state, sizeof(state)) == CRYSTAL_OK);
    CHECK(state.tick == 0 && state.x == 0);
    CHECK(crystal_step(core) == CRYSTAL_OK);
    CHECK(crystal_get_snapshot(core, &state, sizeof(state)) == CRYSTAL_OK);
    CHECK(state.tick == 1 && state.x == 1);
    CHECK(crystal_write_canonical_state(core, canonical, sizeof(canonical)) == CRYSTAL_BUSY);
    CHECK(memcmp(canonical, initial, sizeof(canonical)) == 0);
    CHECK(crystal_poll_events(core, events, 2, sizeof(*events) - 1, &count)
          == CRYSTAL_INVALID_ARGUMENT);

    command.kind = CRYSTAL_EAST;
    CHECK(crystal_dispatch(core, &command) == CRYSTAL_BUSY);
    CHECK(crystal_poll_events(core, events, 2, sizeof(*events), &count) == CRYSTAL_OK);
    CHECK(count == 1 && events[0].kind == CRYSTAL_MOVED && events[0].tick == 1);
    CHECK(crystal_write_canonical_state(core, canonical, sizeof(canonical)) == CRYSTAL_OK);
    CHECK(canonical[12] == 1 && canonical[16] == 1);
    CHECK(crystal_poll_events(core, events, 2, sizeof(*events), &count) == CRYSTAL_OK);
    CHECK(count == 0);

    CHECK(crystal_dispatch(core, &command) == CRYSTAL_OK);
    CHECK(crystal_step(core) == CRYSTAL_OK);
    CHECK(crystal_poll_events(core, events, 1, sizeof(*events), &count) == CRYSTAL_BUFFER_TOO_SMALL);
    CHECK(count == 2);
    CHECK(crystal_poll_events(core, events, 2, sizeof(*events), &count) == CRYSTAL_OK);
    CHECK(count == 2 && events[0].kind == CRYSTAL_MOVED && events[1].kind == CRYSTAL_BATTLE_STARTED);
    CHECK(events[0].tick == 2 && events[1].tick == 2);
    CHECK(crystal_dispatch(core, &command) == CRYSTAL_INVALID_COMMAND);

    CHECK(crystal_get_snapshot(other, &state, sizeof(state)) == CRYSTAL_OK);
    CHECK(state.tick == 0 && state.rng == UINT32_MAX);
    for (int i = 0; i < 2; ++i) {
        CHECK(crystal_dispatch(other, &command) == CRYSTAL_OK);
        CHECK(crystal_step(other) == CRYSTAL_OK);
        CHECK(crystal_poll_events(other, events, 2, sizeof(*events), &count) == CRYSTAL_OK);
    }
    command.kind = CRYSTAL_ATTACK;
    CHECK(crystal_dispatch(other, &command) == CRYSTAL_COUNTER_LIMIT);
    CHECK(crystal_step(other) == CRYSTAL_NO_COMMAND);
    CHECK(crystal_get_snapshot(other, &state, sizeof(state)) == CRYSTAL_OK);
    CHECK(state.tick == 2 && state.rng == UINT32_MAX && state.target_hp == 2);

    uint8_t checkpoint[CRYSTAL_CANONICAL_STATE_SIZE];
    CHECK(crystal_write_canonical_state(other, checkpoint, sizeof(checkpoint)) == CRYSTAL_OK);
    CHECK(crystal_restore_checkpoint(other, initial, sizeof(initial) - 1) == CRYSTAL_INVALID_SAVE);
    CHECK(crystal_write_canonical_state(other, canonical, sizeof(canonical)) == CRYSTAL_OK);
    CHECK(memcmp(canonical, checkpoint, sizeof(canonical)) == 0);
    checkpoint[20] = 0;  /* An unrecognized simulation mode. */
    CHECK(crystal_restore_checkpoint(other, checkpoint, sizeof(checkpoint)) == CRYSTAL_INVALID_SAVE);
    CHECK(crystal_write_canonical_state(other, canonical, sizeof(canonical)) == CRYSTAL_OK);
    CHECK(memcmp(canonical, checkpoint, 20) == 0 && canonical[20] == CRYSTAL_BATTLE);
    CHECK(memcmp(canonical + 21, checkpoint + 21, sizeof(canonical) - 21) == 0);
    CHECK(crystal_restore_checkpoint(other, initial, sizeof(initial)) == CRYSTAL_OK);
    CHECK(crystal_write_canonical_state(other, canonical, sizeof(canonical)) == CRYSTAL_OK);
    CHECK(memcmp(canonical, initial, sizeof(canonical)) == 0);
    crystal_destroy(other);
    crystal_destroy(core);
    crystal_destroy(NULL);
    puts("public C ABI client passed");
    return EXIT_SUCCESS;
}
