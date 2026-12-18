#ifndef CRYSTAL_CORE_H
#define CRYSTAL_CORE_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define CRYSTAL_ABI_VERSION UINT32_C(1)
#define CRYSTAL_CONFIG_SIZE UINT32_C(20)
#define CRYSTAL_COMMAND_SIZE UINT32_C(8)
#define CRYSTAL_SNAPSHOT_SIZE UINT32_C(24)
#define CRYSTAL_EVENT_SIZE UINT32_C(8)
#define CRYSTAL_MAX_EVENTS_PER_TICK UINT32_C(5)
#define CRYSTAL_CANONICAL_STATE_V1 UINT32_C(1)
#define CRYSTAL_CANONICAL_STATE_SIZE UINT32_C(32)
#define CRYSTAL_CANONICAL_STATE_V2 UINT32_C(2)
#define CRYSTAL_PARTY_STATE_SIZE UINT32_C(232)
#define CRYSTAL_PARTY_CAPACITY UINT32_C(4)
#define CRYSTAL_PARTY_NAME_SIZE UINT32_C(32)
#define CRYSTAL_PARTY_SUBMISSION_SIZE UINT32_C(152)
#define CRYSTAL_PARTY_SNAPSHOT_SIZE UINT32_C(220)
#define CRYSTAL_CANONICAL_STATE_V3 UINT32_C(3)
#define CRYSTAL_TOWN_STATE_SIZE UINT32_C(260)
#define CRYSTAL_TOWN_COMMAND_SIZE UINT32_C(16)
#define CRYSTAL_TOWN_SNAPSHOT_SIZE UINT32_C(32)
#define CRYSTAL_SEMANTIC_EVENT_SIZE UINT32_C(16)
#define CRYSTAL_CANONICAL_STATE_V4 UINT32_C(4)
#define CRYSTAL_ENCOUNTER_STATE_SIZE UINT32_C(280)
#define CRYSTAL_BATTLE_COMMAND_SIZE UINT32_C(16)
#define CRYSTAL_BATTLE_SNAPSHOT_SIZE UINT32_C(20)
#define CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK CRYSTAL_MAX_EVENTS_PER_TICK
#define CRYSTAL_CANONICAL_STATE_V5 UINT32_C(5)
#define CRYSTAL_QUEST_STATE_SIZE UINT32_C(284)
#define CRYSTAL_QUEST_SNAPSHOT_SIZE UINT32_C(20)
#define CRYSTAL_CANONICAL_STATE_V6 UINT32_C(6)
#define CRYSTAL_FIELD_STATE_SIZE UINT32_C(288)
#define CRYSTAL_CANONICAL_STATE_V7 UINT32_C(7)
#define CRYSTAL_TARGETING_STATE_SIZE UINT32_C(300)
#define CRYSTAL_MAX_BATTLE_TARGETS UINT32_C(2)
#define CRYSTAL_BATTLE_TARGETS_SNAPSHOT_SIZE UINT32_C(32)

#define CRYSTAL_CANONICAL_STATE_V10 UINT32_C(10)
#define CRYSTAL_TIDEWAY_STATE_SIZE UINT32_C(260)
#define CRYSTAL_CANONICAL_STATE_V11 UINT32_C(11)
#define CRYSTAL_REGION_BATTLE_SIZE UINT32_C(284)
#define CRYSTAL_REGION_SNAPSHOT_SIZE UINT32_C(16)

#define CRYSTAL_CANONICAL_STATE_V8 UINT32_C(8)
#define CRYSTAL_WINDWARD_STATE_SIZE UINT32_C(248)
#define CRYSTAL_CANONICAL_STATE_V9 UINT32_C(9)
#define CRYSTAL_TRAINING_STATE_SIZE UINT32_C(272)
#define CRYSTAL_WINDWARD_SNAPSHOT_SIZE UINT32_C(20)

typedef struct CrystalCore CrystalCore;
typedef int32_t CrystalResult;

