#include "crystal_journey.h"
#include <string.h>

enum { FIELD=8, COINS=40, TONICS=44, GUARDS=45, PARTY=48, MEMBER=28,
       HERO=0, GUARD=1, HP=2, CHARGES=3, NAME=4 };
enum { STARTING_COINS=12, STARTING_TONICS=1 };
static const uint8_t tag[8] = {'F','L','J','1', 1,0,0,0};
/* Class, health, power and charges match the PH2-P03 catalog. */
static const struct { uint32_t class_id; uint8_t hp, power, charges; const char *name; } heroes[4] = {
    {CRYSTAL_WARDEN_V1, 12, 4, 0, "Ira"}, {CRYSTAL_SPARK_V1, 8, 2, 1, "Neri"},
    {CRYSTAL_RANGER_V1, 10, 3, 0, "Toma"}, {CRYSTAL_MEDIC_V1, 9, 2, 0, "Vale"}
};

static uint32_t read32(const uint8_t *p)
{
    return p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}

static void write32(uint8_t *p, uint32_t n)
{
    for (int i=0; i<4; ++i) p[i] = (uint8_t)(n >> (8*i));
}

static CrystalFieldV1 field_of(const uint8_t *s)
{
    CrystalFieldV1 field;
    memcpy(field.bytes, s+FIELD, sizeof(field.bytes));
    return field;
}

/* Printable UTF-8 with zero padding. Quotes and backslashes stay out of transports. */
static int valid_name(const uint8_t *name)
{
    int n = 0;
    while (n < CRYSTAL_JOURNEY_NAME && name[n]) ++n;
    if (!n || n == CRYSTAL_JOURNEY_NAME || name[0] == ' ' || name[n-1] == ' ') return 0;
    for (int i=n; i<CRYSTAL_JOURNEY_NAME; ++i) if (name[i]) return 0;
    for (int i=0; i<n;) {
        uint32_t c = name[i++];
        if (c < 0x80) {
            if (c < ' ' || c == 0x7f || c == '"' || c == '\\') return 0;
            continue;
        }
        if (c < 0xc2 || c > 0xf4) return 0;
        int extra = c < 0xe0 ? 1 : c < 0xf0 ? 2 : 3;
        if (n-i < extra) return 0;
        c &= 0x7fu >> (extra+1);
        for (int j=0; j<extra; ++j) {
            if ((name[i] & 0xc0) != 0x80) return 0;
            c = c<<6 | (name[i++] & 0x3fu);
        }
        const uint32_t least[] = {0, 0xa0, 0x800, 0x10000};
        if (c < least[extra] || c > 0x10ffff || (c >= 0xd800 && c <= 0xdfff)) return 0;
    }
    return 1;
}

static int valid(const uint8_t *s)
{
    CrystalFieldV1 field = field_of(s);
    CrystalFieldViewV1 view;
    if (memcmp(s, tag, sizeof(tag)) || s[46] || s[47] || crystal_field_view_v1(&field, &view)) return 0;
    unsigned seen = 0, guards = s[GUARDS];
    for (int i=0; i<4; ++i) {
        const uint8_t *m = s+PARTY+i*MEMBER;
        if (m[HERO] > 3 || (seen & (1u << m[HERO])) || m[GUARD] > 1 || !valid_name(m+NAME) ||
            m[HP] < 1 || m[HP] > heroes[m[HERO]].hp || m[CHARGES] > heroes[m[HERO]].charges) return 0;
        seen |= 1u << m[HERO];
        guards += m[GUARD];
    }
    /* Nothing pays out yet, so goods and coins cannot exceed the opening purse. */
    uint64_t worth = read32(s+COINS) + (uint64_t)guards*JOURNEY_GUARD_PRICE +
                     (uint64_t)s[TONICS]*JOURNEY_TONIC_PRICE;
    return guards <= 4 && s[TONICS] >= STARTING_TONICS &&
           worth <= STARTING_COINS + STARTING_TONICS*JOURNEY_TONIC_PRICE;
}

static CrystalResult fill(uint8_t *s, const uint8_t *field, const uint8_t order[4],
                          const char names[4][CRYSTAL_JOURNEY_NAME])
{
    memset(s, 0, CRYSTAL_JOURNEY_SIZE);
    memcpy(s, tag, sizeof(tag));
    memcpy(s+FIELD, field, CRYSTAL_FIELD_SIZE);
    write32(s+COINS, STARTING_COINS);
    s[TONICS] = STARTING_TONICS;
    for (int i=0; i<4; ++i) {
        uint8_t *m = s+PARTY+i*MEMBER, hero = order ? order[i] : (uint8_t)i;
        if (hero > 3) return CRYSTAL_INVALID_PARTY_MEMBER;
        m[HERO] = hero;
        m[HP] = heroes[hero].hp;
        m[CHARGES] = heroes[hero].charges;
        if (names) memcpy(m+NAME, names[i], CRYSTAL_JOURNEY_NAME);
        else memcpy(m+NAME, heroes[hero].name, strlen(heroes[hero].name));
    }
    return valid(s) ? CRYSTAL_OK : CRYSTAL_INVALID_PARTY_MEMBER;
}

