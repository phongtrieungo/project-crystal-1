#include "crystal_core.h"

#include <stdlib.h>
#include <string.h>

struct CrystalCore {
    CrystalSnapshot state;
    uint32_t fixture;
    uint32_t profile;
    uint32_t pending;
    CrystalEvent events[CRYSTAL_MAX_EVENTS_PER_TICK];
    uint32_t event_count;
};

CrystalResult crystal_create(const CrystalConfig *config, CrystalCore **out)
{
    if (out == NULL) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    *out = NULL;
    if (config == NULL || config->size != CRYSTAL_CONFIG_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (config->abi_version != CRYSTAL_ABI_VERSION) {
        return CRYSTAL_UNSUPPORTED_ABI;
    }
    if (config->fixture != CRYSTAL_CORRIDOR_V1 || config->profile != CRYSTAL_CLASSIC_V1) {
        return CRYSTAL_UNSUPPORTED_FIXTURE;
    }

    CrystalCore *core = calloc(1, sizeof(*core));
    if (core == NULL) {
        return CRYSTAL_OUT_OF_MEMORY;
    }
    core->fixture = config->fixture;
    core->profile = config->profile;
    core->state.size = CRYSTAL_SNAPSHOT_SIZE;
    core->state.mode = CRYSTAL_WORLD;
    core->state.rng = config->seed;
    *out = core;
    return CRYSTAL_OK;
}

void crystal_destroy(CrystalCore *core)
{
    free(core);
}

CrystalResult crystal_dispatch(CrystalCore *core, const CrystalCommand *command)
{
    if (core == NULL || command == NULL || command->size != CRYSTAL_COMMAND_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending != 0 || core->event_count != 0) {
        return CRYSTAL_BUSY;
    }

    const CrystalSnapshot *state = &core->state;
    switch (command->kind) {
    case CRYSTAL_EAST:
        if (state->mode != CRYSTAL_WORLD) {
            return CRYSTAL_INVALID_COMMAND;
        }
        if (state->x == UINT32_MAX) {
            return CRYSTAL_COUNTER_LIMIT;
        }
        break;
    case CRYSTAL_ATTACK:
        if (state->mode != CRYSTAL_BATTLE) {
            return CRYSTAL_INVALID_COMMAND;
        }
        if (state->rng == UINT32_MAX) {
            return CRYSTAL_COUNTER_LIMIT;
        }
        break;
    default:
        return CRYSTAL_INVALID_COMMAND;
    }
    if (state->tick == UINT32_MAX) {
        return CRYSTAL_COUNTER_LIMIT;
    }
    core->pending = command->kind;
    return CRYSTAL_OK;
}

static void emit(CrystalCore *core, uint32_t kind)
{
    core->events[core->event_count++] = (CrystalEvent){kind, core->state.tick};
}

CrystalResult crystal_step(CrystalCore *core)
{
    if (core == NULL) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending == 0) {
        return CRYSTAL_NO_COMMAND;
    }

    CrystalSnapshot *state = &core->state;
    ++state->tick;
    if (core->pending == CRYSTAL_EAST) {
        ++state->x;
        emit(core, CRYSTAL_MOVED);
        if (state->x == 2) {
            state->mode = CRYSTAL_BATTLE;
            state->target_hp = 2;
            emit(core, CRYSTAL_BATTLE_STARTED);
        }
    } else {
        const uint32_t damage = 1 + state->rng / 2;
        ++state->rng;
        state->target_hp = damage < state->target_hp ? state->target_hp - damage : 0;
        emit(core, CRYSTAL_HIT);
        if (state->target_hp == 0) {
            state->mode = CRYSTAL_WORLD;
            emit(core, CRYSTAL_BATTLE_WON);
        }
    }
    core->pending = 0;
    return CRYSTAL_OK;
}

