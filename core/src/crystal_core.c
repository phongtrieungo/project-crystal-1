#include "crystal_core.h"

#include <stdlib.h>
#include <string.h>

struct CrystalCore {
    CrystalSnapshot state;
    uint32_t fixture;
    uint32_t profile;
    uint32_t seed;
    uint32_t pending;
    CrystalSemanticEvent events[CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK];
    uint32_t event_count;
    CrystalPartySnapshot party;
    CrystalPartyMember pending_party[CRYSTAL_PARTY_CAPACITY];
    CrystalTownSnapshot town;
    CrystalSemanticEvent pending_town;
    CrystalBattleCommand pending_battle;
    uint32_t battle_target;
    uint32_t battle_target_count;
    CrystalBattleTarget battle_targets[CRYSTAL_MAX_BATTLE_TARGETS];
    uint32_t battle_slot;
    uint32_t retreat_place;
    uint32_t encounters;
    uint32_t quest_stage;
    uint32_t crossed;
    CrystalWindwardSnapshot windward;
    CrystalRegionSnapshot region;
    uint32_t pending_exit;
};

enum {
    CREATE_PARTY = 3, TOWN_ACTION = 4, BATTLE_ACTION = 5,
    STARTING_COINS = 10, STARTING_TONICS = 1, REED_BLADE_PRICE = 6, IRON_LANTERN_PRICE = 12,
    MOTE_CLEARED = 1, WISP_CLEARED = 2, MOTE_REWARDED = 4,
    MOTE_COINS = 3, SPELL_DAMAGE = 3, TONIC_HEALING = 3, QUEST_COINS = 9
};

enum { IRA_SLOT = 0, NERI_SLOT = 1, SPIRE_COINS = 5 };

enum { QUEST_LOCKED, QUEST_GUARDIAN_DEFEATED, QUEST_CROSSING_OPEN };

static void start_windward(CrystalCore *core);
static void start_region(CrystalCore *core, uint32_t place, uint32_t flags);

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
    if ((config->fixture != CRYSTAL_CORRIDOR_V1 && config->fixture != CRYSTAL_LANTERN_FORD_V1 &&
         config->fixture != CRYSTAL_WINDWARD_V1 && config->fixture != CRYSTAL_TIDEWAY_V1) ||
        (config->profile != CRYSTAL_CLASSIC_V1 &&
         (config->fixture == CRYSTAL_CORRIDOR_V1 || config->profile != CRYSTAL_ENHANCED_V1))) {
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
        core->party.profile = core->profile;
        if (core->fixture == CRYSTAL_WINDWARD_V1) {
            start_windward(core);
        } else if (core->fixture == CRYSTAL_TIDEWAY_V1) {
            start_region(core, 1, 0);
        } else {
            core->party.place = CRYSTAL_LANTERN_TOWN_V1;
            core->town.size = CRYSTAL_TOWN_SNAPSHOT_SIZE;
        }
    }
    *out = core;
    return CRYSTAL_OK;
}

void crystal_destroy(CrystalCore *core)
{
    free(core);
}

typedef struct { uint32_t place, flag, event; } RegionAction;
static const RegionAction region_actions[] = {
    [CRYSTAL_TAKE_PASS] = {1, CRYSTAL_PASS, CRYSTAL_PASS_RECEIVED},
    [CRYSTAL_FOCUS] = {3, CRYSTAL_LENS, CRYSTAL_LENS_FOUND},
    [CRYSTAL_STOKE] = {8, CRYSTAL_EMBER, CRYSTAL_EMBER_LIT},
    [CRYSTAL_THAW] = {11, CRYSTAL_PEARL, CRYSTAL_PEARL_FOUND},
    [CRYSTAL_PRAY] = {13, CRYSTAL_BLESSING, CRYSTAL_BLESSED},
    [CRYSTAL_LIGHT] = {15, 0, CRYSTAL_ENDING}
};

