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
    CRYSTAL_INCOMPATIBLE_PROFILE = 13
};

enum { CRYSTAL_CORRIDOR_V1 = 1 };
enum { CRYSTAL_CLASSIC_V1 = 1 };
enum { CRYSTAL_WORLD = 1, CRYSTAL_BATTLE = 2 };
enum { CRYSTAL_EAST = 1, CRYSTAL_ATTACK = 2 };
enum {
    CRYSTAL_MOVED = 1,
    CRYSTAL_BATTLE_STARTED = 2,
    CRYSTAL_HIT = 3,
    CRYSTAL_BATTLE_WON = 4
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

/* Creation clears *out before validation and transfers the handle on success.
   Configuration and commands are copied. Destroy accepts NULL. */
CrystalResult crystal_create(const CrystalConfig *config, CrystalCore **out);
void crystal_destroy(CrystalCore *core);

CrystalResult crystal_dispatch(CrystalCore *core, const CrystalCommand *command);
CrystalResult crystal_step(CrystalCore *core);
CrystalResult crystal_get_snapshot(const CrystalCore *core, CrystalSnapshot *out,
                                   uint32_t out_size);

/* Write canonical state V1 to an exact-size caller buffer after draining the
   tick's events. A pending command or unread events return CRYSTAL_BUSY.
   See docs/knowledge/canonical-replay.md for the byte layout. */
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

#ifdef __cplusplus
}
#endif

#endif
