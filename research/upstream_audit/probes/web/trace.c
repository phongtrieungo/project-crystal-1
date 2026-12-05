/* Synthetic tables and checkpoint for a portable subset of the pinned core. */
#include <stdint.h>
#include <stdio.h>

#include "rom.h"
#include "rng.h"
#include "rng_table.h"

#ifndef CRYSTAL_FULL_CORE
uint8_t rng_table[256];
uint8_t battle_rng_table[256];
#endif

static unsigned digest;
static unsigned ticks;

void probe_reset(void)
{
    for (unsigned i = 0; i < 256; ++i) {
        rng_table[i] = (uint8_t)(i * 29u + 7u);
        battle_rng_table[i] = (uint8_t)(i * 53u + 11u);
    }
    const RngState initial = {250, 128, 254, 252};
    Rng_SetState(&initial);
    digest = 0;
    ticks = 0;
}

unsigned probe_tick(unsigned button)
{
    unsigned value = button ? Rng_Battle() : Rng_BattleStep();
    digest = digest * 33u + value + Rng_FormationRoll();
    ++ticks;
    return value;
}

unsigned probe_digest(void) { return digest; }
unsigned probe_ticks(void) { return ticks; }

const char *probe_trace(void)
{
    static char result[2048];
    static const uint8_t invalid[ROM_SIZE];
    size_t used = 0;
    probe_reset();
    used += (size_t)snprintf(result + used, sizeof result - used, "rejected=%d", Rom_LoadMemory(invalid, sizeof invalid));
    for (unsigned step = 0; step < 24; ++step) {
        unsigned value = probe_tick(step % 3 == 0);
        RngState state;
        Rng_GetState(&state);
        used += (size_t)snprintf(result + used, sizeof result - used, "\n%u,%u,%u,%u,%u,%u,%u",
                                step, value, state.battlestep, state.battlestep_sign,
                                state.battlecounter, state.btl_rngstate, digest);
    }
    return result;
}

#ifndef __EMSCRIPTEN__
int main(void) { puts(probe_trace()); }
#endif
