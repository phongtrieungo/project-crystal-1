/* Chapter 01 desktop transport. Commands and field rules use the same public ABI as native tests. */
#include "crystal_field.h"
#include <errno.h>
#include <netinet/in.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static CrystalFieldV1 game;
static char reply[512];

void crystal_frontend_destroy(void) { memset(&game, 0, sizeof(game)); }

static const char *snapshot(CrystalFieldV1 *state, CrystalResult status, unsigned event)
{
    CrystalFieldViewV1 v;
    if (crystal_field_view_v1(state, &v)) return "{\"error\":\"invalid session\"}";
    char hex[CRYSTAL_FIELD_SIZE*2+1];
    for (unsigned i=0; i<sizeof(state->bytes); ++i) snprintf(hex+2*i, 3, "%02x", state->bytes[i]);
    snprintf(reply, sizeof(reply),
        "{\"status\":%d,\"event\":%u,\"tick\":%u,\"profile\":%u,\"map\":\"%s\","
        "\"flags\":%u,\"facing\":%u,\"contact\":%u,\"bytes\":\"%s\","
        "\"trail\":[[%u,%u],[%u,%u],[%u,%u],[%u,%u]]}",
        status,event,v.tick,v.profile,v.map,v.flags,v.facing,v.contact,hex,
        v.trail[0][0],v.trail[0][1],v.trail[1][0],v.trail[1][1],
        v.trail[2][0],v.trail[2][1],v.trail[3][0],v.trail[3][1]);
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
    unsigned profile, action, dir;
    char extra;
    uint32_t event = 0;
    CrystalResult status = CRYSTAL_INVALID_COMMAND;
    if (sscanf(line,"start %u%c",&profile,&extra) == 1) {
        status = crystal_field_start_v1(&game,profile);
    } else if (sscanf(line,"step %u %u%c",&action,&dir,&extra) == 2) {
        status = crystal_field_step_v1(&game,action,dir,&event);
    } else if (!strncmp(line,"load ",5) || !strncmp(line,"test ",5)) {
        uint8_t data[CRYSTAL_FIELD_SIZE];
        char hex[2*CRYSTAL_FIELD_SIZE+1];
        if (sscanf(line+5,"%u %64[0-9a-f]%c",&profile,hex,&extra)==2 && strlen(hex)==sizeof(hex)-1) {
            for (unsigned i=0; i<sizeof(data); ++i) sscanf(hex+2*i,"%2hhx",&data[i]);
            CrystalFieldV1 candidate;
            status = crystal_field_restore_v1(&candidate,profile,data,sizeof(data));
            if (!status && line[0]=='l') game = candidate;
        } else status = CRYSTAL_INVALID_SAVE;
    }
    return snapshot(&game,status,event);
}
