#ifndef CRYSTAL_FIELD_H
#define CRYSTAL_FIELD_H
#include "crystal_core.h"

/* CH01-05 separate fixed-width field ABI. NESW directions are 0 through 3.
   The session bytes are canonical, independent of host alignment and endian. */
#define CRYSTAL_FIELD_SIZE 32
typedef struct { uint8_t bytes[CRYSTAL_FIELD_SIZE]; } CrystalFieldV1;
enum { FIELD_MOVE, FIELD_FACE, FIELD_CONFIRM, FIELD_RETREAT };
enum { FIELD_NONE, FIELD_WALK, FIELD_TURN, FIELD_EXIT, FIELD_PASS,
       FIELD_ALIGN, FIELD_CONTACT, FIELD_BACK };
typedef struct {
    uint32_t tick, profile, flags, facing, contact;
    uint8_t trail[4][2];
    const char *map;
} CrystalFieldViewV1;

CrystalResult crystal_field_start_v1(CrystalFieldV1 *field, uint32_t profile);
CrystalResult crystal_field_step_v1(CrystalFieldV1 *field, uint32_t action,
                                    uint32_t direction, uint32_t *event);
CrystalResult crystal_field_view_v1(const CrystalFieldV1 *field, CrystalFieldViewV1 *view);
/* Reports the token directly ahead of the leader. Outside the map reads as '#'. */
CrystalResult crystal_field_ahead_v1(const CrystalFieldV1 *field, char *token);
CrystalResult crystal_field_restore_v1(CrystalFieldV1 *field, uint32_t profile,
                                       const uint8_t *bytes, uint32_t length);
#endif
