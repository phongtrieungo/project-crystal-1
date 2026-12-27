#include "crystal_field.h"
#include <stdlib.h>
#include <string.h>

typedef struct { uint8_t x, y; } Cell;
typedef struct { const char *key; int width, height; const char *tiles; } FieldMap;
typedef struct { uint8_t map; Cell door, landing; } End;
typedef struct { uint8_t mask; End ends[2]; } Portal;
#include "field_maps.inc"

enum { PROFILE=8, MAP=9, FLAGS=10, FACING=11, CONTACT=12, TRAIL=16, TICK=24 };
enum { PASS=1, PROWLER=2, LEFT=4, RIGHT=8, VICTORY=16, RESTORED=32 };
static const uint8_t tag[8] = {'F','L','D','1', 1,0,0,0};
static const int dx[] = {0,1,0,-1}, dy[] = {-1,0,1,0};
#define COUNT(a) (sizeof(a) / sizeof((a)[0]))

static Cell position(const uint8_t *s, int i)
{
    return (Cell){s[TRAIL+2*i], s[TRAIL+2*i+1]};
}

static int same(Cell a, Cell b) { return a.x == b.x && a.y == b.y; }

static char tile(const uint8_t *s, Cell p)
{
    const FieldMap *map = &maps[s[MAP]];
    if (p.x >= map->width || p.y >= map->height) return '#';
    return map->tiles[p.y * map->width + p.x];
}

static int walkable(const uint8_t *s, Cell p)
{
    char t = tile(s, p);
    return t == '.' || t == ',' || t == '=' ||
           (t == '!' && s[MAP] == MAP_WOOD && (s[FLAGS] & PROWLER));
}

static uint32_t tick(const uint8_t *s)
{
    uint32_t n = 0;
    for (int i=3; i>=0; --i) n = (n << 8) | s[TICK+i];
    return n;
}

static void arrive(uint8_t *s, int map, Cell p, int facing)
{
    s[MAP] = map;
    s[FACING] = facing;
    for (int i=0; i<4; ++i) {
        s[TRAIL+2*i] = p.x;
        s[TRAIL+2*i+1] = p.y;
    }
}

CrystalResult crystal_field_start_v1(CrystalFieldV1 *field, uint32_t profile)
{
    if (!field || (profile != CRYSTAL_CLASSIC_V1 && profile != CRYSTAL_ENHANCED_V1))
        return CRYSTAL_INVALID_ARGUMENT;
    memset(field, 0, sizeof(*field));
    memcpy(field->bytes, tag, sizeof(tag));
    field->bytes[PROFILE] = profile;
    arrive(field->bytes, MAP_FORD, start, 0);
    for (int i=1; i<4; ++i) field->bytes[TRAIL+2*i+1] += i;
    return CRYSTAL_OK;
}

static int valid(const uint8_t *s)
{
    if (memcmp(s, tag, sizeof(tag)) || s[PROFILE]<1 || s[PROFILE]>2 ||
        s[MAP]>=COUNT(maps) || s[FACING]>3 || s[CONTACT]>1 ||
        s[13] || s[14] || s[15] || s[28] || s[29] || s[30] || s[31]) return 0;
    unsigned f = s[FLAGS];
    if (f >= 64 || (f && !(f & PASS)) || ((f & ~3u) && !(f & PROWLER)) ||
        ((f & VICTORY) && (f & 12) != 12) || ((f & RESTORED) && !(f & VICTORY))) return 0;
    if ((s[MAP] >= MAP_WOOD && !(f & PASS)) ||
        (s[MAP] >= MAP_UPPER && !(f & PROWLER)) ||
        (s[MAP] == MAP_VAULT && (f & 12) != 12) ||
        (s[MAP] == MAP_ROAD && !(f & RESTORED))) return 0;
    for (int i=0; i<4; ++i) {
        Cell p = position(s,i);
        if (!walkable(s,p)) return 0;
        if (s[MAP] == MAP_WOOD && !(f & PROWLER)) {
            unsigned j = 0;
            while (j < COUNT(approach) && !same(approach[j],p)) ++j;
            if (j == COUNT(approach)) return 0;
        }
        if (i) {
            Cell prev = position(s,i-1);
            if (abs(p.x-prev.x) + abs(p.y-prev.y) > 1) return 0;
        }
    }
    return 1;
}

CrystalResult crystal_field_restore_v1(CrystalFieldV1 *field, uint32_t profile,
                                       const uint8_t *bytes, uint32_t length)
{
    if (!field || !bytes) return CRYSTAL_INVALID_ARGUMENT;
    if (length != CRYSTAL_FIELD_SIZE || memcmp(bytes, tag, 4)) return CRYSTAL_INCOMPATIBLE_CONTENT;
    if (memcmp(bytes+4, tag+4, 4)) return CRYSTAL_INCOMPATIBLE_SCHEMA;
    if (bytes[PROFILE] != profile) return CRYSTAL_INCOMPATIBLE_PROFILE;
    if (bytes[CONTACT] || !valid(bytes)) return CRYSTAL_INVALID_SAVE;
    memmove(field->bytes, bytes, length);
    return CRYSTAL_OK;
}