CrystalResult crystal_dispatch(CrystalCore *core, const CrystalCommand *command)
{
    if (core == NULL || command == NULL || command->size != CRYSTAL_COMMAND_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending != 0 || core->event_count != 0) {
        return CRYSTAL_BUSY;
    }
    const int regional = core->fixture == CRYSTAL_TIDEWAY_V1;
    if (regional || core->fixture == CRYSTAL_WINDWARD_V1) {
        const uint32_t spire = regional ? 14 : CRYSTAL_SPIRE_V1;
        if (core->state.mode == CRYSTAL_BATTLE) return CRYSTAL_INVALID_COMMAND;
        if (core->windward.ended) return CRYSTAL_FINISHED;
        const CrystalPartyMember *neri = &core->party.members[NERI_SLOT];
        switch (command->kind) {
        case CRYSTAL_PROMOTE_NERI:
            if (core->party.place != spire) return CRYSTAL_UNREACHABLE;
            if (neri->choice.class_id != CRYSTAL_SPARK_V1) return CRYSTAL_CLASS_REQUIRED;
            break;
        case CRYSTAL_EQUIP_ROD:
            if (core->party.place != spire) return CRYSTAL_UNREACHABLE;
            if (neri->choice.class_id != CRYSTAL_CONDUCTOR_V1) return CRYSTAL_CLASS_REQUIRED;
            if (!core->windward.rods_in_bag) return CRYSTAL_ITEM_UNAVAILABLE;
            break;
        case CRYSTAL_CHALLENGE:
            if (core->windward.seal) return CRYSTAL_CLEARED;
            if (core->party.place != spire) return CRYSTAL_UNREACHABLE;
            break;
        case CRYSTAL_CLAIM_SKIFF:
            if (regional && core->party.place != 4) return CRYSTAL_UNREACHABLE;
            if (core->windward.skiff) return CRYSTAL_ALREADY_OWNED;
            if (!regional && core->party.place != CRYSTAL_QUAY_V1) return CRYSTAL_UNREACHABLE;
            break;
        case CRYSTAL_SAIL:
            if (regional) return CRYSTAL_INVALID_COMMAND;
            if (core->party.place != CRYSTAL_QUAY_V1) return CRYSTAL_UNREACHABLE;
            if (!core->windward.skiff) return CRYSTAL_SKIFF_REQUIRED;
            break;
        case CRYSTAL_OPEN_GATE:
            if (regional) return CRYSTAL_INVALID_COMMAND;
            if (core->party.place != spire) return CRYSTAL_UNREACHABLE;
            if (!core->windward.seal) return CRYSTAL_SEAL_REQUIRED;
            break;
        default: {
            if (!regional || command->kind < CRYSTAL_TAKE_PASS || command->kind > CRYSTAL_LIGHT)
                return CRYSTAL_INVALID_COMMAND;
            const RegionAction *action = &region_actions[command->kind];
            if (core->party.place != action->place) return CRYSTAL_UNREACHABLE;
            if (core->region.flags & action->flag) return CRYSTAL_CLEARED;
            if (command->kind == CRYSTAL_LIGHT && !core->windward.seal) return CRYSTAL_SEAL_REQUIRED;
            break;
        }
        }
        if (core->state.tick == UINT32_MAX) return CRYSTAL_COUNTER_LIMIT;
        core->pending = command->kind;
        return CRYSTAL_OK;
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

static const uint32_t class_stats[][3] = {
    [CRYSTAL_WARDEN_V1] = {12, 4, 0},
    [CRYSTAL_SPARK_V1] = {8, 2, 1},
    [CRYSTAL_RANGER_V1] = {10, 3, 0},
    [CRYSTAL_MEDIC_V1] = {9, 2, 0},
    [CRYSTAL_SKIFFHAND_V1] = {11, 3, 0},
    [CRYSTAL_LANTERNIST_V1] = {7, 2, 2}
};

static int starting_member(const CrystalPartyChoice *choice, CrystalPartyMember *member)
{
    const char *end = memchr(choice->name, '\0', sizeof(choice->name));
    if (end == NULL || !valid_name(choice->name, (size_t)(end - choice->name)) ||
        choice->class_id == 0 || choice->class_id >= sizeof(class_stats) / sizeof(class_stats[0])) {
        return 0;
    }
    *member = (CrystalPartyMember){0};
    member->choice.class_id = choice->class_id;
    memcpy(member->choice.name, choice->name, (size_t)(end - choice->name));
    member->hp = class_stats[choice->class_id][0];
    member->power = class_stats[choice->class_id][1];
    member->charges = class_stats[choice->class_id][2];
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

CrystalResult crystal_dispatch_town(CrystalCore *core, const CrystalTownCommand *command)
{
    static const uint32_t destinations[CRYSTAL_LANTERN_FAR_BANK_V1 + 1][5] = {
        [CRYSTAL_LANTERN_TOWN_V1] = {
            [CRYSTAL_TOWN_EAST] = CRYSTAL_LANTERN_TOWN_KEEPER_V1
        },
        [CRYSTAL_LANTERN_TOWN_KEEPER_V1] = {
            [CRYSTAL_TOWN_EAST] = CRYSTAL_LANTERN_SHOP_V1,
            [CRYSTAL_TOWN_SOUTH] = CRYSTAL_LANTERN_TRAIL_ENTRY_V1
        },
        [CRYSTAL_LANTERN_SHOP_V1] = {
            [CRYSTAL_TOWN_WEST] = CRYSTAL_LANTERN_TOWN_KEEPER_V1
        },
        [CRYSTAL_LANTERN_TRAIL_ENTRY_V1] = {
            [CRYSTAL_TOWN_NORTH] = CRYSTAL_LANTERN_TOWN_KEEPER_V1,
            [CRYSTAL_TOWN_EAST] = CRYSTAL_LANTERN_TRAIL_MOTE_V1
        },
        [CRYSTAL_LANTERN_TRAIL_MOTE_V1] = {
            [CRYSTAL_TOWN_WEST] = CRYSTAL_LANTERN_TRAIL_ENTRY_V1,
            [CRYSTAL_TOWN_EAST] = CRYSTAL_LANTERN_TRAIL_WISP_V1,
            [CRYSTAL_TOWN_NORTH] = CRYSTAL_LANTERN_LOOKOUT_V1
        },
        [CRYSTAL_LANTERN_TRAIL_WISP_V1] = {
            [CRYSTAL_TOWN_WEST] = CRYSTAL_LANTERN_TRAIL_MOTE_V1,
            [CRYSTAL_TOWN_EAST] = CRYSTAL_LANTERN_TRAIL_END_V1
        },
        [CRYSTAL_LANTERN_TRAIL_END_V1] = {
            [CRYSTAL_TOWN_WEST] = CRYSTAL_LANTERN_TRAIL_WISP_V1,
            [CRYSTAL_TOWN_SOUTH] = CRYSTAL_LANTERN_FAR_BANK_V1
        },
        [CRYSTAL_LANTERN_LOOKOUT_V1] = {
            [CRYSTAL_TOWN_SOUTH] = CRYSTAL_LANTERN_TRAIL_MOTE_V1
        }
    };
    if (core == NULL || command == NULL || command->size != CRYSTAL_TOWN_COMMAND_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending != 0 || core->event_count != 0) {
        return CRYSTAL_BUSY;
    }
    if (core->fixture != CRYSTAL_LANTERN_FORD_V1 || core->party.count == 0 ||
        core->state.mode != CRYSTAL_WORLD ||
        (command->kind != CRYSTAL_TOWN_EQUIP && command->value != 0)) {
        return CRYSTAL_INVALID_COMMAND;
    }

    const uint32_t subject = command->subject;
    const uint32_t place = core->party.place;
    CrystalSemanticEvent event = {0};
    switch (command->kind) {
    case CRYSTAL_TOWN_MOVE:
        if (subject < CRYSTAL_TOWN_NORTH || subject > CRYSTAL_TOWN_WEST) {
            return CRYSTAL_INVALID_COMMAND;
        }
        if (place == CRYSTAL_LANTERN_TRAIL_END_V1 && subject == CRYSTAL_TOWN_SOUTH &&
            core->quest_stage != QUEST_CROSSING_OPEN) {
            return CRYSTAL_CROSSING_LOCKED;
        }
        event.subject = destinations[place][subject];
        if (event.subject == 0) {
            return CRYSTAL_BLOCKED;
        }
        event.event.kind = CRYSTAL_MOVED;
        break;
    case CRYSTAL_TOWN_INTERACT:
        if (subject == CRYSTAL_KEEPER_V1 && place == CRYSTAL_LANTERN_TOWN_KEEPER_V1) {
            event.event.kind = CRYSTAL_DIALOGUE;
            event.subject = core->quest_stage == QUEST_LOCKED ? CRYSTAL_TIDE_NOTICE_V1 : CRYSTAL_TIDE_RELEASED_V1;
        } else if (subject == CRYSTAL_VENDOR_V1 && place == CRYSTAL_LANTERN_SHOP_V1) {
            event.event.kind = CRYSTAL_SHOP_OPENED;
            event.subject = CRYSTAL_VENDOR_V1;
        } else {
            return CRYSTAL_UNREACHABLE;
        }
        break;
    case CRYSTAL_TOWN_BUY:
        if (!core->town.shop_open) {
            return CRYSTAL_UNREACHABLE;
        }
        if (subject == CRYSTAL_REED_BLADE_V1) {
            event.value = REED_BLADE_PRICE;
        } else if (subject == CRYSTAL_IRON_LANTERN_V1) {
            event.value = IRON_LANTERN_PRICE;
        } else {
            return CRYSTAL_ITEM_UNAVAILABLE;
        }
        if (core->party.coins < event.value) {
            return CRYSTAL_INSUFFICIENT_FUNDS;
        }
        event.event.kind = CRYSTAL_PURCHASED;
        event.subject = subject;
        break;
    case CRYSTAL_TOWN_EQUIP:
        if (subject >= core->party.count) {
            return CRYSTAL_INVALID_PARTY_MEMBER;
        }
        if (command->value != CRYSTAL_REED_BLADE_V1 || core->town.reed_blades == 0 ||
            core->town.equipment[subject] != 0) {
            return CRYSTAL_ITEM_UNAVAILABLE;
        }
        event.event.kind = CRYSTAL_EQUIPPED;
        event.subject = subject;
        event.value = command->value;
        break;
    default:
        return CRYSTAL_INVALID_COMMAND;
    }
    if (core->state.tick == UINT32_MAX) {
        return CRYSTAL_COUNTER_LIMIT;
    }
    core->pending_town = event;
    core->pending = TOWN_ACTION;
    return CRYSTAL_OK;
}

static int find_battle_target(const CrystalCore *core, uint32_t target_id)
{
    if (target_id == 0) {
        return -1;
    }
    for (uint32_t i = 0; i < core->battle_target_count; ++i) {
        if (core->battle_targets[i].id == target_id) {
            return (int)i;
        }
    }
    return -1;
}

/* Resolve a validated physical selection once, in fixture order. Spells
   keep their own validation and never auto-retarget. */
static int physical_target(const CrystalCore *core, uint32_t selected)
{
    if (core->battle_targets[selected].hp) return (int)selected;
    if (core->profile == CRYSTAL_ENHANCED_V1) {
        for (uint32_t i = 0; i < core->battle_target_count; ++i) {
            if (core->battle_targets[i].hp) return (int)i;
        }
    }
    return -1;
}

static void init_standard_party(CrystalCore *core)
{
    static const CrystalPartyChoice standard_party[CRYSTAL_PARTY_CAPACITY] = {
        {CRYSTAL_WARDEN_V1, "Ira"},
        {CRYSTAL_SPARK_V1, "Neri"},
        {CRYSTAL_RANGER_V1, "Toma"},
        {CRYSTAL_MEDIC_V1, "Vale"}
    };
    for (size_t slot = 0; slot < CRYSTAL_PARTY_CAPACITY; ++slot) {
        starting_member(&standard_party[slot], &core->party.members[slot]);
    }
    core->party.count = CRYSTAL_PARTY_CAPACITY;
}

CrystalResult crystal_enter_fixture_entry(CrystalCore *core, uint32_t entry)
{
    if (core == NULL) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending != 0 || core->event_count != 0) {
        return CRYSTAL_BUSY;
    }
    if (core->fixture != CRYSTAL_LANTERN_FORD_V1 || core->party.count != 0 || core->state.tick != 0) {
        return CRYSTAL_INVALID_COMMAND;
    }
    if (entry == CRYSTAL_ENTRY_DEFAULT) {
        return CRYSTAL_OK;
    }
    if (entry != CRYSTAL_ENTRY_FALLEN_TARGET_V1) {
        return CRYSTAL_UNSUPPORTED_FIXTURE;
    }

    init_standard_party(core);
    core->party.coins = STARTING_COINS;
    core->party.tonics = STARTING_TONICS;
    core->party.place = CRYSTAL_LANTERN_TOWN_V1;
    core->party.rng_draws = 0;
    core->state.tick = 1;
    core->state.mode = CRYSTAL_BATTLE;
    core->battle_target_count = 2;
    core->battle_targets[0] = (CrystalBattleTarget){CRYSTAL_REED_MOTH_V1, 0};
    core->battle_targets[1] = (CrystalBattleTarget){CRYSTAL_SILT_MOTH_V1, 7};
    core->battle_target = core->battle_targets[0].id;
    core->state.target_hp = core->battle_targets[0].hp;
    core->battle_slot = 0;
    core->retreat_place = 0;
    return CRYSTAL_OK;
}

CrystalResult crystal_dispatch_battle(CrystalCore *core, const CrystalBattleCommand *command)
{
    if (core == NULL || command == NULL || command->size != CRYSTAL_BATTLE_COMMAND_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending != 0 || core->event_count != 0) {
        return CRYSTAL_BUSY;
    }
    if (core->fixture == CRYSTAL_CORRIDOR_V1 || core->state.mode != CRYSTAL_BATTLE) {
        return CRYSTAL_INVALID_COMMAND;
    }
    if (command->actor >= core->party.count) {
        return CRYSTAL_INVALID_PARTY_MEMBER;
    }
    if (command->actor != core->battle_slot) {
        return CRYSTAL_OUT_OF_TURN;
    }

    if (core->fixture == CRYSTAL_WINDWARD_V1 || core->fixture == CRYSTAL_TIDEWAY_V1) {
        if (command->kind == CRYSTAL_BATTLE_CAST) {
            if (command->actor != NERI_SLOT) return CRYSTAL_INVALID_COMMAND;
            if (!core->party.members[NERI_SLOT].charges) return CRYSTAL_NO_CHARGES;
            if (command->target >= core->battle_target_count ||
                !core->battle_targets[command->target].hp) return CRYSTAL_INVALID_TARGET;
            if (core->party.rng_draws == UINT32_MAX) return CRYSTAL_COUNTER_LIMIT;
        } else if (command->kind == CRYSTAL_BATTLE_ATTACK) {
            if (command->target >= core->battle_target_count) return CRYSTAL_INVALID_TARGET;
            if (core->party.rng_draws == UINT32_MAX && physical_target(core, command->target) >= 0)
                return CRYSTAL_COUNTER_LIMIT;
        } else if (command->kind == CRYSTAL_BATTLE_WAIT) {
            if (command->target != 0) return CRYSTAL_INVALID_TARGET;
        } else {
            return CRYSTAL_INVALID_COMMAND;
        }
        if (core->state.tick == UINT32_MAX) return CRYSTAL_COUNTER_LIMIT;
        core->pending_battle = *command;
        core->pending = BATTLE_ACTION;
        return CRYSTAL_OK;
    }

    switch (command->kind) {
    case CRYSTAL_BATTLE_ATTACK:
    case CRYSTAL_BATTLE_CAST:
        if (find_battle_target(core, command->target) < 0) {
            return CRYSTAL_INVALID_TARGET;
        }
        if (command->kind == CRYSTAL_BATTLE_CAST && core->party.members[command->actor].charges == 0) {
            return CRYSTAL_NO_CHARGES;
        }
        break;
    case CRYSTAL_BATTLE_TONIC:
        if (command->target >= core->party.count) {
            return CRYSTAL_INVALID_TARGET;
        }
        if (core->party.tonics == 0) {
            return CRYSTAL_ITEM_UNAVAILABLE;
        }
        break;
    case CRYSTAL_BATTLE_FLEE:
        if (command->target != 0) {
            return CRYSTAL_INVALID_TARGET;
        }
        break;
    default:
        return CRYSTAL_INVALID_COMMAND;
    }
    if (core->state.tick == UINT32_MAX ||
        (command->kind != CRYSTAL_BATTLE_TONIC && core->party.rng_draws == UINT32_MAX)) {
        return CRYSTAL_COUNTER_LIMIT;
    }
    core->pending_battle = *command;
    core->pending = BATTLE_ACTION;
    return CRYSTAL_OK;
}

static void emit_data(CrystalCore *core, uint32_t kind, uint32_t subject, uint32_t value)
{
    core->events[core->event_count++] = (CrystalSemanticEvent){{kind, core->state.tick}, subject, value};
}

static void emit(CrystalCore *core, uint32_t kind)
{
    emit_data(core, kind, 0, 0);
}

static void start_windward(CrystalCore *core)
{
    init_standard_party(core);
    core->party.place = CRYSTAL_QUAY_V1;
    core->windward.size = CRYSTAL_WINDWARD_SNAPSHOT_SIZE;
    core->windward.rods_in_bag = 1;
    emit_data(core, CRYSTAL_ARRIVED, core->party.place, 0);
}

/* Index zero is unused. The map is independent of the oracle and renderer. */
static const uint8_t tiles[][2] = {
    {0,0}, {2,1}, {1,3}, {4,2}, {3,5}, {6,6}, {2,4}, {3,1},
    {2,2}, {5,3}, {1,2}, {3,3}, {4,4}, {1,1}, {2,5}, {5,1}
};

typedef struct { uint32_t from, to, gate; } Passage;
static const Passage passages[] = {
    {0,0,0}, {1,2,CRYSTAL_PASS}, {2,1,0}, {2,3,0}, {3,2,0}, {2,4,0}, {4,2,0},
    {4,5,0}, {5,4,0}, {5,6,0}, {6,5,0}, {6,7,0}, {7,6,0},
    {7,8,CRYSTAL_LENS}, {8,7,0}, {5,9,0}, {9,5,0}, {9,10,0}, {10,9,0},
    {10,11,CRYSTAL_EMBER}, {11,10,0}, {5,12,0}, {12,5,0}, {12,13,0}, {13,12,0},
    {5,14,CRYSTAL_PEARL}, {14,5,0}, {14,15,CRYSTAL_SEAL}
};

static int valid_region(uint32_t place, uint32_t flags)
{
    if (!place || place >= sizeof(tiles)/sizeof(tiles[0]) || flags > 127) return 0;
    if (!(flags & CRYSTAL_PASS)) return place == 1 && !flags;
    if (!(flags & CRYSTAL_SKIFF) && (place >= 5 || (flags & (CRYSTAL_EMBER | CRYSTAL_BLESSING))))
        return 0;
    if (!(flags & CRYSTAL_LENS) && (place == 8 || (flags & CRYSTAL_EMBER))) return 0;
    if (!(flags & CRYSTAL_EMBER) && (place == 11 || (flags & CRYSTAL_PEARL))) return 0;
    if (!(flags & CRYSTAL_PEARL) && (place >= 14 || (flags & CRYSTAL_SEAL))) return 0;
    return place != 15 || (flags & CRYSTAL_SEAL);
}

static void set_region(CrystalCore *core, uint32_t place)
{
    core->party.place = place;
    core->region.x = tiles[place][0];
    core->region.y = tiles[place][1];
    emit_data(core, CRYSTAL_ARRIVED, place, 0);
}

static void start_region(CrystalCore *core, uint32_t place, uint32_t flags)
{
    init_standard_party(core);
    core->region.size = CRYSTAL_REGION_SNAPSHOT_SIZE;
    core->region.flags = flags;
    core->windward.size = CRYSTAL_WINDWARD_SNAPSHOT_SIZE;
    core->windward.skiff = !!(flags & CRYSTAL_SKIFF);
    core->windward.seal = !!(flags & CRYSTAL_SEAL);
    core->windward.rods_in_bag = !core->windward.seal;
    if (core->windward.seal) {
        CrystalPartyMember *neri = &core->party.members[NERI_SLOT];
        neri->choice.class_id = CRYSTAL_CONDUCTOR_V1;
        neri->power = 4;
        neri->charges = 0;
        core->party.rng_draws = 2;
        core->party.coins = SPIRE_COINS;
    }
    if (flags & CRYSTAL_BLESSING) core->party.coins += 2;
    set_region(core, place);
}

CrystalResult crystal_create_region_entry(const CrystalConfig *config, uint32_t place,
                                          uint32_t flags, CrystalCore **out)
{
    if (!out) return CRYSTAL_INVALID_ARGUMENT;
    *out = NULL;
    if (!config || config->size != CRYSTAL_CONFIG_SIZE || !valid_region(place, flags))
        return CRYSTAL_INVALID_ARGUMENT;
    if (config->fixture != CRYSTAL_TIDEWAY_V1) return CRYSTAL_UNSUPPORTED_FIXTURE;
    CrystalResult result = crystal_create(config, out);
    if (result == CRYSTAL_OK) {
        (*out)->event_count = 0;
        start_region(*out, place, flags);
    }
    return result;
}

CrystalResult crystal_get_region(const CrystalCore *core, CrystalRegionSnapshot *out,
                                 uint32_t size)
{
    if (!core || !out || size != CRYSTAL_REGION_SNAPSHOT_SIZE) return CRYSTAL_INVALID_ARGUMENT;
    if (core->fixture != CRYSTAL_TIDEWAY_V1) return CRYSTAL_UNSUPPORTED_FIXTURE;
    *out = core->region;
    return CRYSTAL_OK;
}

CrystalResult crystal_dispatch_travel(CrystalCore *core, uint32_t kind, uint32_t id)
{
    if (!core) return CRYSTAL_INVALID_ARGUMENT;
    if (core->fixture != CRYSTAL_TIDEWAY_V1) return CRYSTAL_UNSUPPORTED_FIXTURE;
    if (core->pending || core->event_count) return CRYSTAL_BUSY;
    if (core->state.mode == CRYSTAL_BATTLE) return CRYSTAL_INVALID_COMMAND;
    if (core->windward.ended) return CRYSTAL_FINISHED;
    if (!id || id >= sizeof(passages)/sizeof(passages[0])) return CRYSTAL_INVALID_COMMAND;
    const Passage *edge = &passages[id];
    if (edge->from != core->party.place) return CRYSTAL_UNREACHABLE;
    const int sea = edge->from == 5 || edge->to == 5;
    if (kind != (sea ? CRYSTAL_SAIL : CRYSTAL_WALK)) return CRYSTAL_INVALID_COMMAND;
    if (sea && !core->windward.skiff) return CRYSTAL_SKIFF_REQUIRED;
    if (edge->gate && !(core->region.flags & edge->gate)) {
        switch (edge->gate) {
        case CRYSTAL_PASS: return CRYSTAL_PASS_REQUIRED;
        case CRYSTAL_LENS: return CRYSTAL_LENS_REQUIRED;
        case CRYSTAL_EMBER: return CRYSTAL_EMBER_REQUIRED;
        case CRYSTAL_PEARL: return CRYSTAL_PEARL_REQUIRED;
        case CRYSTAL_SEAL: return CRYSTAL_SEAL_REQUIRED;
        default: return CRYSTAL_BLOCKED;
        }
    }
    if (core->state.tick == UINT32_MAX) return CRYSTAL_COUNTER_LIMIT;
    core->pending_exit = id;
    core->pending = kind;
    return CRYSTAL_OK;
}

static void step_campaign(CrystalCore *core);

static void step_region(CrystalCore *core)
{
    if (core->pending >= CRYSTAL_TAKE_PASS && core->pending <= CRYSTAL_LIGHT) {
        const RegionAction *action = &region_actions[core->pending];
        core->region.flags |= action->flag;
        emit(core, action->event);
        if (core->pending == CRYSTAL_LIGHT) core->windward.ended = 1;
        if (core->pending == CRYSTAL_PRAY) {
            core->party.coins += 2;
            emit_data(core, CRYSTAL_COINS_AWARDED, 0, 2);
        }
        return;
    }
    if (core->pending == CRYSTAL_CLAIM_SKIFF) {
        core->region.flags |= CRYSTAL_SKIFF;
        core->windward.skiff = 1;
        emit(core, CRYSTAL_SKIFF_ACQUIRED);
        return;
    }
    if (!core->pending_exit) {
        step_campaign(core);
        return;
    }
    uint32_t destination = passages[core->pending_exit].to;
    emit_data(core, core->pending == CRYSTAL_SAIL ? CRYSTAL_SAILED : CRYSTAL_WALKED,
              core->pending_exit, destination);
    core->pending_exit = 0;
    set_region(core, destination);
}

static uint32_t encounter_at(uint32_t place)
{
    switch (place) {
    case CRYSTAL_LANTERN_TRAIL_MOTE_V1: return CRYSTAL_MOTE_V1;
    case CRYSTAL_LANTERN_TRAIL_WISP_V1: return CRYSTAL_WISP_V1;
    case CRYSTAL_LANTERN_LOOKOUT_V1: return CRYSTAL_GUARDIAN_V1;
    default: return 0;
    }
}

static uint32_t encounter_flag(uint32_t target)
{
    switch (target) {
    case CRYSTAL_MOTE_V1: return MOTE_CLEARED;
    case CRYSTAL_WISP_V1: return WISP_CLEARED;
    default: return 0;
    }
}

static int encounter_cleared(uint32_t target, uint32_t encounters, uint32_t quest_stage)
{
    return target == CRYSTAL_GUARDIAN_V1 ? quest_stage >= QUEST_GUARDIAN_DEFEATED :
                                         (encounters & encounter_flag(target)) != 0;
}

static uint32_t encounter_hp(uint32_t target)
{
    switch (target) {
    case CRYSTAL_MOTE_V1: return 10;
    case CRYSTAL_WISP_V1: return 7;
    case CRYSTAL_GUARDIAN_V1: return 5;
    default: return 0;
    }
}

static void start_encounter(CrystalCore *core, uint32_t from)
{
    const uint32_t target = encounter_at(core->party.place);
    if (target == 0 || encounter_cleared(target, core->encounters, core->quest_stage)) {
        return;
    }
    core->battle_target = target;
    core->battle_target_count = 1;
    core->battle_targets[0] = (CrystalBattleTarget){target, encounter_hp(target)};
    core->battle_targets[1] = (CrystalBattleTarget){0, 0};
    core->retreat_place = from;
    core->state.mode = CRYSTAL_BATTLE;
    core->state.target_hp = core->battle_targets[0].hp;
    emit_data(core, CRYSTAL_BATTLE_STARTED, target, 0);
}

static void end_encounter(CrystalCore *core)
{
    core->encounters |= encounter_flag(core->battle_target);
    core->battle_target = 0;
    core->battle_target_count = 0;
    core->battle_targets[0] = (CrystalBattleTarget){0, 0};
    core->battle_targets[1] = (CrystalBattleTarget){0, 0};
    core->battle_slot = 0;
    core->retreat_place = 0;
    core->state.mode = CRYSTAL_WORLD;
    core->state.target_hp = 0;
}

static void step_town(CrystalCore *core)
{
    CrystalTownSnapshot *town = &core->town;
    CrystalSemanticEvent event = core->pending_town;
    const uint32_t from = core->party.place;
    switch (event.event.kind) {
    case CRYSTAL_MOVED:
        core->party.place = event.subject;
        town->shop_open = 0;
        break;
    case CRYSTAL_SHOP_OPENED:
        town->shop_open = 1;
        break;
    case CRYSTAL_PURCHASED:
        core->party.coins -= event.value;
        if (event.subject == CRYSTAL_REED_BLADE_V1) {
            ++town->reed_blades;
        } else {
            ++town->iron_lanterns;
        }
        break;
    case CRYSTAL_EQUIPPED:
        --town->reed_blades;
        town->equipment[event.subject] = event.value;
        break;
    default:
        break; /* Dialogue publishes an event without changing world state. */
    }
    emit_data(core, event.event.kind, event.subject, event.value);
    if (event.event.kind == CRYSTAL_MOVED) {
        if (event.subject == CRYSTAL_LANTERN_FAR_BANK_V1) {
            core->crossed = 1;
            emit_data(core, CRYSTAL_CROSSED, 0, 1);
        } else {
            start_encounter(core, from);
        }
    } else if (event.event.kind == CRYSTAL_DIALOGUE && core->quest_stage == QUEST_GUARDIAN_DEFEATED) {
        core->quest_stage = QUEST_CROSSING_OPEN;
        core->party.coins += QUEST_COINS;
        emit_data(core, CRYSTAL_CROSSING_OPENED, 0, 1);
        emit_data(core, CRYSTAL_COINS_AWARDED, 0, QUEST_COINS);
    }
}

static void step_battle(CrystalCore *core)
{
    const CrystalBattleCommand *command = &core->pending_battle;
    CrystalPartyMember *actor = &core->party.members[command->actor];
    if (command->kind == CRYSTAL_BATTLE_FLEE) {
        const uint32_t draw = (core->seed + core->party.rng_draws) % 2;
        ++core->party.rng_draws;
        emit_data(core, CRYSTAL_FLED, 0, draw == 0);
        if (draw == 0) {
            core->party.place = core->retreat_place;
            end_encounter(core);
            return;
        }
    } else if (command->kind == CRYSTAL_BATTLE_TONIC) {
        CrystalPartyMember *recipient = &core->party.members[command->target];
        const uint32_t max_hp = class_stats[recipient->choice.class_id][0];
        const uint32_t healed = recipient->hp + TONIC_HEALING;
        recipient->hp = healed < max_hp ? healed : max_hp;
        --core->party.tonics;
        emit_data(core, CRYSTAL_ITEM_USED, CRYSTAL_TONIC_V1, command->target);
    } else {
        int idx = find_battle_target(core, command->target);
        const int spell = command->kind == CRYSTAL_BATTLE_CAST;
        if (!spell && core->battle_targets[idx].hp == 0) {
            const int living = physical_target(core, (uint32_t)idx);
            if (living < 0) {
                emit_data(core, CRYSTAL_MISS, command->target, CRYSTAL_MISS_FALLEN_V1);
                core->battle_slot = (core->battle_slot + 1) % core->party.count;
                return;
            }
            emit_data(core, CRYSTAL_RETARGETED, command->target, core->battle_targets[living].id);
            idx = living;
        }
        ++core->party.rng_draws;
        const uint32_t damage = spell ? SPELL_DAMAGE :
            actor->power + (core->town.equipment[command->actor] == CRYSTAL_REED_BLADE_V1);
        if (spell) {
            --actor->charges;
        }
        CrystalBattleTarget *resolved = &core->battle_targets[idx];
        resolved->hp = damage < resolved->hp ? resolved->hp - damage : 0;
        core->state.target_hp = core->battle_targets[0].hp;
        emit_data(core, spell ? CRYSTAL_SPELL_HIT : CRYSTAL_HIT, resolved->id, damage);
        int any_living = 0;
        for (uint32_t i = 0; i < core->battle_target_count; ++i) {
            if (core->battle_targets[i].hp > 0) {
                any_living = 1;
                break;
            }
        }
        if (!any_living) {
            const uint32_t target = resolved->id;
            emit_data(core, CRYSTAL_BATTLE_WON, target, 0);
            if (target == CRYSTAL_GUARDIAN_V1) {
                core->quest_stage = QUEST_GUARDIAN_DEFEATED;
                emit_data(core, CRYSTAL_GUARDIAN_DEFEATED, 0, 1);
            } else if (target == CRYSTAL_MOTE_V1) {
                core->party.coins += MOTE_COINS;
                core->encounters |= MOTE_REWARDED;
                emit_data(core, CRYSTAL_COINS_AWARDED, 0, MOTE_COINS);
            }
            end_encounter(core);
            return;
        }
    }
    core->battle_slot = (core->battle_slot + 1) % core->party.count;
}

static void step_spire_battle(CrystalCore *core)
{
    const CrystalBattleCommand *command = &core->pending_battle;
    const int resolved = command->kind == CRYSTAL_BATTLE_ATTACK
        ? physical_target(core, command->target) : (int)command->target;
    if (command->kind == CRYSTAL_BATTLE_WAIT) {
        emit_data(core, CRYSTAL_WAITED, core->battle_slot, 0);
    } else if (resolved < 0) {
        emit_data(core, CRYSTAL_MISS, command->target, CRYSTAL_MISS_FALLEN_V1);
    } else {
        const uint32_t index = (uint32_t)resolved;
        if (index != command->target)
            emit_data(core, CRYSTAL_RETARGETED, command->target, index);
        CrystalBattleTarget *target = &core->battle_targets[index];
        uint32_t damage = core->party.members[core->battle_slot].power;
        if (command->kind == CRYSTAL_BATTLE_CAST) {
            CrystalPartyMember *neri = &core->party.members[NERI_SLOT];
            damage = SPELL_DAMAGE + (core->windward.rods_in_bag == 0);
            --neri->charges;
            emit_data(core, CRYSTAL_CHARGE_SPENT, NERI_SLOT, neri->charges);
        }
        ++core->party.rng_draws;
        target->hp = damage < target->hp ? target->hp - damage : 0;
        emit_data(core, CRYSTAL_HIT, index, damage);
        if (!core->battle_targets[0].hp && !core->battle_targets[1].hp) {
            core->state.mode = CRYSTAL_WORLD;
            core->battle_slot = 0;
            core->battle_target_count = 0;
            memset(core->battle_targets, 0, sizeof(core->battle_targets));
            core->windward.seal = 1;
            if (core->fixture == CRYSTAL_TIDEWAY_V1) core->region.flags |= CRYSTAL_SEAL;
            core->party.coins += SPIRE_COINS;
            emit_data(core, CRYSTAL_BATTLE_WON, index, 0);
            emit_data(core, CRYSTAL_SEAL_AWARDED, 0, 1);
            emit_data(core, CRYSTAL_COINS_AWARDED, 0, SPIRE_COINS);
            return;
        }
    }
    core->battle_slot = core->battle_slot == NERI_SLOT ? IRA_SLOT : NERI_SLOT;
}

static void step_campaign(CrystalCore *core)
{
    CrystalPartyMember *neri = &core->party.members[NERI_SLOT];
    switch (core->pending) {
    case CRYSTAL_CLAIM_SKIFF:
        core->windward.skiff = 1;
        emit(core, CRYSTAL_SKIFF_ACQUIRED);
        break;
    case CRYSTAL_SAIL:
        core->party.place = CRYSTAL_SPIRE_V1;
        emit_data(core, CRYSTAL_SAILED, core->party.place, 0);
        emit_data(core, CRYSTAL_ARRIVED, core->party.place, 0);
        break;
    case CRYSTAL_PROMOTE_NERI:
        neri->choice.class_id = CRYSTAL_CONDUCTOR_V1;
        neri->power = 3;
        emit_data(core, CRYSTAL_PROMOTED, NERI_SLOT, CRYSTAL_CONDUCTOR_V1);
        break;
    case CRYSTAL_EQUIP_ROD:
        --core->windward.rods_in_bag;
        ++neri->power;
        emit_data(core, CRYSTAL_EQUIPPED, NERI_SLOT, CRYSTAL_ROD_V1);
        break;
    case CRYSTAL_CHALLENGE:
        core->state.mode = CRYSTAL_BATTLE;
        core->battle_target_count = 2;
        core->battle_targets[0] = (CrystalBattleTarget){0, 0};
        core->battle_targets[1] = (CrystalBattleTarget){1, 8};
        core->battle_slot = NERI_SLOT;
        emit_data(core, CRYSTAL_BATTLE_STARTED, NERI_SLOT, core->battle_target_count);
        break;
    case CRYSTAL_OPEN_GATE:
        core->party.place = CRYSTAL_BEACON_V1;
        core->windward.ended = 1;
        emit_data(core, CRYSTAL_ARRIVED, core->party.place, 0);
        emit(core, CRYSTAL_ENDING);
        break;
    case BATTLE_ACTION:
        step_spire_battle(core);
        break;
    }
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
    if (core->fixture == CRYSTAL_WINDWARD_V1) {
        step_campaign(core);
    } else if (core->fixture == CRYSTAL_TIDEWAY_V1) {
        step_region(core);
    } else if (core->pending == CREATE_PARTY) {
        core->party.count = CRYSTAL_PARTY_CAPACITY;
        core->party.coins = STARTING_COINS;
        core->party.tonics = STARTING_TONICS;
        memcpy(core->party.members, core->pending_party, sizeof(core->party.members));
        emit(core, CRYSTAL_PARTY_CREATED);
    } else if (core->pending == TOWN_ACTION) {
        step_town(core);
    } else if (core->pending == BATTLE_ACTION) {
        step_battle(core);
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
    if (core->fixture == CRYSTAL_CORRIDOR_V1) {
        return CRYSTAL_UNSUPPORTED_FIXTURE;
    }
    *out = core->party;
    return CRYSTAL_OK;
}

CrystalResult crystal_get_windward(const CrystalCore *core, CrystalWindwardSnapshot *out,
                                   uint32_t out_size)
{
    if (core == NULL || out == NULL || out_size != CRYSTAL_WINDWARD_SNAPSHOT_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->fixture != CRYSTAL_WINDWARD_V1 && core->fixture != CRYSTAL_TIDEWAY_V1) {
        return CRYSTAL_UNSUPPORTED_FIXTURE;
    }
    *out = core->windward;
    return CRYSTAL_OK;
}

CrystalResult crystal_get_town(const CrystalCore *core, CrystalTownSnapshot *out,
                              uint32_t out_size)
{
    if (core == NULL || out == NULL || out_size != CRYSTAL_TOWN_SNAPSHOT_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->fixture != CRYSTAL_LANTERN_FORD_V1) {
        return CRYSTAL_UNSUPPORTED_FIXTURE;
    }
    *out = core->town;
    return CRYSTAL_OK;
}

CrystalResult crystal_get_battle(const CrystalCore *core, CrystalBattleSnapshot *out,
                                uint32_t out_size)
{
    if (core == NULL || out == NULL || out_size != CRYSTAL_BATTLE_SNAPSHOT_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->fixture != CRYSTAL_LANTERN_FORD_V1) {
        return CRYSTAL_UNSUPPORTED_FIXTURE;
    }
    *out = (CrystalBattleSnapshot){CRYSTAL_BATTLE_SNAPSHOT_SIZE, core->battle_slot,
                                   core->battle_target, core->state.target_hp, core->retreat_place};
    return CRYSTAL_OK;
}

CrystalResult crystal_get_battle_targets(const CrystalCore *core,
                                         CrystalBattleTargetsSnapshot *out,
                                         uint32_t out_size)
{
    if (core == NULL || out == NULL || out_size != CRYSTAL_BATTLE_TARGETS_SNAPSHOT_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->fixture == CRYSTAL_CORRIDOR_V1) {
        return CRYSTAL_UNSUPPORTED_FIXTURE;
    }
    *out = (CrystalBattleTargetsSnapshot){
        CRYSTAL_BATTLE_TARGETS_SNAPSHOT_SIZE,
        core->battle_slot,
        core->battle_target_count,
        {core->battle_targets[0], core->battle_targets[1]},
        core->retreat_place
    };
    return CRYSTAL_OK;
}

CrystalResult crystal_get_quest(const CrystalCore *core, CrystalQuestSnapshot *out,
                               uint32_t out_size)
{
    if (core == NULL || out == NULL || out_size != CRYSTAL_QUEST_SNAPSHOT_SIZE) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->fixture != CRYSTAL_LANTERN_FORD_V1) {
        return CRYSTAL_UNSUPPORTED_FIXTURE;
    }
    const uint32_t open = core->quest_stage == QUEST_CROSSING_OPEN;
    *out = (CrystalQuestSnapshot){CRYSTAL_QUEST_SNAPSHOT_SIZE,
                                  core->quest_stage >= QUEST_GUARDIAN_DEFEATED, open, open, core->crossed};
    return CRYSTAL_OK;
}

static void write_le32(uint8_t *out, uint32_t value)
{
    for (uint32_t byte = 0; byte < 4; ++byte) {
        out[byte] = (uint8_t)(value >> (byte * 8));
    }
}

static void write_party_state(const CrystalCore *core, uint8_t *out, uint32_t schema)
{
    const CrystalPartySnapshot *party = &core->party;
    const uint32_t words[] = {
        schema, core->fixture, core->profile, core->seed,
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

static void write_town_state(const CrystalCore *core, uint8_t *out, uint32_t schema)
{
    write_party_state(core, out, schema);
    out += CRYSTAL_PARTY_STATE_SIZE;
    write_le32(out, core->town.shop_open);
    write_le32(out + 4, core->town.reed_blades);
    write_le32(out + 8, core->town.iron_lanterns);
    for (size_t slot = 0; slot < CRYSTAL_PARTY_CAPACITY; ++slot) {
        write_le32(out + 12 + slot * 4, core->town.equipment[slot]);
    }
}

static uint32_t schema_for_size(uint32_t size)
{
    switch (size) {
    case CRYSTAL_CANONICAL_STATE_SIZE: return CRYSTAL_CANONICAL_STATE_V1;
    case CRYSTAL_PARTY_STATE_SIZE: return CRYSTAL_CANONICAL_STATE_V2;
    case CRYSTAL_TOWN_STATE_SIZE: return CRYSTAL_CANONICAL_STATE_V3;
    case CRYSTAL_ENCOUNTER_STATE_SIZE: return CRYSTAL_CANONICAL_STATE_V4;
    case CRYSTAL_QUEST_STATE_SIZE: return CRYSTAL_CANONICAL_STATE_V5;
    case CRYSTAL_FIELD_STATE_SIZE: return CRYSTAL_CANONICAL_STATE_V6;
    case CRYSTAL_TARGETING_STATE_SIZE: return CRYSTAL_CANONICAL_STATE_V7;
    default: return 0;
    }
}

CrystalResult crystal_write_canonical_state(const CrystalCore *core, uint8_t *out,
                                            uint32_t out_size)
{
    if (core == NULL || out == NULL) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->fixture == CRYSTAL_WINDWARD_V1 || core->fixture == CRYSTAL_TIDEWAY_V1) {
        const int regional = core->fixture == CRYSTAL_TIDEWAY_V1;
        const int training = out_size == (regional ? CRYSTAL_REGION_BATTLE_SIZE : CRYSTAL_TRAINING_STATE_SIZE);
        const uint32_t field_size = regional ? CRYSTAL_TIDEWAY_STATE_SIZE : CRYSTAL_WINDWARD_STATE_SIZE;
        if (!training && out_size != field_size) return CRYSTAL_INVALID_ARGUMENT;
        if (core->pending || core->event_count) return CRYSTAL_BUSY;
        if (!training && core->battle_target_count) return CRYSTAL_INCOMPATIBLE_SCHEMA;
        uint32_t schema = regional ? CRYSTAL_CANONICAL_STATE_V10 : CRYSTAL_CANONICAL_STATE_V8;
        if (training) schema = regional ? CRYSTAL_CANONICAL_STATE_V11 : CRYSTAL_CANONICAL_STATE_V9;
        write_party_state(core, out, schema);
        uint8_t *tail = out + CRYSTAL_PARTY_STATE_SIZE;
        write_le32(tail, core->windward.skiff);
        write_le32(tail + 4, core->windward.rods_in_bag);
        write_le32(tail + 8, core->windward.seal);
        write_le32(tail + 12, core->windward.ended);
        if (regional) {
            write_le32(tail + 16, core->region.x);
            write_le32(tail + 20, core->region.y);
            write_le32(tail + 24, core->region.flags);
        }
        if (training) {
            uint8_t *battle = out + field_size;
            write_le32(battle, core->battle_slot);
            write_le32(battle + 4, core->battle_target_count);
            for (uint32_t i = 0; i < CRYSTAL_MAX_BATTLE_TARGETS; ++i) {
                write_le32(battle + 8 + 8 * i, core->battle_targets[i].id);
                write_le32(battle + 12 + 8 * i, core->battle_targets[i].hp);
            }
        }
        return CRYSTAL_OK;
    }
    const uint32_t schema = schema_for_size(out_size);
    if (schema == 0 || (core->fixture == CRYSTAL_CORRIDOR_V1) != (schema == CRYSTAL_CANONICAL_STATE_V1)) {
        return CRYSTAL_INVALID_ARGUMENT;
    }
    if (core->pending != 0 || core->event_count != 0) {
        return CRYSTAL_BUSY;
    }
    if (core->fixture == CRYSTAL_LANTERN_FORD_V1) {
        if (schema == CRYSTAL_CANONICAL_STATE_V2 && core->state.tick > 1) {
            return CRYSTAL_INCOMPATIBLE_SCHEMA;
        }
        if (schema == CRYSTAL_CANONICAL_STATE_V3 &&
            (core->encounters || core->battle_target || core->party.rng_draws ||
             core->party.place > CRYSTAL_LANTERN_TRAIL_ENTRY_V1)) {
            return CRYSTAL_INCOMPATIBLE_SCHEMA;
        }
        if (schema == CRYSTAL_CANONICAL_STATE_V4 &&
            (core->quest_stage != QUEST_LOCKED || core->party.place == CRYSTAL_LANTERN_LOOKOUT_V1)) {
            return CRYSTAL_INCOMPATIBLE_SCHEMA;
        }
        if (schema == CRYSTAL_CANONICAL_STATE_V5 && core->crossed) {
            return CRYSTAL_INCOMPATIBLE_SCHEMA;
        }
        if (schema <= CRYSTAL_CANONICAL_STATE_V6 && core->battle_target_count > 1) {
            return CRYSTAL_INCOMPATIBLE_SCHEMA;
        }
        if (schema == CRYSTAL_CANONICAL_STATE_V2) {
            write_party_state(core, out, schema);
        } else {
            write_town_state(core, out, schema);
        }
        if (schema >= CRYSTAL_CANONICAL_STATE_V4) {
            uint8_t *tail = out + CRYSTAL_TOWN_STATE_SIZE;
            write_le32(tail, core->encounters);
            write_le32(tail + 4, core->battle_target);
            write_le32(tail + 8, core->state.target_hp);
            write_le32(tail + 12, core->battle_slot);
            write_le32(tail + 16, core->retreat_place);
        }
        if (schema >= CRYSTAL_CANONICAL_STATE_V5) {
            write_le32(out + CRYSTAL_ENCOUNTER_STATE_SIZE, core->quest_stage);
        }
        if (schema >= CRYSTAL_CANONICAL_STATE_V6) {
            write_le32(out + CRYSTAL_QUEST_STATE_SIZE, core->crossed);
        }
        if (schema == CRYSTAL_CANONICAL_STATE_V7) {
            uint8_t *tail = out + CRYSTAL_FIELD_STATE_SIZE;
            write_le32(tail, core->battle_target_count);
            write_le32(tail + 4, core->battle_targets[1].id);
            write_le32(tail + 8, core->battle_targets[1].hp);
        }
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

CrystalResult crystal_write_spire_checkpoint(const CrystalCore *core, uint8_t *out,
                                             uint32_t out_size)
{
    if (!core || !out || out_size != CRYSTAL_WINDWARD_STATE_SIZE) return CRYSTAL_INVALID_ARGUMENT;
    if (core->fixture != CRYSTAL_WINDWARD_V1) return CRYSTAL_UNSUPPORTED_FIXTURE;
    if (core->pending || core->event_count) return CRYSTAL_BUSY;
    if (core->party.place != CRYSTAL_SPIRE_V1 || !core->windward.seal ||
        core->state.mode != CRYSTAL_WORLD) return CRYSTAL_INVALID_COMMAND;
    if (core->state.tick == UINT32_MAX) return CRYSTAL_COUNTER_LIMIT;
    return crystal_write_canonical_state(core, out, out_size);
}

static uint32_t read_le32(const uint8_t *bytes)
{
    return (uint32_t)bytes[0] | ((uint32_t)bytes[1] << 8) |
           ((uint32_t)bytes[2] << 16) | ((uint32_t)bytes[3] << 24);
}

static int valid_town_state(const CrystalPartySnapshot *party, const CrystalTownSnapshot *town,
                            uint32_t available_coins)
{
    if (party->place < CRYSTAL_LANTERN_TOWN_V1 || party->place > CRYSTAL_LANTERN_FAR_BANK_V1 ||
        town->shop_open > 1 || (town->shop_open && party->place != CRYSTAL_LANTERN_SHOP_V1)) {
        return 0;
    }
    uint64_t blades = town->reed_blades;
    for (size_t slot = 0; slot < CRYSTAL_PARTY_CAPACITY; ++slot) {
        const uint32_t item = town->equipment[slot];
        if (item != 0) {
            if (slot >= party->count || item != CRYSTAL_REED_BLADE_V1) {
                return 0;
            }
            ++blades;
        }
    }
    const uint64_t spent = blades * REED_BLADE_PRICE + (uint64_t)town->iron_lanterns * IRON_LANTERN_PRICE;
    return party->count == 0 ? spent == 0 && !town->shop_open :
                               (uint64_t)party->coins + spent == available_coins;
}

static int valid_encounter_state(const CrystalPartySnapshot *party, const CrystalBattleSnapshot *battle,
                                 uint32_t target_count, CrystalBattleTarget second,
                                 uint32_t encounters, uint32_t quest_stage, uint32_t tick)
{
    if (target_count > CRYSTAL_MAX_BATTLE_TARGETS) {
        return 0;
    }
    if (target_count == 2) {
        return quest_stage == QUEST_LOCKED && encounters == 0 &&
               party->place == CRYSTAL_LANTERN_TOWN_V1 && party->count == CRYSTAL_PARTY_CAPACITY &&
               tick >= 1 && battle->active_slot < party->count && battle->retreat_place == 0 &&
               battle->target == CRYSTAL_REED_MOTH_V1 && battle->target_hp == 0 &&
               second.id == CRYSTAL_SILT_MOTH_V1 && second.hp > 0 && second.hp <= 7;
    }
    if (second.id != 0 || second.hp != 0 || target_count != (uint32_t)(battle->target != 0)) {
        return 0;
    }
    if (quest_stage > QUEST_CROSSING_OPEN ||
        (quest_stage != QUEST_LOCKED && (!(encounters & MOTE_CLEARED) || !party->rng_draws)) ||
        (encounters & ~(MOTE_CLEARED | WISP_CLEARED | MOTE_REWARDED)) != 0 ||
        ((encounters & (WISP_CLEARED | MOTE_REWARDED)) && !(encounters & MOTE_CLEARED)) ||
        (party->place >= CRYSTAL_LANTERN_TRAIL_WISP_V1 && !(encounters & MOTE_CLEARED)) ||
        (party->place == CRYSTAL_LANTERN_TRAIL_END_V1 && !(encounters & WISP_CLEARED)) ||
        ((encounters || battle->target) && tick <= 1) ||
        (party->rng_draws && !encounters && !battle->target)) {
        return 0;
    }
    if (battle->target == 0) {
        const uint32_t local_target = encounter_at(party->place);
        return battle->active_slot == 0 && battle->target_hp == 0 && battle->retreat_place == 0 &&
               (local_target == 0 || encounter_cleared(local_target, encounters, quest_stage));
    }
    const uint32_t retreat = battle->target == CRYSTAL_GUARDIAN_V1 ?
                             CRYSTAL_LANTERN_TRAIL_MOTE_V1 : party->place - 1;
    return battle->target == encounter_at(party->place) &&
           !encounter_cleared(battle->target, encounters, quest_stage) && battle->active_slot < party->count &&
           battle->target_hp > 0 && battle->target_hp <= encounter_hp(battle->target) &&
           battle->retreat_place == retreat;
}

static CrystalResult restore_party_state(CrystalCore *core, const uint8_t *data, uint32_t schema)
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
    CrystalTownSnapshot town = {.size = CRYSTAL_TOWN_SNAPSHOT_SIZE};
    if (schema >= CRYSTAL_CANONICAL_STATE_V3) {
        const uint8_t *tail = data + CRYSTAL_PARTY_STATE_SIZE;
        town.shop_open = read_le32(tail);
        town.reed_blades = read_le32(tail + 4);
        town.iron_lanterns = read_le32(tail + 8);
        for (size_t slot = 0; slot < CRYSTAL_PARTY_CAPACITY; ++slot) {
            town.equipment[slot] = read_le32(tail + 12 + slot * 4);
        }
    }
    uint32_t encounters = 0;
    CrystalBattleSnapshot battle = {0};
    if (schema >= CRYSTAL_CANONICAL_STATE_V4) {
        const uint8_t *tail = data + CRYSTAL_TOWN_STATE_SIZE;
        encounters = read_le32(tail);
        battle.target = read_le32(tail + 4);
        battle.target_hp = read_le32(tail + 8);
        battle.active_slot = read_le32(tail + 12);
        battle.retreat_place = read_le32(tail + 16);
    } else if (party.rng_draws != 0 || party.place > CRYSTAL_LANTERN_TRAIL_ENTRY_V1) {
        return CRYSTAL_INVALID_SAVE;
    }
    uint32_t quest_stage = QUEST_LOCKED;
    if (schema >= CRYSTAL_CANONICAL_STATE_V5) {
        quest_stage = read_le32(data + CRYSTAL_ENCOUNTER_STATE_SIZE);
    } else if (party.place == CRYSTAL_LANTERN_LOOKOUT_V1) {
        return CRYSTAL_INVALID_SAVE;
    }
    const uint32_t crossed = schema >= CRYSTAL_CANONICAL_STATE_V6 ?
                             read_le32(data + CRYSTAL_QUEST_STATE_SIZE) : 0;
    uint32_t target_count = battle.target ? 1 : 0;
    CrystalBattleTarget second = {0, 0};
    if (schema == CRYSTAL_CANONICAL_STATE_V7) {
        const uint8_t *tail = data + CRYSTAL_FIELD_STATE_SIZE;
        target_count = read_le32(tail);
        second.id = read_le32(tail + 4);
        second.hp = read_le32(tail + 8);
    }
    if (crossed != (uint32_t)(party.place == CRYSTAL_LANTERN_FAR_BANK_V1) ||
        (crossed && (quest_stage != QUEST_CROSSING_OPEN || !(encounters & WISP_CLEARED)))) {
        return CRYSTAL_INVALID_SAVE;
    }
    const uint32_t issued_coins = STARTING_COINS + ((encounters & MOTE_REWARDED) ? MOTE_COINS : 0) +
                                  (quest_stage == QUEST_CROSSING_OPEN ? QUEST_COINS : 0);
    if (party.rng_draws > tick || !valid_town_state(&party, &town, issued_coins) ||
        !valid_encounter_state(&party, &battle, target_count, second, encounters, quest_stage, tick) ||
        ((schema == CRYSTAL_CANONICAL_STATE_V2 || tick <= 1) && party.place != CRYSTAL_LANTERN_TOWN_V1)) {
        return CRYSTAL_INVALID_SAVE;
    }
    if (party.count == CRYSTAL_PARTY_CAPACITY) {
        if (tick == 0 || party.tonics > STARTING_TONICS ||
            ((!encounters && !battle.target) && party.tonics != STARTING_TONICS) ||
            (schema == CRYSTAL_CANONICAL_STATE_V2 && tick != 1) ||
            (tick == 1 && party.coins != STARTING_COINS)) {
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
        const uint32_t hp = read_le32(record + 4);
        const uint32_t charges = read_le32(record + 12);
        const int battle_started = schema >= CRYSTAL_CANONICAL_STATE_V4 && slot < party.count &&
                                   (encounters || battle.target);
        if (memcmp(member->choice.name, choice.name, sizeof(choice.name)) != 0 ||
            member->choice.class_id != choice.class_id || member->power != read_le32(record + 8) ||
            (battle_started ? (hp == 0 || hp > member->hp || charges > member->charges) :
                              (hp != member->hp || charges != member->charges))) {
            return CRYSTAL_INVALID_SAVE;
        }
        party.members[slot].hp = hp;
        party.members[slot].charges = charges;
        record += 16;
    }
    core->seed = seed;
    core->state.tick = tick;
    core->party = party;
    core->town = town;
    core->encounters = encounters;
    core->battle_target = battle.target;
    core->battle_target_count = target_count;
    core->battle_targets[0] = target_count ? (CrystalBattleTarget){battle.target, battle.target_hp} :
                                             (CrystalBattleTarget){0, 0};
    core->battle_targets[1] = target_count == 2 ? second : (CrystalBattleTarget){0, 0};
    core->battle_slot = battle.active_slot;
    core->retreat_place = battle.retreat_place;
    core->quest_stage = quest_stage;
    core->crossed = crossed;
    core->state.mode = target_count ? CRYSTAL_BATTLE : CRYSTAL_WORLD;
    core->state.target_hp = battle.target_hp;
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

static CrystalResult restore_spire(CrystalCore *core, const uint8_t *data)
{
    if (read_le32(data) != CRYSTAL_CANONICAL_STATE_V8) return CRYSTAL_INCOMPATIBLE_SCHEMA;
    if (core->fixture != CRYSTAL_WINDWARD_V1 || read_le32(data + 4) != core->fixture)
        return CRYSTAL_INCOMPATIBLE_CONTENT;
    if (read_le32(data + 8) != core->profile) return CRYSTAL_INCOMPATIBLE_PROFILE;

    /* Rebuild the fixed roster and check the entire encoding, including name
       padding, before committing. Never copy transient battle or queue state. */
    CrystalCore next = {
        .fixture = core->fixture, .profile = core->profile, .seed = read_le32(data + 12),
        .state = {.size = CRYSTAL_SNAPSHOT_SIZE, .mode = CRYSTAL_WORLD, .tick = read_le32(data + 16)},
        .party = {.size = CRYSTAL_PARTY_SNAPSHOT_SIZE, .profile = core->profile,
                  .place = CRYSTAL_SPIRE_V1, .rng_draws = read_le32(data + 24), .coins = SPIRE_COINS},
        .windward = {.size = CRYSTAL_WINDWARD_SNAPSHOT_SIZE, .skiff = 1, .seal = 1,
                     .rods_in_bag = read_le32(data + CRYSTAL_PARTY_STATE_SIZE + 4)}
    };
    init_standard_party(&next);
    const uint8_t *slot = data + 40 + NERI_SLOT * (CRYSTAL_PARTY_NAME_SIZE + 16);
    const uint8_t *stats = slot + CRYSTAL_PARTY_NAME_SIZE;
    CrystalPartyMember *neri = &next.party.members[NERI_SLOT];
    const int promoted = read_le32(stats) == CRYSTAL_CONDUCTOR_V1;
    const int equipped = next.windward.rods_in_bag == 0;
    neri->charges = read_le32(stats + 12);
    if (next.windward.rods_in_bag > 1 || (equipped && !promoted) || neri->charges > 1)
        return CRYSTAL_INVALID_SAVE;
    if (promoted) {
        neri->choice.class_id = CRYSTAL_CONDUCTOR_V1;
        neri->power = 3 + equipped;
    }
    /* Claim, sail, challenge and one tick per hit, plus optional training.
       A passive eight-HP target takes two to four successful hits. */
    if (next.party.rng_draws < 2 || next.party.rng_draws > 4 ||
        next.state.tick < 3u + promoted + equipped + next.party.rng_draws ||
        next.state.tick == UINT32_MAX) return CRYSTAL_INVALID_SAVE;
    uint8_t expected[CRYSTAL_WINDWARD_STATE_SIZE];
    if (crystal_write_spire_checkpoint(&next, expected, sizeof(expected)) != CRYSTAL_OK ||
        memcmp(data, expected, sizeof(expected)) != 0) return CRYSTAL_INVALID_SAVE;
    *core = next;
    return CRYSTAL_OK;
}

static CrystalResult restore_region(CrystalCore *core, const uint8_t *data)
{
    if (read_le32(data) != CRYSTAL_CANONICAL_STATE_V10) return CRYSTAL_INCOMPATIBLE_SCHEMA;
    if (core->fixture != CRYSTAL_TIDEWAY_V1 || read_le32(data + 4) != core->fixture)
        return CRYSTAL_INCOMPATIBLE_CONTENT;
    if (read_le32(data + 8) != core->profile) return CRYSTAL_INCOMPATIBLE_PROFILE;
    uint32_t place = read_le32(data + 20);
    uint32_t flags = read_le32(data + CRYSTAL_PARTY_STATE_SIZE + 24);
    if (!valid_region(place, flags)) return CRYSTAL_INVALID_SAVE;
    CrystalCore next = {
        .fixture = core->fixture, .profile = core->profile, .seed = read_le32(data + 12),
        .state = {.size = CRYSTAL_SNAPSHOT_SIZE, .mode = CRYSTAL_WORLD, .tick = read_le32(data + 16)},
        .party = {.size = CRYSTAL_PARTY_SNAPSHOT_SIZE, .profile = core->profile}
    };
    start_region(&next, place, flags);
    next.event_count = 0;
    /* A field save can follow training without a fight, or a victory without
       a cast. Rebuild variable party fields before validating every byte. */
    const uint8_t *stats = data + 40 + NERI_SLOT * (CRYSTAL_PARTY_NAME_SIZE + 16)
                           + CRYSTAL_PARTY_NAME_SIZE;
    CrystalPartyMember *neri = &next.party.members[NERI_SLOT];
    const int promoted = read_le32(stats) == CRYSTAL_CONDUCTOR_V1;
    next.windward.rods_in_bag = read_le32(data + CRYSTAL_PARTY_STATE_SIZE + 4);
    next.windward.ended = read_le32(data + CRYSTAL_PARTY_STATE_SIZE + 12);
    next.party.rng_draws = read_le32(data + 24);
    neri->charges = read_le32(stats + 12);
    if (next.windward.rods_in_bag > 1 || (!next.windward.rods_in_bag && !promoted) ||
        (promoted && !(flags & CRYSTAL_PEARL)) || neri->charges > 1 ||
        next.windward.ended > 1 || (next.windward.ended && place != 15))
        return CRYSTAL_INVALID_SAVE;
    if (next.windward.seal) {
        if (next.party.rng_draws < 2 || next.party.rng_draws > 4) return CRYSTAL_INVALID_SAVE;
    } else if (next.party.rng_draws || !neri->charges) return CRYSTAL_INVALID_SAVE;
    neri->choice.class_id = promoted ? CRYSTAL_CONDUCTOR_V1 : CRYSTAL_SPARK_V1;
    neri->power = promoted ? 3 + !next.windward.rods_in_bag : 2;
    uint8_t expected[CRYSTAL_TIDEWAY_STATE_SIZE];
    if (crystal_write_canonical_state(&next, expected, sizeof(expected)) != CRYSTAL_OK ||
        memcmp(data, expected, sizeof(expected))) return CRYSTAL_INVALID_SAVE;
    *core = next;
    return CRYSTAL_OK;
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
    /* V3 town and V10 region payloads have the same length. */
    if (size == CRYSTAL_TIDEWAY_STATE_SIZE && read_le32(data) == CRYSTAL_CANONICAL_STATE_V10)
        return restore_region(core, data);
    if (size == CRYSTAL_WINDWARD_STATE_SIZE) return restore_spire(core, data);
    if (size == CRYSTAL_TRAINING_STATE_SIZE) return CRYSTAL_INCOMPATIBLE_SCHEMA;
    const uint32_t schema = schema_for_size(size);
    if (schema == 0) {
        return CRYSTAL_INVALID_SAVE;
    }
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
        return restore_party_state(core, data, schema);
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
    for (size_t i = 0; i < core->event_count; ++i) {
        out[i] = core->events[i].event;
    }
    core->event_count = 0;
    return CRYSTAL_OK;
}

CrystalResult crystal_poll_semantic_events(CrystalCore *core, CrystalSemanticEvent *out,
                                           uint32_t capacity, uint32_t event_size, uint32_t *count)
{
    if (core == NULL || count == NULL || event_size != CRYSTAL_SEMANTIC_EVENT_SIZE ||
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