CrystalResult crystal_journey_start_v1(CrystalJourneyV1 *journey, uint32_t profile,
                                       const uint8_t order[4],
                                       const char names[4][CRYSTAL_JOURNEY_NAME])
{
    if (!journey) return CRYSTAL_INVALID_ARGUMENT;
    CrystalFieldV1 field;
    CrystalJourneyV1 next;
    CrystalResult result = crystal_field_start_v1(&field, profile);
    if (!result) result = fill(next.bytes, field.bytes, order, names);
    if (!result) *journey = next;
    return result;
}

CrystalResult crystal_journey_view_v1(const CrystalJourneyV1 *journey, CrystalJourneyViewV1 *view)
{
    if (!journey || !view || !valid(journey->bytes)) return CRYSTAL_INVALID_ARGUMENT;
    const uint8_t *s = journey->bytes;
    CrystalFieldV1 field = field_of(s);
    CrystalResult result = crystal_field_view_v1(&field, &view->field);
    if (result) return result;
    view->coins = read32(s+COINS);
    view->tonics = s[TONICS];
    view->guards = s[GUARDS];
    view->rest_price = view->coins >= JOURNEY_REST_PRICE ? JOURNEY_REST_PRICE : 0;
    view->rested = 1;
    for (int i=0; i<4; ++i) {
        const uint8_t *m = s+PARTY+i*MEMBER;
        CrystalJourneyMemberV1 *out = &view->party[i];
        out->hero = m[HERO];
        out->class_id = heroes[m[HERO]].class_id;
        out->hp = m[HP];
        out->max_hp = heroes[m[HERO]].hp;
        out->power = heroes[m[HERO]].power;
        out->charges = m[CHARGES];
        out->max_charges = heroes[m[HERO]].charges;
        out->guard = m[GUARD];
        memcpy(out->name, m+NAME, CRYSTAL_JOURNEY_NAME);
        if (out->hp < out->max_hp || out->charges < out->max_charges) view->rested = 0;
    }
    return CRYSTAL_OK;
}

/* A counter commits only with the change it numbers. */
static CrystalResult commit(CrystalJourneyV1 *journey, CrystalJourneyV1 *next,
                            uint32_t *event, uint32_t kind)
{
    uint8_t *tick = next->bytes+FIELD+24;
    if (read32(tick) == UINT32_MAX) return CRYSTAL_COUNTER_LIMIT;
    write32(tick, read32(tick)+1);
    *journey = *next;
    *event = kind;
    return CRYSTAL_OK;
}

static CrystalResult open_view(const CrystalJourneyV1 *journey, uint32_t *event,
                               CrystalJourneyViewV1 *view)
{
    if (!event) return CRYSTAL_INVALID_ARGUMENT;
    *event = FIELD_NONE;
    CrystalResult result = crystal_journey_view_v1(journey, view);
    return result ? result : view->field.contact ? CRYSTAL_BUSY : CRYSTAL_OK;
}

static int facing(const CrystalJourneyV1 *journey, const CrystalJourneyViewV1 *view,
                  const char *map, char want)
{
    CrystalFieldV1 field = field_of(journey->bytes);
    char token = '#';
    return (!map || !strcmp(view->field.map, map)) &&
           !crystal_field_ahead_v1(&field, &token) && token == want;
}

CrystalResult crystal_journey_step_v1(CrystalJourneyV1 *journey, uint32_t action,
                                      uint32_t direction, uint32_t *event)
{
    CrystalJourneyViewV1 view;
    if (!event) return CRYSTAL_INVALID_ARGUMENT;
    *event = FIELD_NONE;
    CrystalResult result = crystal_journey_view_v1(journey, &view);
    if (result) return result;
    CrystalFieldV1 field = field_of(journey->bytes);
    result = crystal_field_step_v1(&field, action, direction, event);
    if (!result) {
        memcpy(journey->bytes+FIELD, field.bytes, sizeof(field.bytes));
        return CRYSTAL_OK;
    }
    /* People and landmarks without a field rule still answer. Nothing else changes. */
    if (result == CRYSTAL_UNREACHABLE && action == FIELD_CONFIRM && !view.field.contact) {
        CrystalJourneyV1 next = *journey;
        if (facing(journey, &view, NULL, 'N')) return commit(journey, &next, event, JOURNEY_TALK);
        if (facing(journey, &view, NULL, 'L')) return commit(journey, &next, event, JOURNEY_LOOK);
    }
    return result;
}