enum {
    CRYSTAL_OK = 0,
    CRYSTAL_INVALID_ARGUMENT = 1,
    CRYSTAL_UNSUPPORTED_ABI = 2,
    CRYSTAL_UNSUPPORTED_FIXTURE = 3,
    CRYSTAL_OUT_OF_MEMORY = 4,
    CRYSTAL_INVALID_COMMAND = 5,
    CRYSTAL_BUSY = 6,
    CRYSTAL_NO_COMMAND = 7,
    CRYSTAL_BUFFER_TOO_SMALL = 8,
    CRYSTAL_COUNTER_LIMIT = 9,
    CRYSTAL_INVALID_SAVE = 10,
    CRYSTAL_INCOMPATIBLE_SCHEMA = 11,
    CRYSTAL_INCOMPATIBLE_CONTENT = 12,
    CRYSTAL_INCOMPATIBLE_PROFILE = 13,
    CRYSTAL_INVALID_PARTY_SIZE = 14,
    CRYSTAL_INVALID_PARTY_MEMBER = 15,
    CRYSTAL_BLOCKED = 16,
    CRYSTAL_UNREACHABLE = 17,
    CRYSTAL_INSUFFICIENT_FUNDS = 18,
    CRYSTAL_ITEM_UNAVAILABLE = 19,
    CRYSTAL_OUT_OF_TURN = 20,
    CRYSTAL_INVALID_TARGET = 21,
    CRYSTAL_NO_CHARGES = 22,
    CRYSTAL_CROSSING_LOCKED = 23,
    CRYSTAL_SKIFF_REQUIRED = 24,
    CRYSTAL_ALREADY_OWNED = 25,
    CRYSTAL_SEAL_REQUIRED = 26,
    CRYSTAL_CLASS_REQUIRED = 27,
    CRYSTAL_CLEARED = 28,
    CRYSTAL_FINISHED = 29,
    CRYSTAL_PASS_REQUIRED = 30, CRYSTAL_LENS_REQUIRED = 31,
    CRYSTAL_EMBER_REQUIRED = 32, CRYSTAL_PEARL_REQUIRED = 33
};

enum { CRYSTAL_CORRIDOR_V1 = 1, CRYSTAL_LANTERN_FORD_V1 = 2, CRYSTAL_WINDWARD_V1 = 3, CRYSTAL_TIDEWAY_V1 = 4 };
enum { CRYSTAL_QUAY_V1 = 1, CRYSTAL_SPIRE_V1 = 2, CRYSTAL_BEACON_V1 = 3 };
/* Lantern Ford, Windward and Tideway support both profiles. On a fallen physical
   target Classic misses and Enhanced redirects once to the first living target. */
enum { CRYSTAL_CLASSIC_V1 = 1, CRYSTAL_ENHANCED_V1 = 2 };
enum { CRYSTAL_ENTRY_DEFAULT = 0, CRYSTAL_ENTRY_FALLEN_TARGET_V1 = 1 };
enum { CRYSTAL_WORLD = 1, CRYSTAL_BATTLE = 2 };
enum { CRYSTAL_EAST = 1, CRYSTAL_ATTACK = 2,
       CRYSTAL_CLAIM_SKIFF = 6, CRYSTAL_SAIL = 7, CRYSTAL_OPEN_GATE = 8,
       CRYSTAL_PROMOTE_NERI = 9, CRYSTAL_EQUIP_ROD = 10, CRYSTAL_CHALLENGE = 11 };
enum {
    CRYSTAL_LANTERN_TOWN_V1 = 1, CRYSTAL_LANTERN_TOWN_KEEPER_V1 = 2,
    CRYSTAL_LANTERN_SHOP_V1 = 3, CRYSTAL_LANTERN_TRAIL_ENTRY_V1 = 4,
    CRYSTAL_LANTERN_TRAIL_MOTE_V1 = 5, CRYSTAL_LANTERN_TRAIL_WISP_V1 = 6,
    CRYSTAL_LANTERN_TRAIL_END_V1 = 7, CRYSTAL_LANTERN_LOOKOUT_V1 = 8,
    CRYSTAL_LANTERN_FAR_BANK_V1 = 9
};
enum { CRYSTAL_TOWN_MOVE = 1, CRYSTAL_TOWN_INTERACT, CRYSTAL_TOWN_BUY, CRYSTAL_TOWN_EQUIP };
enum { CRYSTAL_TOWN_NORTH = 1, CRYSTAL_TOWN_EAST, CRYSTAL_TOWN_SOUTH, CRYSTAL_TOWN_WEST };
enum { CRYSTAL_KEEPER_V1 = 1, CRYSTAL_VENDOR_V1 };
enum { CRYSTAL_TIDE_NOTICE_V1 = 1, CRYSTAL_TIDE_RELEASED_V1 };
enum { CRYSTAL_REED_BLADE_V1 = 1, CRYSTAL_IRON_LANTERN_V1, CRYSTAL_TONIC_V1, CRYSTAL_ROD_V1 };
enum {
    CRYSTAL_MOTE_V1 = 1, CRYSTAL_WISP_V1 = 2, CRYSTAL_GUARDIAN_V1 = 3,
    CRYSTAL_REED_MOTH_V1 = 4, CRYSTAL_SILT_MOTH_V1 = 5
};
enum { CRYSTAL_MISS_FALLEN_V1 = 1 };
enum { CRYSTAL_BATTLE_ATTACK = 1, CRYSTAL_BATTLE_CAST, CRYSTAL_BATTLE_TONIC, CRYSTAL_BATTLE_FLEE,
       CRYSTAL_BATTLE_WAIT };
