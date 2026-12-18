/* One local Tideway session. The public ABI resolves all commands and validates restores. */
#include "crystal_core.h"
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <unistd.h>

static CrystalCore *session;
static char reply[2048];

void crystal_frontend_destroy(void)
{
    crystal_destroy(session);
    session = NULL;
}

static const char *snapshot(CrystalResult status)
{
    CrystalPartySnapshot party;
    CrystalRegionSnapshot region;
    CrystalBattleTargetsSnapshot battle;
    CrystalWindwardSnapshot inventory;
    CrystalSemanticEvent events[CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK];
    uint32_t count, extra;
    if (crystal_poll_semantic_events(session, events, CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK,
                                     sizeof(*events), &count) ||
        crystal_poll_semantic_events(session, NULL, 0, sizeof(*events), &extra) || extra ||
        crystal_get_party(session, &party, sizeof(party)) ||
        crystal_get_region(session, &region, sizeof(region)) ||
        crystal_get_battle_targets(session, &battle, sizeof(battle)) ||
        crystal_get_windward(session, &inventory, sizeof(inventory)))
        return "{\"error\":\"snapshot\"}";
    uint8_t bytes[CRYSTAL_REGION_BATTLE_SIZE];
    uint32_t length = battle.target_count ? sizeof(bytes) : CRYSTAL_TIDEWAY_STATE_SIZE;
    if (crystal_write_canonical_state(session, bytes, length))
        return "{\"error\":\"canonical\"}";
    char hex[2 * sizeof(bytes) + 1];
    for (uint32_t i = 0; i < length; ++i) snprintf(hex + 2*i, 3, "%02x", bytes[i]);
    int pos = snprintf(reply, sizeof(reply),
        "{\"status\":%d,\"place\":%u,\"flags\":%u,\"coins\":%u,\"class_id\":%u,"
        "\"charge\":%u,\"rod\":%u,\"ended\":%u,\"battle\":%u,\"actor\":%u,"
        "\"hp\":[%u,%u],\"bytes\":\"%s\",\"events\":[",
        status, party.place, region.flags, party.coins, party.members[1].choice.class_id,
        party.members[1].charges, inventory.rods_in_bag, inventory.ended, battle.target_count,
        battle.active_slot, battle.targets[0].hp, battle.targets[1].hp, hex);
    for (uint32_t i = 0; i < count; ++i) {
        CrystalSemanticEvent e = events[i];
        pos += snprintf(reply + pos, sizeof(reply) - pos, "%s[%u,%u,%u,%u]",
                        i ? "," : "", e.event.kind, e.event.tick, e.subject, e.value);
    }
    snprintf(reply + pos, sizeof(reply) - pos, "]}");
    return reply;
}

const char *crystal_frontend_dispatch_line(const char *line)
{
    unsigned profile, kind, arg;
    if (!strcmp(line, "socket_test")) {
        int fd = socket(AF_INET, SOCK_STREAM, 0);
        struct sockaddr_in local = {.sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK)};
        int failed = fd < 0 || bind(fd, (const struct sockaddr *)&local, sizeof(local)) < 0;
        int denied = failed && (errno == EPERM || errno == EACCES);
        if (fd >= 0) close(fd);
        return denied ? "{\"denied\":true}" : "{\"denied\":false}";
    }
    if (sscanf(line, "start %u", &profile) == 1) {
        CrystalConfig cfg = {sizeof(cfg), CRYSTAL_ABI_VERSION, CRYSTAL_TIDEWAY_V1, profile, 7};
        CrystalCore *fresh = NULL;
        if (crystal_create(&cfg, &fresh)) return "{\"error\":\"start\"}";
        crystal_frontend_destroy();
        session = fresh;
        return snapshot(CRYSTAL_OK);
    }
    CrystalResult result;
    int offset = 0;
    if (sscanf(line, "resume %u %n", &profile, &offset) == 1 && offset) {
        uint8_t data[CRYSTAL_TIDEWAY_STATE_SIZE];
        if (strlen(line + offset) != 2 * sizeof(data) ||
            strspn(line + offset, "0123456789abcdef") != 2 * sizeof(data))
            return "{\"status\":10}";
        for (size_t i = 0; i < sizeof(data); ++i)
            sscanf(line + offset + i*2, "%2hhx", &data[i]);
        CrystalConfig cfg = {sizeof(cfg), CRYSTAL_ABI_VERSION, CRYSTAL_TIDEWAY_V1, profile, 7};
        CrystalCore *fresh = NULL;
        CrystalSemanticEvent arrival;
        uint32_t count;
        result = crystal_create(&cfg, &fresh);
        if (!result) result = crystal_poll_semantic_events(fresh, &arrival, 1, sizeof(arrival), &count);
        if (!result) result = crystal_restore_checkpoint(fresh, data, sizeof(data));
        if (result) {
            crystal_destroy(fresh);
            snprintf(reply, sizeof(reply), "{\"status\":%d}", result);
            return reply;
        }
        crystal_frontend_destroy();
        session = fresh;
        return snapshot(CRYSTAL_OK);
    }
    if (!session) return "{\"error\":\"no session\"}";
    if (sscanf(line, "travel %u %u", &kind, &arg) == 2) {
        result = crystal_dispatch_travel(session, kind, arg);
    } else if (sscanf(line, "battle %u %u", &kind, &arg) == 2) {
        CrystalBattleTargetsSnapshot battle;
        if (crystal_get_battle_targets(session, &battle, sizeof(battle))) return "{\"error\":\"turn\"}";
        CrystalBattleCommand cmd = {sizeof(cmd), kind, battle.active_slot, arg};
        result = crystal_dispatch_battle(session, &cmd);
    } else if (sscanf(line, "action %u", &kind) == 1) {
        CrystalCommand cmd = {sizeof(cmd), kind};
        result = crystal_dispatch(session, &cmd);
    } else return snapshot(CRYSTAL_INVALID_COMMAND);
    if (!result) result = crystal_step(session);
    return snapshot(result);
}
