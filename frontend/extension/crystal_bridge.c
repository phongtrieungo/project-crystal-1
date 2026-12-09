/* Thin C99 transport between the Godot GDExtension and the public Crystal C ABI.
   All game rules, collision, turns, RNG and state live in core/src/crystal_core.c. */
#include "crystal_core.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static CrystalCore *g_core = NULL;
static char g_reply[2048];

static int append_escaped(char *dst, size_t cap, int pos, const char *text)
{
    if (pos < 0 || (size_t)pos >= cap) {
        return pos;
    }
    pos += snprintf(dst + pos, cap - (size_t)pos, "\"");
    for (const unsigned char *p = (const unsigned char *)text; *p != '\0'; ++p) {
        if ((size_t)pos + 4 >= cap) {
            break;
        }
        if (*p == '"' || *p == '\\') {
            pos += snprintf(dst + pos, cap - (size_t)pos, "\\%c", (char)*p);
        } else if (*p >= 0x20) {
            dst[pos++] = (char)*p;
            dst[pos] = '\0';
        }
    }
    if ((size_t)pos + 1 < cap) {
        pos += snprintf(dst + pos, cap - (size_t)pos, "\"");
    }
    return pos;
}

static const char *format_reply(CrystalResult status, const CrystalSemanticEvent *events, uint32_t event_count)
{
    if (g_core == NULL) {
        snprintf(g_reply, sizeof(g_reply), "{\"status\":%d,\"error\":\"core_not_loaded\"}", status);
        return g_reply;
    }
    CrystalSnapshot snap;
    CrystalPartySnapshot party;
    CrystalTownSnapshot town;
    CrystalBattleSnapshot battle;
    CrystalQuestSnapshot quest;
    if (crystal_get_snapshot(g_core, &snap, sizeof(snap)) != CRYSTAL_OK ||
        crystal_get_party(g_core, &party, sizeof(party)) != CRYSTAL_OK ||
        crystal_get_town(g_core, &town, sizeof(town)) != CRYSTAL_OK ||
        crystal_get_battle(g_core, &battle, sizeof(battle)) != CRYSTAL_OK ||
        crystal_get_quest(g_core, &quest, sizeof(quest)) != CRYSTAL_OK) {
        snprintf(g_reply, sizeof(g_reply), "{\"status\":%d,\"error\":\"snapshot_unavailable\"}", status);
        return g_reply;
    }

    int pos = 0;
    const size_t cap = sizeof(g_reply);
    pos += snprintf(g_reply + pos, cap - (size_t)pos,
        "{\"status\":%d,\"tick\":%u,\"place\":%u,\"rng\":%u,\"profile\":%u,"
        "\"coins\":%u,\"tonics\":%u,\"party\":[",
        status, snap.tick, party.place, party.rng_draws, party.profile,
        party.coins, party.tonics);
    for (uint32_t i = 0; i < party.count && i < CRYSTAL_PARTY_CAPACITY; ++i) {
        const CrystalPartyMember *m = &party.members[i];
        pos += snprintf(g_reply + pos, cap - (size_t)pos, "%s[", i ? "," : "");
        pos = append_escaped(g_reply, cap, pos, m->choice.name);
        pos += snprintf(g_reply + pos, cap - (size_t)pos, ",%u,%u,%u,%u]",
            m->choice.class_id, m->hp, m->power, m->charges);
    }
    pos += snprintf(g_reply + pos, cap - (size_t)pos,
        "],\"town\":{\"shop_open\":%u,\"reed_blades\":%u,\"iron_lanterns\":%u,\"equipment\":[%u,%u,%u,%u]},"
        "\"battle\":{\"active_slot\":%u,\"target\":%u,\"target_hp\":%u,\"retreat_place\":%u},"
        "\"quest\":{\"guardian_defeated\":%u,\"crossing_open\":%u,\"quest_rewarded\":%u,\"crossed\":%u},"
        "\"events\":[",
        town.shop_open, town.reed_blades, town.iron_lanterns,
        town.equipment[0], town.equipment[1], town.equipment[2], town.equipment[3],
        battle.active_slot, battle.target, battle.target_hp, battle.retreat_place,
        quest.guardian_defeated, quest.crossing_open, quest.quest_rewarded, quest.crossed);
    for (uint32_t i = 0; i < event_count; ++i) {
        pos += snprintf(g_reply + pos, cap - (size_t)pos, "%s[%u,%u,%u]",
            i ? "," : "", events[i].event.kind, events[i].subject, events[i].value);
    }
    snprintf(g_reply + pos, cap - (size_t)pos, "]}");
    return g_reply;
}

static CrystalResult step_and_poll(CrystalSemanticEvent *events, uint32_t *count)
{
    *count = 0;
    CrystalResult status = crystal_step(g_core);
    if (status != CRYSTAL_OK) {
        return status;
    }
    return crystal_poll_semantic_events(
        g_core, events, CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK, sizeof(events[0]), count);
}