enum {
    CRYSTAL_WARDEN_V1 = 1, CRYSTAL_SPARK_V1, CRYSTAL_RANGER_V1,
    CRYSTAL_MEDIC_V1, CRYSTAL_SKIFFHAND_V1, CRYSTAL_LANTERNIST_V1, CRYSTAL_CONDUCTOR_V1
};
enum {
    CRYSTAL_MOVED = 1,
    CRYSTAL_BATTLE_STARTED = 2,
    CRYSTAL_HIT = 3,
    CRYSTAL_BATTLE_WON = 4,
    CRYSTAL_PARTY_CREATED = 5,
    CRYSTAL_DIALOGUE = 6,
    CRYSTAL_SHOP_OPENED = 7,
    CRYSTAL_PURCHASED = 8,
    CRYSTAL_EQUIPPED = 9,
    CRYSTAL_SPELL_HIT = 10,
    CRYSTAL_ITEM_USED = 11,
    CRYSTAL_FLED = 12,
    CRYSTAL_COINS_AWARDED = 13,
    CRYSTAL_GUARDIAN_DEFEATED = 14,
    CRYSTAL_CROSSING_OPENED = 15,
    CRYSTAL_CROSSED = 16,
    CRYSTAL_MISS = 17,
    CRYSTAL_RETARGETED = 18,
    CRYSTAL_ARRIVED = 19,
    CRYSTAL_SKIFF_ACQUIRED = 20,
    CRYSTAL_SAILED = 21,
    CRYSTAL_PROMOTED = 22,
    CRYSTAL_CHARGE_SPENT = 23,
    CRYSTAL_WAITED = 24,
    CRYSTAL_SEAL_AWARDED = 25,
    CRYSTAL_ENDING = 26, CRYSTAL_WALKED = 27,
    CRYSTAL_PASS_RECEIVED = 28, CRYSTAL_LENS_FOUND = 29, CRYSTAL_EMBER_LIT = 30,
    CRYSTAL_PEARL_FOUND = 31, CRYSTAL_BLESSED = 32
};

typedef struct {
    uint32_t size;
    uint32_t abi_version;
    uint32_t fixture;
    uint32_t profile;
    uint32_t seed;
} CrystalConfig;

typedef struct {
    uint32_t size;
    uint32_t kind;
} CrystalCommand;

typedef struct {
    uint32_t size;
    uint32_t tick;
    uint32_t x;
    uint32_t mode;
    uint32_t rng;
    uint32_t target_hp;
} CrystalSnapshot;

typedef struct {
    uint32_t kind;
    uint32_t tick;
} CrystalEvent;

typedef struct {
    CrystalEvent event;
    uint32_t subject;
    uint32_t value;
} CrystalSemanticEvent;

/* MOVE: subject=direction. INTERACT: subject=actor ID. BUY: subject=item ID.
   EQUIP: subject=zero-based party slot, value=item ID. Other values are zero. */
typedef struct {
    uint32_t size;
    uint32_t kind;
    uint32_t subject;
    uint32_t value;
} CrystalTownCommand;

typedef struct {
    uint32_t size;
    uint32_t shop_open;
    uint32_t reed_blades;
    uint32_t iron_lanterns;
    uint32_t equipment[CRYSTAL_PARTY_CAPACITY];
} CrystalTownSnapshot;

/* Actor is a zero-based party slot. Attack and cast target an enemy ID.
   Tonic targets a party slot. Flee uses zero for target. */
typedef struct {
    uint32_t size;
    uint32_t kind;
    uint32_t actor;
    uint32_t target;
} CrystalBattleCommand;

typedef struct {
    uint32_t size;
    uint32_t active_slot;
    uint32_t target;
    uint32_t target_hp;
    uint32_t retreat_place;
} CrystalBattleSnapshot;