CrystalResult crystal_get_snapshot(const CrystalCore *core, CrystalSnapshot *out,
                                   uint32_t out_size)
{
    if (core == NULL || out == NULL || out_size != CRYSTAL_SNAPSHOT_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    *out = core->state;
    return CRYSTAL_OK;
}

static void write_le32(uint8_t *out, uint32_t value)
{
    for (uint32_t byte = 0; byte < 4; ++byte) {
        out[byte] = (uint8_t)(value >> (byte * 8));
    }
}

CrystalResult crystal_write_canonical_state(const CrystalCore *core, uint8_t *out,
                                            uint32_t out_size)
{
    if (core == NULL || out == NULL || out_size != CRYSTAL_CANONICAL_STATE_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending != 0 || core->event_count != 0) {
        return CRYSTAL_BUSY;
    }

    const CrystalSnapshot *state = &core->state;
    const uint32_t words[] = {
        CRYSTAL_CANONICAL_STATE_V1, core->fixture, core->profile, state->tick,
        state->x, state->mode, state->rng, state->target_hp
    };
    for (size_t i = 0; i < sizeof(words) / sizeof(words[0]); ++i) {
        write_le32(out + i * 4, words[i]);
    }
    return CRYSTAL_OK;
}

static uint32_t read_le32(const uint8_t *bytes)
{
    return (uint32_t)bytes[0] | ((uint32_t)bytes[1] << 8) |
           ((uint32_t)bytes[2] << 16) | ((uint32_t)bytes[3] << 24);
}

static int valid_checkpoint_state(const CrystalSnapshot *state)
{
    if (state->tick < state->x || state->rng < state->tick - state->x) {
        return 0;
    }
    const uint32_t attacks = state->tick - state->x;
    if (state->mode == CRYSTAL_BATTLE) {
        return state->x == 2 &&
               ((attacks == 0 && state->target_hp == 2) ||
                (attacks == 1 && state->target_hp == 1));
    }
    return state->mode == CRYSTAL_WORLD && state->target_hp == 0 &&
           (state->x < 2 ? attacks == 0 : attacks == 1 || attacks == 2);
}

CrystalResult crystal_restore_checkpoint(CrystalCore *core, const uint8_t *data,
                                         uint32_t size)
{
    if (core == NULL || data == NULL) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending != 0 || core->event_count != 0) {
        return CRYSTAL_BUSY;
    }
    if (size != CRYSTAL_CANONICAL_STATE_SIZE) {
        return CRYSTAL_INVALID_SAVE;
    }
    if (read_le32(data) != CRYSTAL_CANONICAL_STATE_V1) {
        return CRYSTAL_INCOMPATIBLE_SCHEMA;
    }
    if (read_le32(data + 4) != core->fixture) {
        return CRYSTAL_INCOMPATIBLE_CONTENT;
    }
    if (read_le32(data + 8) != core->profile) {
        return CRYSTAL_INCOMPATIBLE_PROFILE;
    }

    CrystalSnapshot state = {
        CRYSTAL_SNAPSHOT_SIZE, read_le32(data + 12), read_le32(data + 16),
        read_le32(data + 20), read_le32(data + 24), read_le32(data + 28)
    };
    if (!valid_checkpoint_state(&state)) {
        return CRYSTAL_INVALID_SAVE;
    }
    core->state = state;
    return CRYSTAL_OK;
}

CrystalResult crystal_poll_events(CrystalCore *core, CrystalEvent *out, uint32_t capacity,
                                  uint32_t event_size, uint32_t *count)
{
    if (core == NULL || count == NULL || event_size != CRYSTAL_EVENT_SIZE ||
        (out == NULL && capacity != 0)) {
        return CRYSTAL_INVALID_ARGUMENT;
    }

    *count = core->event_count;
    if (capacity < core->event_count) {
        return CRYSTAL_BUFFER_TOO_SMALL;
    }
    if (core->event_count != 0) {
        memcpy(out, core->events, core->event_count * sizeof(*out));
        core->event_count = 0;
    }
    return CRYSTAL_OK;
}