CrystalResult crystal_journey_buy_v1(CrystalJourneyV1 *journey, uint32_t item, uint32_t *event)
{
    CrystalJourneyViewV1 view;
    CrystalResult result = open_view(journey, event, &view);
    if (result) return result;
    if (item != JOURNEY_GUARD && item != JOURNEY_TONIC) return CRYSTAL_ITEM_UNAVAILABLE;
    if (!facing(journey, &view, "shop", 'N')) return CRYSTAL_UNREACHABLE;
    uint32_t price = item == JOURNEY_GUARD ? JOURNEY_GUARD_PRICE : JOURNEY_TONIC_PRICE;
    if (view.coins < price) return CRYSTAL_INSUFFICIENT_FUNDS;
    CrystalJourneyV1 next = *journey;
    write32(next.bytes+COINS, view.coins-price);
    ++next.bytes[item == JOURNEY_GUARD ? GUARDS : TONICS];
    return commit(journey, &next, event, JOURNEY_BOUGHT);
}

CrystalResult crystal_journey_rest_v1(CrystalJourneyV1 *journey, uint32_t *event)
{
    CrystalJourneyViewV1 view;
    CrystalResult result = open_view(journey, event, &view);
    if (result) return result;
    if (!facing(journey, &view, "inn", 'N')) return CRYSTAL_UNREACHABLE;
    if (view.rested) return CRYSTAL_CLEARED;
    CrystalJourneyV1 next = *journey;
    write32(next.bytes+COINS, view.coins-view.rest_price);
    for (int i=0; i<4; ++i) {
        next.bytes[PARTY+i*MEMBER+HP] = (uint8_t)view.party[i].max_hp;
        next.bytes[PARTY+i*MEMBER+CHARGES] = (uint8_t)view.party[i].max_charges;
    }
    return commit(journey, &next, event, JOURNEY_RESTED);
}

CrystalResult crystal_journey_equip_v1(CrystalJourneyV1 *journey, uint32_t slot,
                                       uint32_t worn, uint32_t *event)
{
    CrystalJourneyViewV1 view;
    CrystalResult result = open_view(journey, event, &view);
    if (result) return result;
    if (slot > 3 || worn > 1) return CRYSTAL_INVALID_TARGET;
    if (view.party[slot].guard == worn) return worn ? CRYSTAL_ALREADY_OWNED : CRYSTAL_ITEM_UNAVAILABLE;
    if (worn && !view.guards) return CRYSTAL_ITEM_UNAVAILABLE;
    CrystalJourneyV1 next = *journey;
    next.bytes[PARTY+slot*MEMBER+GUARD] = (uint8_t)worn;
    next.bytes[GUARDS] = (uint8_t)(view.guards + (worn ? -1 : 1));
    return commit(journey, &next, event, worn ? JOURNEY_EQUIPPED : JOURNEY_REMOVED);
}

CrystalResult crystal_journey_restore_v1(CrystalJourneyV1 *journey, uint32_t profile,
                                         const uint8_t *bytes, uint32_t length, uint32_t *event)
{
    if (!journey || !bytes || !event) return CRYSTAL_INVALID_ARGUMENT;
    *event = FIELD_NONE;
    CrystalFieldV1 field;
    CrystalJourneyV1 next;
    if (length == CRYSTAL_FIELD_SIZE) {
        CrystalResult result = crystal_field_restore_v1(&field, profile, bytes, length);
        if (!result) result = fill(next.bytes, field.bytes, NULL, NULL);
        if (result) return result;
        *event = JOURNEY_UPGRADED;
    } else {
        if (length != CRYSTAL_JOURNEY_SIZE || memcmp(bytes, tag, 4)) return CRYSTAL_INCOMPATIBLE_CONTENT;
        if (memcmp(bytes+4, tag+4, 4)) return CRYSTAL_INCOMPATIBLE_SCHEMA;
        CrystalResult result = crystal_field_restore_v1(&field, profile, bytes+FIELD, CRYSTAL_FIELD_SIZE);
        if (result) return result;
        if (!valid(bytes)) return CRYSTAL_INVALID_SAVE;
        memcpy(next.bytes, bytes, length);
    }
    *journey = next;
    return CRYSTAL_OK;
}
