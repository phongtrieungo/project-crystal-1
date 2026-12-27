/* Chapter 01 desktop transport. Every rule stays behind the public journey ABI. */
#include "crystal_journey.h"
#include <errno.h>
#include <netinet/in.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static CrystalJourneyV1 game;
static char reply[2048];

void crystal_frontend_destroy(void) { memset(&game, 0, sizeof(game)); }

static void hex(char *out, const uint8_t *data, unsigned size)
{
    for (unsigned i=0; i<size; ++i) snprintf(out+2*i, 3, "%02x", data[i]);
}

static int unhex(const char *text, uint8_t *out, unsigned size)
{
    for (unsigned i=0; i<size; ++i) {
        unsigned value;
        if (strspn(text+2*i, "0123456789abcdef") < 2 || sscanf(text+2*i, "%2x", &value) != 1) return 0;
        out[i] = (uint8_t)value;
    }
    return 1;
}

static const char *snapshot(CrystalResult status, unsigned event)
{
    CrystalJourneyViewV1 v;
    if (crystal_journey_view_v1(&game, &v)) return "{\"error\":\"invalid session\"}";
    char all[CRYSTAL_JOURNEY_SIZE*2+1], field[CRYSTAL_FIELD_SIZE*2+1];
    hex(all, game.bytes, CRYSTAL_JOURNEY_SIZE);
    hex(field, game.bytes+8, CRYSTAL_FIELD_SIZE);
    const CrystalFieldViewV1 *f = &v.field;
    int n = snprintf(reply, sizeof(reply),
        "{\"status\":%d,\"event\":%u,\"tick\":%u,\"profile\":%u,\"map\":\"%s\","
        "\"flags\":%u,\"facing\":%u,\"contact\":%u,\"bytes\":\"%s\",\"field\":\"%s\","
        "\"trail\":[[%u,%u],[%u,%u],[%u,%u],[%u,%u]],\"coins\":%u,\"tonics\":%u,"
        "\"guards\":%u,\"rest_price\":%u,\"rested\":%u,\"party\":[",
        status,event,f->tick,f->profile,f->map,f->flags,f->facing,f->contact,all,field,
        f->trail[0][0],f->trail[0][1],f->trail[1][0],f->trail[1][1],
        f->trail[2][0],f->trail[2][1],f->trail[3][0],f->trail[3][1],
        v.coins,v.tonics,v.guards,v.rest_price,v.rested);
    for (int i=0; i<4; ++i) {
        const CrystalJourneyMemberV1 *m = &v.party[i];
        n += snprintf(reply+n, sizeof(reply)-(size_t)n,
            "%s{\"hero\":%u,\"class\":%u,\"hp\":%u,\"max_hp\":%u,\"power\":%u,"
            "\"charges\":%u,\"max_charges\":%u,\"guard\":%u,\"name\":\"%s\"}", i ? "," : "",
            m->hero,m->class_id,m->hp,m->max_hp,m->power,m->charges,m->max_charges,m->guard,m->name);
    }
    snprintf(reply+n, sizeof(reply)-(size_t)n, "]}");
    return reply;
}

const char *crystal_frontend_dispatch_line(const char *line)
{
    if (!strcmp(line,"offline")) {
        int fd = socket(AF_INET, SOCK_STREAM, 0);
        struct sockaddr_in addr = {.sin_family=AF_INET, .sin_addr.s_addr=htonl(INADDR_LOOPBACK)};
        int denied = (fd < 0 || bind(fd,(struct sockaddr *)&addr,sizeof(addr)) < 0)
                     && (errno == EPERM || errno == EACCES);
        if (fd >= 0) close(fd);
        return denied ? "{\"denied\":true}" : "{\"denied\":false}";
    }
    unsigned a, b;
    char extra, order[5], text[CRYSTAL_JOURNEY_SIZE*2+2];
    uint32_t event = 0;
    CrystalResult status = CRYSTAL_INVALID_COMMAND;
    if (sscanf(line,"start %u%c",&a,&extra) == 1) {
        status = crystal_journey_start_v1(&game,a,NULL,NULL);
    } else if (sscanf(line,"begin %u %4[0-3] %192[0-9a-f]%c",&a,order,text,&extra) == 3) {
        uint8_t heroes[4], raw[4*CRYSTAL_JOURNEY_NAME];
        char names[4][CRYSTAL_JOURNEY_NAME];
        status = CRYSTAL_INVALID_PARTY_MEMBER;
        if (strlen(order)==4 && strlen(text)==2*sizeof(raw) && unhex(text,raw,sizeof(raw))) {
            for (int i=0; i<4; ++i) heroes[i] = (uint8_t)(order[i]-'0');
            memcpy(names,raw,sizeof(raw));
            status = crystal_journey_start_v1(&game,a,heroes,(const char (*)[CRYSTAL_JOURNEY_NAME])names);
        }
    } else if (sscanf(line,"step %u %u%c",&a,&b,&extra) == 2) {
        status = crystal_journey_step_v1(&game,a,b,&event);
    } else if (sscanf(line,"buy %u%c",&a,&extra) == 1) {
        status = crystal_journey_buy_v1(&game,a,&event);
    } else if (!strcmp(line,"rest")) {
        status = crystal_journey_rest_v1(&game,&event);
    } else if (sscanf(line,"equip %u %u%c",&a,&b,&extra) == 2) {
        status = crystal_journey_equip_v1(&game,a,b,&event);
    } else if (!strncmp(line,"load ",5) || !strncmp(line,"test ",5)) {
        uint8_t data[CRYSTAL_JOURNEY_SIZE];
        status = CRYSTAL_INVALID_SAVE;
        if (sscanf(line+5,"%u %321[0-9a-f]%c",&a,text,&extra)==2) {
            size_t size = strlen(text)/2;
            if (strlen(text)%2==0 && size<=sizeof(data) && unhex(text,data,(unsigned)size)) {
                CrystalJourneyV1 candidate;
                status = crystal_journey_restore_v1(&candidate,a,data,(uint32_t)size,&event);
                if (!status && line[0]=='l') game = candidate;
            }
        }
    }
    return snapshot(status,event);
}