CrystalResult crystal_field_view_v1(const CrystalFieldV1 *field, CrystalFieldViewV1 *view)
{
    if (!field || !view || !valid(field->bytes)) return CRYSTAL_INVALID_ARGUMENT;
    const uint8_t *s = field->bytes;
    view->map = maps[s[MAP]].key;
    view->tick = tick(s);
    view->profile = s[PROFILE];
    view->flags = s[FLAGS];
    view->facing = s[FACING];
    view->contact = s[CONTACT];
    memcpy(view->trail, s+TRAIL, sizeof(view->trail));
    return CRYSTAL_OK;
}

CrystalResult crystal_field_ahead_v1(const CrystalFieldV1 *field, char *token)
{
    if (!field || !token || !valid(field->bytes)) return CRYSTAL_INVALID_ARGUMENT;
    const uint8_t *s = field->bytes;
    Cell p = position(s,0);
    *token = tile(s,(Cell){(uint8_t)(p.x+dx[s[FACING]]), (uint8_t)(p.y+dy[s[FACING]])});
    return CRYSTAL_OK;
}

static CrystalResult cross(uint8_t *s, Cell from, Cell target)
{
    for (unsigned i=0; i<COUNT(portals); ++i) {
        const Portal *p = &portals[i];
        for (int j=0; j<2; ++j) {
            End here = p->ends[j], next = p->ends[1-j];
            if (here.map != s[MAP] || !same(here.door,target) || !same(here.landing,from)) continue;
            if ((s[FLAGS] & p->mask) != p->mask)
                return p->mask == PASS ? CRYSTAL_PASS_REQUIRED : CRYSTAL_CROSSING_LOCKED;
            for (int d=0; d<4; ++d) {
                if (next.door.x+dx[d] == next.landing.x && next.door.y+dy[d] == next.landing.y) {
                    arrive(s, next.map, next.landing, d);
                    return CRYSTAL_OK;
                }
            }
        }
    }
    return CRYSTAL_UNREACHABLE;
}

CrystalResult crystal_field_step_v1(CrystalFieldV1 *field, uint32_t action,
                                    uint32_t direction, uint32_t *event)
{
    if (!field || !event || !valid(field->bytes)) return CRYSTAL_INVALID_ARGUMENT;
    uint8_t *s = field->bytes;
    *event = FIELD_NONE;
    if (direction > 3 || action > FIELD_RETREAT) return CRYSTAL_INVALID_COMMAND;
    if (tick(s) == UINT32_MAX) return CRYSTAL_COUNTER_LIMIT;
    Cell from = position(s,0);
    int d = action == FIELD_CONFIRM ? s[FACING] : (int)direction;
    Cell dest = {(uint8_t)(from.x+dx[d]), (uint8_t)(from.y+dy[d])};
    char t = tile(s,dest);
    if (s[CONTACT]) {
        if (action != FIELD_RETREAT) return CRYSTAL_BUSY;
        s[CONTACT] = 0;
        *event = FIELD_BACK;
    } else if (action == FIELD_FACE) {
        s[FACING] = d;
        *event = FIELD_TURN;
    } else if (action == FIELD_MOVE && walkable(s,dest)) {
        memmove(s+TRAIL+2,s+TRAIL,6);
        s[TRAIL] = dest.x;
        s[TRAIL+1] = dest.y;
        s[FACING] = d;
        *event = FIELD_WALK;
    } else if (t == '!' && ((action == FIELD_MOVE && s[MAP] == MAP_WOOD) ||
               (action == FIELD_CONFIRM && s[MAP] == MAP_VAULT && !(s[FLAGS] & VICTORY)))) {
        /* Hold the last safe tile until the encounter owner resolves combat. */
        s[CONTACT] = 1;
        s[FACING] = d;
        *event = FIELD_CONTACT;
    } else if (action == FIELD_MOVE) {
        return CRYSTAL_BLOCKED;
    } else if (action != FIELD_CONFIRM) {
        return CRYSTAL_INVALID_COMMAND;
    } else if (t == 'D') {
        CrystalResult result = cross(s,from,dest);
        if (result) return result;
        *event = FIELD_EXIT;
    } else if (t == 'N' && s[MAP] == MAP_HALL && !(s[FLAGS] & PASS)) {
        s[FLAGS] |= PASS;
        *event = FIELD_PASS;
    } else if (t == 'M' && (same(dest,mirror_left) || same(dest,mirror_right))) {
        int bit = same(dest,mirror_left) ? LEFT : RIGHT;
        if (s[FLAGS] & bit) return CRYSTAL_CLEARED;
        s[FLAGS] |= bit;
        *event = FIELD_ALIGN;
    } else {
        return CRYSTAL_UNREACHABLE;
    }
    uint32_t n = tick(s)+1;
    for (int i=0; i<4; ++i) s[TICK+i] = (uint8_t)(n >> (8*i));
    return CRYSTAL_OK;
}