static const char *handle_create_party(const char *spec)
{
    if (g_core == NULL) {
        return "{\"status\":1,\"error\":\"core_not_loaded\"}";
    }
    CrystalPartySubmission sub;
    memset(&sub, 0, sizeof(sub));
    sub.size = CRYSTAL_PARTY_SUBMISSION_SIZE;

    const char *cursor = spec;
    uint32_t count = 0;
    while (*cursor != '\0') {
        while (*cursor == ' ' || *cursor == ',') {
            ++cursor;
        }
        if (*cursor == '\0') {
            break;
        }
        const char *colon = strchr(cursor, ':');
        if (colon == NULL) {
            return "{\"status\":15,\"error\":\"bad_party_spec\"}";
        }
        size_t name_len = (size_t)(colon - cursor);
        char *end = NULL;
        unsigned long class_id = strtoul(colon + 1, &end, 10);
        if (end == colon + 1) {
            return "{\"status\":15,\"error\":\"bad_class_id\"}";
        }
        if (count < CRYSTAL_PARTY_CAPACITY) {
            sub.members[count].class_id = (uint32_t)class_id;
            if (name_len > 0 && name_len < CRYSTAL_PARTY_NAME_SIZE) {
                memcpy(sub.members[count].name, cursor, name_len);
                sub.members[count].name[name_len] = '\0';
            }
        }
        ++count;
        cursor = end;
    }
    sub.count = count;

    CrystalSemanticEvent events[CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK];
    uint32_t event_count = 0;
    CrystalResult status = crystal_dispatch_party(g_core, &sub);
    if (status == CRYSTAL_OK) {
        status = step_and_poll(events, &event_count);
    }
    return format_reply(status, events, event_count);
}

const char *crystal_frontend_dispatch_line(const char *line)
{
    if (line == NULL) {
        return "{\"status\":1,\"error\":\"null_line\"}";
    }
    char op[32];
    int consumed = 0;
    if (sscanf(line, "%31s%n", op, &consumed) != 1) {
        return "{\"status\":1,\"error\":\"empty_line\"}";
    }
    const char *rest = line + consumed;
    while (*rest == ' ') {
        ++rest;
    }

    CrystalSemanticEvent events[CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK];
    uint32_t event_count = 0;

    if (strcmp(op, "reset") == 0) {
        unsigned int seed = 7;
        unsigned int profile = CRYSTAL_CLASSIC_V1;
        if (sscanf(rest, "%u %u", &seed, &profile) < 1) {
            return "{\"status\":1,\"error\":\"bad_reset\"}";
        }
        crystal_destroy(g_core);
        g_core = NULL;
        const CrystalConfig cfg = {
            CRYSTAL_CONFIG_SIZE, CRYSTAL_ABI_VERSION, CRYSTAL_LANTERN_FORD_V1, profile, seed
        };
        CrystalResult status = crystal_create(&cfg, &g_core);
        return format_reply(status, events, 0);
    }
    if (strcmp(op, "inspect") == 0) {
        return format_reply(CRYSTAL_OK, events, 0);
    }
    if (strcmp(op, "create_party") == 0) {
        return handle_create_party(rest);
    }
    if (g_core == NULL) {
        return "{\"status\":1,\"error\":\"core_not_loaded\"}";
    }
    if (strcmp(op, "move") == 0 || strcmp(op, "interact") == 0 ||
        strcmp(op, "buy") == 0 || strcmp(op, "equip") == 0) {
        unsigned int subject = 0;
        unsigned int value = 0;
        uint32_t kind = CRYSTAL_TOWN_MOVE;
        if (strcmp(op, "move") == 0) {
            kind = CRYSTAL_TOWN_MOVE;
            sscanf(rest, "%u", &subject);
        } else if (strcmp(op, "interact") == 0) {
            kind = CRYSTAL_TOWN_INTERACT;
            sscanf(rest, "%u", &subject);
        } else if (strcmp(op, "buy") == 0) {
            kind = CRYSTAL_TOWN_BUY;
            sscanf(rest, "%u", &subject);
        } else {
            kind = CRYSTAL_TOWN_EQUIP;
            sscanf(rest, "%u %u", &subject, &value);
        }
        const CrystalTownCommand cmd = {CRYSTAL_TOWN_COMMAND_SIZE, kind, subject, value};
        CrystalResult status = crystal_dispatch_town(g_core, &cmd);
        if (status == CRYSTAL_OK) {
            status = step_and_poll(events, &event_count);
        }
        return format_reply(status, events, event_count);
    }
    if (strcmp(op, "battle") == 0) {
        unsigned int kind = 0;
        unsigned int actor = 0;
        unsigned int target = 0;
        if (sscanf(rest, "%u %u %u", &kind, &actor, &target) < 2) {
            return "{\"status\":1,\"error\":\"bad_battle\"}";
        }
        const CrystalBattleCommand cmd = {CRYSTAL_BATTLE_COMMAND_SIZE, kind, actor, target};
        CrystalResult status = crystal_dispatch_battle(g_core, &cmd);
        if (status == CRYSTAL_OK) {
            status = step_and_poll(events, &event_count);
        }
        return format_reply(status, events, event_count);
    }
    return "{\"status\":5,\"error\":\"unknown_op\"}";
}

void crystal_frontend_destroy(void)
{
    crystal_destroy(g_core);
    g_core = NULL;
}
