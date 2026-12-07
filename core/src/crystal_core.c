#include "crystal_core.h"

#include <stdlib.h>
#include <string.h>

struct CrystalCore {
    CrystalSnapshot state;
    uint32_t fixture;
    uint32_t profile;
    uint32_t seed;
    uint32_t pending;
    CrystalEvent events[CRYSTAL_MAX_EVENTS_PER_TICK];
    uint32_t event_count;
    CrystalPartySnapshot party;
    CrystalPartyMember pending_party[CRYSTAL_PARTY_CAPACITY];
};

enum { CREATE_PARTY = 3, STARTING_COINS = 10, STARTING_TONICS = 1 };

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
    if ((config->fixture != CRYSTAL_CORRIDOR_V1 && config->fixture != CRYSTAL_LANTERN_FORD_V1) ||
        config->profile != CRYSTAL_CLASSIC_V1) {
        return CRYSTAL_UNSUPPORTED_FIXTURE;
    }

    CrystalCore *core = calloc(1, sizeof(*core));
    if (core == NULL) {
        return CRYSTAL_OUT_OF_MEMORY;
    }
    core->fixture = config->fixture;
    core->profile = config->profile;
    core->seed = config->seed;
    core->state.size = CRYSTAL_SNAPSHOT_SIZE;
    core->state.mode = CRYSTAL_WORLD;
    if (config->fixture == CRYSTAL_CORRIDOR_V1) {
        core->state.rng = config->seed;
    } else {
        core->party.size = CRYSTAL_PARTY_SNAPSHOT_SIZE;
        core->party.place = CRYSTAL_LANTERN_TOWN_V1;
        core->party.profile = core->profile;
    }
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
    if (core->fixture != CRYSTAL_CORRIDOR_V1) {
        return CRYSTAL_INVALID_COMMAND;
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

static int valid_name(const char *name, size_t length)
{
    const unsigned char *bytes = (const unsigned char *)name;
    for (size_t i = 0; i < length;) {
        unsigned int first = bytes[i++];
        if (first < 0x80) {
            continue;
        }
        if (first < 0xc2 || first > 0xf4) {
            return 0;
        }
        size_t extra = first < 0xe0 ? 1 : first < 0xf0 ? 2 : 3;
        if (length - i < extra) {
            return 0;
        }
        unsigned int codepoint = first & (0x7fU >> (extra + 1));
        for (size_t j = 0; j < extra; ++j) {
            unsigned int next = bytes[i++];
            if ((next & 0xc0) != 0x80) {
                return 0;
            }
            codepoint = (codepoint << 6) | (next & 0x3f);
        }
        const unsigned int minimum[] = {0, 0x80, 0x800, 0x10000};
        if (codepoint < minimum[extra] || codepoint > 0x10ffff ||
            (codepoint >= 0xd800 && codepoint <= 0xdfff)) {
            return 0;
        }
    }
    return length != 0;
}

static int starting_member(const CrystalPartyChoice *choice, CrystalPartyMember *member)
{
    static const uint32_t stats[][3] = {
        [CRYSTAL_WARDEN_V1] = {12, 4, 0},
        [CRYSTAL_SPARK_V1] = {8, 2, 1},
        [CRYSTAL_RANGER_V1] = {10, 3, 0},
        [CRYSTAL_MEDIC_V1] = {9, 2, 0},
        [CRYSTAL_SKIFFHAND_V1] = {11, 3, 0},
        [CRYSTAL_LANTERNIST_V1] = {7, 2, 2}
    };
    const char *end = memchr(choice->name, '\0', sizeof(choice->name));
    if (end == NULL || !valid_name(choice->name, (size_t)(end - choice->name)) ||
        choice->class_id == 0 || choice->class_id >= sizeof(stats) / sizeof(stats[0])) {
        return 0;
    }
    *member = (CrystalPartyMember){0};
    member->choice.class_id = choice->class_id;
    memcpy(member->choice.name, choice->name, (size_t)(end - choice->name));
    member->hp = stats[choice->class_id][0];
    member->power = stats[choice->class_id][1];
    member->charges = stats[choice->class_id][2];
    return 1;
}

CrystalResult crystal_dispatch_party(CrystalCore *core, const CrystalPartySubmission *submission)
{
    if (core == NULL || submission == NULL || submission->size != CRYSTAL_PARTY_SUBMISSION_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending != 0 || core->event_count != 0) {
        return CRYSTAL_BUSY;
    }
    if (core->fixture != CRYSTAL_LANTERN_FORD_V1 || core->party.count != 0) {
        return CRYSTAL_INVALID_COMMAND;
    }
    if (submission->count != CRYSTAL_PARTY_CAPACITY) {
        return CRYSTAL_INVALID_PARTY_SIZE;
    }

    CrystalPartyMember members[CRYSTAL_PARTY_CAPACITY];
    for (size_t slot = 0; slot < CRYSTAL_PARTY_CAPACITY; ++slot) {
        if (!starting_member(&submission->members[slot], &members[slot])) {
            return CRYSTAL_INVALID_PARTY_MEMBER;
        }
    }
    memcpy(core->pending_party, members, sizeof(members));
    core->pending = CREATE_PARTY;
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
    if (core->pending == CREATE_PARTY) {
        core->party.count = CRYSTAL_PARTY_CAPACITY;
        core->party.coins = STARTING_COINS;
        core->party.tonics = STARTING_TONICS;
        memcpy(core->party.members, core->pending_party, sizeof(core->party.members));
        emit(core, CRYSTAL_PARTY_CREATED);
    } else if (core->pending == CRYSTAL_EAST) {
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

CrystalResult crystal_get_party(const CrystalCore *core, CrystalPartySnapshot *out,
                                uint32_t out_size)
{
    if (core == NULL || out == NULL || out_size != CRYSTAL_PARTY_SNAPSHOT_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->fixture != CRYSTAL_LANTERN_FORD_V1) {
        return CRYSTAL_UNSUPPORTED_FIXTURE;
    }
    *out = core->party;
    return CRYSTAL_OK;
}

static void write_le32(uint8_t *out, uint32_t value)
{
    for (uint32_t byte = 0; byte < 4; ++byte) {
        out[byte] = (uint8_t)(value >> (byte * 8));
    }
}

static void write_party_state(const CrystalCore *core, uint8_t *out)
{
    const CrystalPartySnapshot *party = &core->party;
    const uint32_t words[] = {
        CRYSTAL_CANONICAL_STATE_V2, core->fixture, core->profile, core->seed,
        core->state.tick, party->place, party->rng_draws, party->count, party->coins, party->tonics
    };
    for (size_t i = 0; i < sizeof(words) / sizeof(words[0]); ++i) {
        write_le32(out + i * 4, words[i]);
    }
    out += sizeof(words);
    for (size_t slot = 0; slot < CRYSTAL_PARTY_CAPACITY; ++slot) {
        const CrystalPartyMember *member = &party->members[slot];
        memcpy(out, member->choice.name, CRYSTAL_PARTY_NAME_SIZE);
        out += CRYSTAL_PARTY_NAME_SIZE;
        write_le32(out, member->choice.class_id);
        write_le32(out + 4, member->hp);
        write_le32(out + 8, member->power);
        write_le32(out + 12, member->charges);
        out += 16;
    }
}

CrystalResult crystal_write_canonical_state(const CrystalCore *core, uint8_t *out,
                                            uint32_t out_size)
{
    if (core == NULL || out == NULL) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    const uint32_t size = core->fixture == CRYSTAL_CORRIDOR_V1 ?
                          CRYSTAL_CANONICAL_STATE_SIZE : CRYSTAL_PARTY_STATE_SIZE;
    if (out_size != size) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending != 0 || core->event_count != 0) {
        return CRYSTAL_BUSY;
    }
    if (core->fixture == CRYSTAL_LANTERN_FORD_V1) {
        write_party_state(core, out);
        return CRYSTAL_OK;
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

static CrystalResult restore_party_state(CrystalCore *core, const uint8_t *data)
{
    const uint32_t seed = read_le32(data + 12);
    const uint32_t tick = read_le32(data + 16);
    CrystalPartySnapshot party = {
        .size = CRYSTAL_PARTY_SNAPSHOT_SIZE,
        .place = read_le32(data + 20),
        .rng_draws = read_le32(data + 24),
        .count = read_le32(data + 28),
        .coins = read_le32(data + 32),
        .tonics = read_le32(data + 36),
        .profile = core->profile
    };
    if (party.place != CRYSTAL_LANTERN_TOWN_V1 || party.rng_draws != 0) {
        return CRYSTAL_INVALID_SAVE;
    }
    if (party.count == CRYSTAL_PARTY_CAPACITY) {
        if (tick != 1 || party.coins != STARTING_COINS || party.tonics != STARTING_TONICS) {
            return CRYSTAL_INVALID_SAVE;
        }
    } else if (party.count != 0 || tick != 0 || party.coins != 0 || party.tonics != 0) {
        return CRYSTAL_INVALID_SAVE;
    }

    const uint8_t *record = data + 40;
    for (size_t slot = 0; slot < CRYSTAL_PARTY_CAPACITY; ++slot) {
        CrystalPartyChoice choice = {.class_id = read_le32(record + CRYSTAL_PARTY_NAME_SIZE)};
        memcpy(choice.name, record, sizeof(choice.name));
        const CrystalPartyMember *member = &party.members[slot];
        if (slot < party.count && !starting_member(&choice, &party.members[slot])) {
            return CRYSTAL_INVALID_SAVE;
        }
        record += CRYSTAL_PARTY_NAME_SIZE;
        if (memcmp(member->choice.name, choice.name, sizeof(choice.name)) != 0 ||
            member->choice.class_id != choice.class_id || member->hp != read_le32(record + 4) ||
            member->power != read_le32(record + 8) || member->charges != read_le32(record + 12)) {
            return CRYSTAL_INVALID_SAVE;
        }
        record += 16;
    }
    core->seed = seed;
    core->state.tick = tick;
    core->party = party;
    return CRYSTAL_OK;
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
    if (size != CRYSTAL_CANONICAL_STATE_SIZE && size != CRYSTAL_PARTY_STATE_SIZE) {
        return CRYSTAL_INVALID_SAVE;
    }
    const uint32_t schema = size == CRYSTAL_CANONICAL_STATE_SIZE ?
                            CRYSTAL_CANONICAL_STATE_V1 : CRYSTAL_CANONICAL_STATE_V2;
    if (read_le32(data) != schema) {
        return CRYSTAL_INCOMPATIBLE_SCHEMA;
    }
    const uint32_t fixture = schema == CRYSTAL_CANONICAL_STATE_V1 ?
                             CRYSTAL_CORRIDOR_V1 : CRYSTAL_LANTERN_FORD_V1;
    if (read_le32(data + 4) != fixture || fixture != core->fixture) {
        return CRYSTAL_INCOMPATIBLE_CONTENT;
    }
    if (read_le32(data + 8) != core->profile) {
        return CRYSTAL_INCOMPATIBLE_PROFILE;
    }
    if (fixture == CRYSTAL_LANTERN_FORD_V1) {
        return restore_party_state(core, data);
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