typedef struct {
    uint32_t id;
    uint32_t hp;
} CrystalBattleTarget;

typedef struct {
    uint32_t size;
    uint32_t active_slot;
    uint32_t target_count;
    CrystalBattleTarget targets[CRYSTAL_MAX_BATTLE_TARGETS];
    uint32_t retreat_place;
} CrystalBattleTargetsSnapshot;

typedef struct {
    uint32_t size;
    uint32_t guardian_defeated;
    uint32_t crossing_open;
    uint32_t quest_rewarded;
    uint32_t crossed;
} CrystalQuestSnapshot;

typedef struct {
    uint32_t class_id;
    char name[CRYSTAL_PARTY_NAME_SIZE];
} CrystalPartyChoice;

typedef struct {
    uint32_t size;
    uint32_t count;
    CrystalPartyChoice members[CRYSTAL_PARTY_CAPACITY];
} CrystalPartySubmission;

typedef struct {
    CrystalPartyChoice choice;
    uint32_t hp;
    uint32_t power;
    uint32_t charges;
} CrystalPartyMember;

typedef struct {
    uint32_t size;
    uint32_t count;
    uint32_t place;
    uint32_t rng_draws;
    uint32_t profile;
    uint32_t coins;
    uint32_t tonics;
    CrystalPartyMember members[CRYSTAL_PARTY_CAPACITY];
} CrystalPartySnapshot;

typedef struct {
    uint32_t size;
    uint32_t skiff;
    uint32_t rods_in_bag; /* One rod total. Zero in the bag means equipped on Neri. */
    uint32_t seal;
    uint32_t ended;
} CrystalWindwardSnapshot;

/* Tideway also uses this snapshot for skiff, rod, seal and completion.
   Windward starts with an ARRIVED event at tick zero. ARRIVED and SAILED
   carry the destination in subject. Drain before dispatching travel commands.
   Spire training uses Neri (slot 1) and Ira (slot 0). Dispatch ATTACK or CAST with
   a zero-based target index or WAIT with target 0 via crystal_dispatch_battle.
   Read the party (including place and RNG draws) with crystal_get_party. */
CrystalResult crystal_get_windward(const CrystalCore *core, CrystalWindwardSnapshot *out,
                                   uint32_t out_size);

/* Creation clears *out before validation and transfers the handle on success.
   Configuration and commands are copied. Destroy accepts NULL. */
CrystalResult crystal_create(const CrystalConfig *config, CrystalCore **out);
void crystal_destroy(CrystalCore *core);

/* Tideway v1. Region and exit numbers correspond to Gnn and Tnn. The normal
   constructor starts at G01. The entry constructor is for synthetic fixtures. */
enum { CRYSTAL_PASS = 1, CRYSTAL_SKIFF = 2, CRYSTAL_LENS = 4, CRYSTAL_EMBER = 8,
       CRYSTAL_PEARL = 16, CRYSTAL_SEAL = 32, CRYSTAL_BLESSING = 64 };
/* Travel uses crystal_dispatch_travel. Submit the remaining actions through
   crystal_dispatch at G01, G03, G08, G11, G13 and G15 respectively. */
enum { CRYSTAL_WALK = 12, CRYSTAL_TAKE_PASS, CRYSTAL_FOCUS, CRYSTAL_STOKE,
       CRYSTAL_THAW, CRYSTAL_PRAY, CRYSTAL_LIGHT };
typedef struct { uint32_t size, x, y, flags; } CrystalRegionSnapshot;
CrystalResult crystal_create_region_entry(const CrystalConfig *config, uint32_t region,
                                          uint32_t flags, CrystalCore **out);
CrystalResult crystal_get_region(const CrystalCore *core, CrystalRegionSnapshot *out,
                                 uint32_t out_size);
/* Queue a walk or sail. WALKED/SAILED carry the exit and destination as
   subject/value. ARRIVED carries the region as subject. Claim via dispatch. */
CrystalResult crystal_dispatch_travel(CrystalCore *core, uint32_t kind, uint32_t exit_id);

CrystalResult crystal_dispatch(CrystalCore *core, const CrystalCommand *command);
CrystalResult crystal_step(CrystalCore *core);
CrystalResult crystal_get_snapshot(const CrystalCore *core, CrystalSnapshot *out,
                                   uint32_t out_size);

/* Party submission is Lantern Ford v1 only. Dispatch copies a validated submission and step commits
   it once. Slot order is character identity within the party. Names must be
   nonempty, NUL-terminated UTF-8 within CRYSTAL_PARTY_NAME_SIZE bytes. */
