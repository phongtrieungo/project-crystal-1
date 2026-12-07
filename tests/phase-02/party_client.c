#include "crystal_core.h"

#include <stdio.h>
#include <string.h>

#define CHECK(expr) do { \
    if (!(expr)) { \
        fprintf(stderr, "party client line %d: %s\n", __LINE__, #expr); \
        return 1; \
    } \
} while (0)

int main(void)
{
    CrystalConfig config = {
        CRYSTAL_CONFIG_SIZE, CRYSTAL_ABI_VERSION, CRYSTAL_LANTERN_FORD_V1, CRYSTAL_CLASSIC_V1, 7
    };
    CrystalCore *core = NULL;
    CHECK(sizeof(CrystalPartySubmission) == CRYSTAL_PARTY_SUBMISSION_SIZE);
    CHECK(sizeof(CrystalPartySnapshot) == CRYSTAL_PARTY_SNAPSHOT_SIZE);
    CHECK(crystal_create(&config, &core) == CRYSTAL_OK);

    uint8_t empty[CRYSTAL_PARTY_STATE_SIZE];
    uint8_t current[CRYSTAL_PARTY_STATE_SIZE];
    CHECK(crystal_write_canonical_state(core, empty, sizeof(empty)) == CRYSTAL_OK);

    CrystalPartySubmission submission = {
        CRYSTAL_PARTY_SUBMISSION_SIZE, 4,
        {{CRYSTAL_MEDIC_V1, "Gaia"}, {CRYSTAL_SKIFFHAND_V1, "S\xc3\xb8l"},
         {CRYSTAL_LANTERNIST_V1, "Uma"}, {CRYSTAL_SPARK_V1, "\xc0\x80"}}
    };
    CHECK(crystal_dispatch_party(core, &submission) == CRYSTAL_INVALID_PARTY_MEMBER);
    CHECK(crystal_step(core) == CRYSTAL_NO_COMMAND);
    CHECK(crystal_write_canonical_state(core, current, sizeof(current)) == CRYSTAL_OK);
    CHECK(memcmp(current, empty, sizeof(current)) == 0);

    strcpy(submission.members[3].name, "Fin");
    CHECK(crystal_dispatch_party(core, &submission) == CRYSTAL_OK);
    CHECK(crystal_write_canonical_state(core, current, sizeof(current)) == CRYSTAL_BUSY);
    strcpy(submission.members[3].name, "Edited after submission");
    CHECK(crystal_step(core) == CRYSTAL_OK);
    CHECK(crystal_write_canonical_state(core, current, sizeof(current)) == CRYSTAL_BUSY);
    CrystalEvent event;
    uint32_t count;
    CHECK(crystal_poll_events(core, &event, 1, sizeof(event), &count) == CRYSTAL_OK);
    CHECK(count == 1 && event.kind == CRYSTAL_PARTY_CREATED && event.tick == 1);
    CHECK(crystal_poll_events(core, NULL, 0, sizeof(event), &count) == CRYSTAL_OK && count == 0);
    CHECK(crystal_dispatch_party(core, &submission) == CRYSTAL_INVALID_COMMAND);

    CrystalPartySnapshot party;
    CHECK(crystal_get_party(core, &party, sizeof(party)) == CRYSTAL_OK);
    CHECK(party.count == 4 && party.coins == 10 && party.tonics == 1 && party.rng_draws == 0);
    CHECK(strcmp(party.members[1].choice.name, "S\xc3\xb8l") == 0 && party.members[1].hp == 11);
    CHECK(party.members[2].hp == 7 && party.members[2].charges == 2);
    CHECK(strcmp(party.members[3].choice.name, "Fin") == 0);

    uint8_t saved[CRYSTAL_PARTY_STATE_SIZE];
    CHECK(crystal_write_canonical_state(core, saved, sizeof(saved)) == CRYSTAL_OK);
    crystal_destroy(core);
    config.seed = 0;
    CHECK(crystal_create(&config, &core) == CRYSTAL_OK);
    CHECK(crystal_restore_checkpoint(core, saved, sizeof(saved)) == CRYSTAL_OK);
    CHECK(crystal_write_canonical_state(core, current, sizeof(current)) == CRYSTAL_OK);
    CHECK(memcmp(current, saved, sizeof(saved)) == 0);

    current[72] = 0; /* First member class ID. */
    CHECK(crystal_restore_checkpoint(core, current, sizeof(current)) == CRYSTAL_INVALID_SAVE);
    CHECK(crystal_restore_checkpoint(core, saved, sizeof(saved) - 1) == CRYSTAL_INVALID_SAVE);
    const uint8_t corridor_v1[CRYSTAL_CANONICAL_STATE_SIZE] = {
        1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0,
        0, 0, 0, 0, 1, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0
    };
    CHECK(crystal_restore_checkpoint(core, corridor_v1, sizeof(corridor_v1)) == CRYSTAL_INCOMPATIBLE_CONTENT);
    CHECK(crystal_write_canonical_state(core, current, sizeof(current)) == CRYSTAL_OK);
    CHECK(memcmp(current, saved, sizeof(saved)) == 0);
    crystal_destroy(core);

    config.fixture = CRYSTAL_CORRIDOR_V1;
    CHECK(crystal_create(&config, &core) == CRYSTAL_OK);
    CHECK(crystal_restore_checkpoint(core, corridor_v1, sizeof(corridor_v1)) == CRYSTAL_OK);
    CHECK(crystal_restore_checkpoint(core, saved, sizeof(saved)) == CRYSTAL_INCOMPATIBLE_CONTENT);
    uint8_t corridor_roundtrip[CRYSTAL_CANONICAL_STATE_SIZE];
    CHECK(crystal_write_canonical_state(core, corridor_roundtrip, sizeof(corridor_roundtrip)) == CRYSTAL_OK);
    CHECK(memcmp(corridor_roundtrip, corridor_v1, sizeof(corridor_v1)) == 0);
    crystal_destroy(core);
    puts("public party ABI, failed restore atomicity and Corridor v1 compatibility passed");
    return 0;
}
