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
#define CRYSTAL_MAX_EVENTS_PER_TICK UINT32_C(2)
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
    CRYSTAL_ITEM_UNAVAILABLE = 19
};

enum { CRYSTAL_CORRIDOR_V1 = 1, CRYSTAL_LANTERN_FORD_V1 = 2 };
enum { CRYSTAL_CLASSIC_V1 = 1 };
enum { CRYSTAL_WORLD = 1, CRYSTAL_BATTLE = 2 };
enum { CRYSTAL_EAST = 1, CRYSTAL_ATTACK = 2 };
enum {
    CRYSTAL_LANTERN_TOWN_V1 = 1, CRYSTAL_LANTERN_TOWN_KEEPER_V1 = 2,
    CRYSTAL_LANTERN_SHOP_V1 = 3, CRYSTAL_LANTERN_TRAIL_ENTRY_V1 = 4
};
enum { CRYSTAL_TOWN_MOVE = 1, CRYSTAL_TOWN_INTERACT, CRYSTAL_TOWN_BUY, CRYSTAL_TOWN_EQUIP };
enum { CRYSTAL_TOWN_NORTH = 1, CRYSTAL_TOWN_EAST, CRYSTAL_TOWN_SOUTH, CRYSTAL_TOWN_WEST };
enum { CRYSTAL_KEEPER_V1 = 1, CRYSTAL_VENDOR_V1 };
enum { CRYSTAL_TIDE_NOTICE_V1 = 1 };
enum { CRYSTAL_REED_BLADE_V1 = 1, CRYSTAL_IRON_LANTERN_V1 };
enum {
    CRYSTAL_WARDEN_V1 = 1, CRYSTAL_SPARK_V1, CRYSTAL_RANGER_V1,
    CRYSTAL_MEDIC_V1, CRYSTAL_SKIFFHAND_V1, CRYSTAL_LANTERNIST_V1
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
    CRYSTAL_EQUIPPED = 9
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

/* Creation clears *out before validation and transfers the handle on success.
   Configuration and commands are copied. Destroy accepts NULL. */
CrystalResult crystal_create(const CrystalConfig *config, CrystalCore **out);
void crystal_destroy(CrystalCore *core);

CrystalResult crystal_dispatch(CrystalCore *core, const CrystalCommand *command);
CrystalResult crystal_step(CrystalCore *core);
CrystalResult crystal_get_snapshot(const CrystalCore *core, CrystalSnapshot *out,
                                   uint32_t out_size);

/* Lantern Ford v1 only. Dispatch copies a validated submission and step commits
   it once. Slot order is character identity within the party. Names must be
   nonempty, NUL-terminated UTF-8 within CRYSTAL_PARTY_NAME_SIZE bytes. */
CrystalResult crystal_dispatch_party(CrystalCore *core, const CrystalPartySubmission *submission);
CrystalResult crystal_get_party(const CrystalCore *core, CrystalPartySnapshot *out,
                                uint32_t out_size);
CrystalResult crystal_dispatch_town(CrystalCore *core, const CrystalTownCommand *command);
CrystalResult crystal_get_town(const CrystalCore *core, CrystalTownSnapshot *out,
                              uint32_t out_size);

/* Write canonical state to an exact-size caller buffer after draining the
   tick's events. A pending command or unread events return CRYSTAL_BUSY.
   Corridor uses V1 and CRYSTAL_CANONICAL_STATE_SIZE. Lantern Ford uses V3 and
   CRYSTAL_TOWN_STATE_SIZE. The V2 size still writes V2 for P03 starting state;
   state beyond P03 returns CRYSTAL_INCOMPATIBLE_SCHEMA for that size. */
CrystalResult crystal_write_canonical_state(const CrystalCore *core, uint8_t *out,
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
   party slot as subject and item ID as value. Unused fields are zero. */
CrystalResult crystal_poll_semantic_events(CrystalCore *core, CrystalSemanticEvent *out,
                                           uint32_t capacity, uint32_t event_size, uint32_t *count);

#ifdef __cplusplus
}
#endif

#endif
