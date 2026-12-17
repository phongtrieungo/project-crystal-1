/* PH3-C01: exercise the public header without the adapter or expected rows. */
#include "crystal_core.h"

#include <stdio.h>
#include <string.h>

#ifdef __APPLE__
#include <arpa/inet.h>
#include <errno.h>
#include <sys/socket.h>
#include <unistd.h>
#endif

#define CHECK(expr) do { \
    if (!(expr)) { \
        fprintf(stderr, "passage client line %d: %s\n", __LINE__, #expr); \
        return 1; \
    } \
} while (0)

static int drain(CrystalCore *core, uint32_t tick, uint32_t first, uint32_t second)
{
    CrystalSemanticEvent events[2];
    uint32_t count;
    const uint32_t expected = second ? 2 : (first ? 1 : 0);
    CHECK(crystal_poll_semantic_events(core, NULL, 0, sizeof(*events), &count) ==
          (expected ? CRYSTAL_BUFFER_TOO_SMALL : CRYSTAL_OK));
    CHECK(count == expected);
    CHECK(crystal_poll_semantic_events(core, events, 2, sizeof(*events), &count) == CRYSTAL_OK);
    CHECK(count == expected);
    for (uint32_t i = 0; i < count; ++i) {
        CHECK(events[i].event.kind == (i ? second : first));
        CHECK(events[i].event.tick == tick && events[i].value == 0);
        CHECK(events[i].subject == (tick == 0 ? CRYSTAL_QUAY_V1 :
                                    tick == 1 ? 0 : CRYSTAL_SPIRE_V1));
    }
    CHECK(crystal_poll_semantic_events(core, NULL, 0, sizeof(*events), &count) == CRYSTAL_OK);
    CHECK(count == 0);
    return 0;
}

static int reject(CrystalCore *core, uint32_t kind, CrystalResult code)
{
    CrystalCommand cmd = {sizeof(cmd), kind};
    uint8_t before[CRYSTAL_WINDWARD_STATE_SIZE], after[CRYSTAL_WINDWARD_STATE_SIZE];
    CHECK(crystal_write_canonical_state(core, before, sizeof(before)) == CRYSTAL_OK);
    CHECK(crystal_dispatch(core, &cmd) == code);
    CHECK(crystal_step(core) == CRYSTAL_NO_COMMAND);
    CHECK(drain(core, 0, 0, 0) == 0);
    CHECK(crystal_write_canonical_state(core, after, sizeof(after)) == CRYSTAL_OK);
    CHECK(memcmp(before, after, sizeof(before)) == 0);
    return 0;
}

int main(int argc, char **argv)
{
#ifdef __APPLE__
    if (argc == 2 && strcmp(argv[1], "--offline") == 0) {
        struct sockaddr_in local = {0};
        local.sin_family = AF_INET;
        local.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        int fd = socket(AF_INET, SOCK_STREAM, 0);
        CHECK(fd == -1 || bind(fd, (const struct sockaddr *)&local, sizeof(local)) == -1);
        CHECK(errno == EPERM || errno == EACCES);
        if (fd >= 0) close(fd);
        puts("native socket control denied");
    }
#else
    (void)argc;
    (void)argv;
#endif
    CrystalConfig config = {sizeof(config), CRYSTAL_ABI_VERSION, CRYSTAL_WINDWARD_V1,
                            CRYSTAL_CLASSIC_V1, 7};
    CrystalCore *core = NULL;
    CrystalWindwardSnapshot world;
    CrystalPartySnapshot party;
    CrystalCommand claim = {sizeof(claim), CRYSTAL_CLAIM_SKIFF};
    CrystalCommand sail = {sizeof(sail), CRYSTAL_SAIL};
    uint8_t state[CRYSTAL_WINDWARD_STATE_SIZE];
    CHECK(sizeof(world) == CRYSTAL_WINDWARD_SNAPSHOT_SIZE);
    CHECK(crystal_create(&config, &core) == CRYSTAL_OK);
    CHECK(crystal_dispatch(core, &claim) == CRYSTAL_BUSY);
    CHECK(drain(core, 0, CRYSTAL_ARRIVED, 0) == 0);
    CHECK(crystal_get_party(core, &party, sizeof(party)) == CRYSTAL_OK);
    CHECK(party.count == 4 && party.place == CRYSTAL_QUAY_V1 && party.profile == CRYSTAL_CLASSIC_V1);
    CHECK(!party.coins && !party.tonics && !party.rng_draws);
    const char *names[] = {"Ira", "Neri", "Toma", "Vale"};
    for (uint32_t i = 0; i < party.count; ++i) {
        CHECK(strcmp(party.members[i].choice.name, names[i]) == 0);
        CHECK(party.members[i].choice.class_id == i + 1);
    }
    CHECK(crystal_get_windward(core, &world, sizeof(world) - 1) == CRYSTAL_INVALID_ARGUMENT);
    CHECK(crystal_get_windward(core, &world, sizeof(world)) == CRYSTAL_OK);
    CHECK(!world.skiff && world.rods_in_bag == 1 && !world.seal && !world.ended);
    CHECK(reject(core, CRYSTAL_EAST, CRYSTAL_INVALID_COMMAND) == 0);
    CHECK(reject(core, CRYSTAL_OPEN_GATE, CRYSTAL_UNREACHABLE) == 0);
    CHECK(reject(core, CRYSTAL_SAIL, CRYSTAL_SKIFF_REQUIRED) == 0);
    CHECK(crystal_dispatch(core, &claim) == CRYSTAL_OK);
    CHECK(crystal_dispatch(core, &sail) == CRYSTAL_BUSY);
    CHECK(crystal_write_canonical_state(core, state, sizeof(state)) == CRYSTAL_BUSY);
    CHECK(crystal_step(core) == CRYSTAL_OK);
    CHECK(drain(core, 1, CRYSTAL_SKIFF_ACQUIRED, 0) == 0);
    CHECK(reject(core, CRYSTAL_CLAIM_SKIFF, CRYSTAL_ALREADY_OWNED) == 0);
    CHECK(crystal_dispatch(core, &sail) == CRYSTAL_OK);
    CHECK(crystal_step(core) == CRYSTAL_OK);
    CHECK(drain(core, 2, CRYSTAL_SAILED, CRYSTAL_ARRIVED) == 0);
    CHECK(reject(core, CRYSTAL_OPEN_GATE, CRYSTAL_SEAL_REQUIRED) == 0);
    CHECK(reject(core, CRYSTAL_SAIL, CRYSTAL_UNREACHABLE) == 0);
    CHECK(crystal_get_party(core, &party, sizeof(party)) == CRYSTAL_OK);
    CHECK(party.place == CRYSTAL_SPIRE_V1 && party.rng_draws == 0);
    CHECK(crystal_get_windward(core, &world, sizeof(world)) == CRYSTAL_OK && world.skiff);
    crystal_destroy(core);

    config.fixture = CRYSTAL_LANTERN_FORD_V1;
    CHECK(crystal_create(&config, &core) == CRYSTAL_OK);
    CHECK(crystal_dispatch(core, &sail) == CRYSTAL_INVALID_COMMAND);
    CHECK(crystal_get_windward(core, &world, sizeof(world)) == CRYSTAL_UNSUPPORTED_FIXTURE);
    CHECK(crystal_write_canonical_state(core, state, sizeof(state)) == CRYSTAL_INVALID_ARGUMENT);
    crystal_destroy(core);
    puts("PH3-C01 public passage client passed");
    return 0;
}
