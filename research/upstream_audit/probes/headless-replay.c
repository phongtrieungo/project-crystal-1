/* Diagnostic for the pinned candidate. Uses internal symbols, not a stable ABI. */
#include <stdio.h>
#include <string.h>

#include "battle_internal.h"
#include "ff1core.h"
#include "rng.h"
#include "sm_map.h"
#include "view3d.h"

static void emit_row(int tick, int command, const char *event)
{
    RngState rng;
    Rng_GetState(&rng);
    printf("%d,%d,%s,%d,%d,%d,%d,%d,%u,%u,%u,%u,%u",
           tick, command, event, g_ctx.state, g_ctx.mode,
           g_ctx.mode == MODE_SM ? SM_GetMapId() : -1,
           g_ctx.player.tile_x, g_ctx.player.tile_y, g_ctx.framecounter,
           rng.battlestep, rng.battlestep_sign, rng.battlecounter, rng.btl_rngstate);
    for (int i = 0; i < 4; ++i) {
        printf(",%u,%u,%u", g_ctx.save.characters[i].class,
               g_ctx.save.characters[i].cur_hp, g_ctx.save.characters[i].ailments);
    }
    if (g_ctx.state == GS_BATTLE) {
        printf(",%d,%d,%d,%d,%d", g_btl.formation, g_btl.phase,
               g_btl.pending.kind, g_btl.pending.attacker, g_btl.pending.target);
        for (int i = 0; i < MAX_ENEMIES; ++i) {
            printf(",%u,%u,%u,%u", g_btl.enemy[i].present, g_btl.enemy[i].id,
                   g_btl.enemy[i].hp, g_btl.enemy[i].fled);
        }
    } else if (!strcmp(event, "battle-exit")) {
        printf(",result,%d", g_btl.result);
    }
    putchar('\n');
}

static unsigned enemy_hp(void)
{
    unsigned total = 0;
    for (int i = 0; i < MAX_ENEMIES; ++i) {
        if (g_btl.enemy[i].present) total += g_btl.enemy[i].hp;
    }
    return total;
}

int main(int argc, char **argv)
{
    if (argc != 4 || (strcmp(argv[1], "fresh") && strcmp(argv[1], "restore") &&
                      strcmp(argv[1], "restore-unseeded"))) {
        fprintf(stderr, "Usage: %s fresh|restore|restore-unseeded PRIVATE_ROM PRIVATE_SAVE\n", argv[0]);
        return 2;
    }
    const int restore = strcmp(argv[1], "fresh") != 0;
    if (ff1_load_rom(argv[2]) || ff1_init(argv[3], 1)) {
        fputs("Candidate initialization failed\n", stderr);
        return 1;
    }
    if (restore && !Game_Start(&g_ctx)) {
        fputs("SRAM restore failed\n", stderr);
        ff1_quit();
        return 1;
    }

    const RngState supplied = {17, 128, 33, 41};
    RngState observed;
    Rng_GetState(&observed);
    fprintf(stderr, "RNG before injection: %u,%u,%u,%u\n",
            observed.battlestep, observed.battlestep_sign,
            observed.battlecounter, observed.btl_rngstate);
    if (strcmp(argv[1], "restore-unseeded")) Rng_SetState(&supplied);
    if (!restore && !Game_Save(&g_ctx)) {
        fputs("SRAM write failed\n", stderr);
        ff1_quit();
        return 1;
    }

    emit_row(-1, 0, "checkpoint");
    int entered = 0;
    int resolved = 0;
    int finished = 0;
    for (int tick = 0; tick < 4096; ++tick) {
        const char *event = "tick";
        if (tick == 60) {
            if (g_ctx.mode != MODE_OW || g_ctx.state != GS_WALK) break;
            ff1_debug_enter(9);
            event = "entrance-request";
        }
        if (tick == 240) {
            if (g_ctx.mode != MODE_SM || g_ctx.state != GS_WALK) break;
            ff1_debug_battle(0);
            event = "battle-start";
        }
        const MapMode old_map_mode = g_ctx.mode;
        const GameState old_state = g_ctx.state;
        const unsigned old_enemy_hp = enemy_hp();
        const int buttons = tick > 240 && tick % 8 == 0 ? BTN_A : 0;
        ff1_frame(buttons);
        if (old_map_mode != g_ctx.mode && g_ctx.mode == MODE_SM) {
            event = "map-entered";
            entered = 1;
        }
        if (old_state == GS_BATTLE && g_ctx.state != GS_BATTLE) {
            event = "battle-exit";
            finished = 1;
        } else if (g_ctx.state == GS_BATTLE &&
                   g_btl.pending.kind == PA_PLAYER_FIGHT && enemy_hp() < old_enemy_hp) {
            event = "fight-action";
            resolved = 1;
        }
        emit_row(tick, buttons, event);
        if (finished) break;
    }
    ff1_quit();
    if (!entered || !resolved || !finished) {
        fprintf(stderr, "Missing checkpoint: map=%d fight=%d battle-end=%d\n",
                entered, resolved, finished);
        return 1;
    }
    return 0;
}
