#ifndef CRYSTAL_JOURNEY_H
#define CRYSTAL_JOURNEY_H
#include "crystal_field.h"

/* CH01-06 party, purse and equipment around an unchanged field state.
   Bytes are canonical: FLJ1, uint32 schema 1, the 32 field bytes, uint32 coins,
   tonics, spare guards, two zero bytes, then four ordered 28-byte members. */
#define CRYSTAL_JOURNEY_SIZE 160
#define CRYSTAL_JOURNEY_NAME 24
typedef struct { uint8_t bytes[CRYSTAL_JOURNEY_SIZE]; } CrystalJourneyV1;

/* Heroes are people with a fixed class. Order and names belong to the player. */
enum { JOURNEY_IRA, JOURNEY_NERI, JOURNEY_TOMA, JOURNEY_VALE };
enum { JOURNEY_GUARD = 1, JOURNEY_TONIC };
/* Field events 0 through 7 keep their meaning. */
enum { JOURNEY_TALK = 8, JOURNEY_LOOK, JOURNEY_BOUGHT, JOURNEY_EQUIPPED,
       JOURNEY_REMOVED, JOURNEY_RESTED, JOURNEY_UPGRADED };
enum { JOURNEY_GUARD_PRICE = 6, JOURNEY_TONIC_PRICE = 3, JOURNEY_REST_PRICE = 2 };

typedef struct {
    uint32_t hero, class_id, hp, max_hp, power, charges, max_charges, guard;
    char name[CRYSTAL_JOURNEY_NAME];
} CrystalJourneyMemberV1;
typedef struct {
    CrystalFieldViewV1 field;
    uint32_t coins, tonics, guards, rest_price, rested;
    CrystalJourneyMemberV1 party[4];
} CrystalJourneyViewV1;

/* Null order or names use Ira, Neri, Toma, Vale. Names are zero-padded UTF-8. */
CrystalResult crystal_journey_start_v1(CrystalJourneyV1 *journey, uint32_t profile,
                                       const uint8_t order[4],
                                       const char names[4][CRYSTAL_JOURNEY_NAME]);
CrystalResult crystal_journey_step_v1(CrystalJourneyV1 *journey, uint32_t action,
                                      uint32_t direction, uint32_t *event);
/* Trading needs the merchant and resting needs the host directly ahead. */
CrystalResult crystal_journey_buy_v1(CrystalJourneyV1 *journey, uint32_t item, uint32_t *event);
CrystalResult crystal_journey_rest_v1(CrystalJourneyV1 *journey, uint32_t *event);
CrystalResult crystal_journey_equip_v1(CrystalJourneyV1 *journey, uint32_t slot,
                                       uint32_t worn, uint32_t *event);
CrystalResult crystal_journey_view_v1(const CrystalJourneyV1 *journey, CrystalJourneyViewV1 *view);
/* Accepts journey bytes or a 32-byte field v1 save. The latter gains a default
   party and purse and reports JOURNEY_UPGRADED. Failure leaves journey unchanged. */
CrystalResult crystal_journey_restore_v1(CrystalJourneyV1 *journey, uint32_t profile,
                                         const uint8_t *bytes, uint32_t length, uint32_t *event);
#endif