CrystalResult crystal_dispatch_party(CrystalCore *core, const CrystalPartySubmission *submission);
CrystalResult crystal_get_party(const CrystalCore *core, CrystalPartySnapshot *out,
                                uint32_t out_size);
CrystalResult crystal_dispatch_town(CrystalCore *core, const CrystalTownCommand *command);
CrystalResult crystal_get_town(const CrystalCore *core, CrystalTownSnapshot *out,
                              uint32_t out_size);
CrystalResult crystal_dispatch_battle(CrystalCore *core, const CrystalBattleCommand *command);
/* Initialize a named Lantern Ford v1 fixture entry (such as fallen_target) on a
   fresh core before any party creation or commands. Emits no events. */
CrystalResult crystal_enter_fixture_entry(CrystalCore *core, uint32_t entry);
/* A target of zero means there is no active encounter. */
CrystalResult crystal_get_battle(const CrystalCore *core, CrystalBattleSnapshot *out,
                                uint32_t out_size);
CrystalResult crystal_get_battle_targets(const CrystalCore *core,
                                         CrystalBattleTargetsSnapshot *out,
                                         uint32_t out_size);
CrystalResult crystal_get_quest(const CrystalCore *core, CrystalQuestSnapshot *out,
                               uint32_t out_size);

/* Write canonical state to an exact-size caller buffer after draining the
   tick's events. A pending command or unread events return CRYSTAL_BUSY.
   Corridor uses V1 and CRYSTAL_CANONICAL_STATE_SIZE. Lantern Ford supports V7
   and CRYSTAL_TARGETING_STATE_SIZE. V2–V6 writes are available while the current
   state fits those versions. Otherwise they return CRYSTAL_INCOMPATIBLE_SCHEMA.
   Windward writes V8 (CRYSTAL_WINDWARD_STATE_SIZE) outside battle or V9
   (CRYSTAL_TRAINING_STATE_SIZE) including battle targets for replay only.
   Only the cleared spire V8 state is a Windward checkpoint.
   Tideway writes V10 (CRYSTAL_TIDEWAY_STATE_SIZE) at drained field boundaries.
   During combat use V11 (CRYSTAL_REGION_BATTLE_SIZE) for replay only. */
CrystalResult crystal_write_canonical_state(const CrystalCore *core, uint8_t *out,
                                            uint32_t out_size);

/* Write a drained, post-victory Windward V8 checkpoint before entering the
   beacon. Other locations and in-progress battles return CRYSTAL_INVALID_COMMAND. */
CrystalResult crystal_write_spire_checkpoint(const CrystalCore *core, uint8_t *out,
                                             uint32_t out_size);

/* Validate and apply a canonical payload at a drained tick boundary.
   The caller owns the bytes and verifies the storage envelope before calling.
   Any failure leaves the handle unchanged. */
CrystalResult crystal_restore_checkpoint(CrystalCore *core, const uint8_t *data,
                                         uint32_t size);

/* A short buffer reports the required count and leaves the queue intact.
   NULL output is valid with capacity zero. event_size is the output stride. */
CrystalResult crystal_poll_events(CrystalCore *core, CrystalEvent *out, uint32_t capacity,
                                  uint32_t event_size, uint32_t *count);

/* Same queue and ownership as crystal_poll_events. For town events, subject
   is the destination, dialogue, vendor or item ID for MOVED, DIALOGUE,
   SHOP_OPENED or PURCHASED. PURCHASED value is the price. EQUIPPED uses the
   party slot as subject and item ID as value. In encounters, BATTLE_STARTED
   and BATTLE_WON carry target ID. HIT and SPELL_HIT carry target ID and
   damage. Read remaining HP from the same tick's battle snapshot. ITEM_USED
   carries item ID and target slot. FLED and COINS_AWARDED carry the outcome
   boolean or reward amount in value. GUARDIAN_DEFEATED, CROSSING_OPENED and CROSSED
   carry value 1. SEAL_AWARDED carries the seal count in value.
   MISS carries the selected target ID in subject and miss reason
   in value. RETARGETED carries the selected target ID in subject and the
   redirected living target ID in value. Unused fields are zero. */
CrystalResult crystal_poll_semantic_events(CrystalCore *core, CrystalSemanticEvent *out,
                                           uint32_t capacity, uint32_t event_size, uint32_t *count);

#ifdef __cplusplus
}
#endif

#endif
