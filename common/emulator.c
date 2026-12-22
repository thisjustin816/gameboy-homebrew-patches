/* Runs a ROM in SameBoy's core for sameboy.py: stops at chosen ROM addresses and records sound register writes. */
#include "Core/gb.h"
#include <stdlib.h>
#include <string.h>

#define HOOKS 8
#define LOG 16384

typedef struct {
    GB_gameboy_t *gb;
    uint32_t pixels[160 * 144];
    uint8_t *boot;
    size_t boot_size;
    uint64_t dots;
    uint32_t hook[HOOKS], hits[HOOKS], hooks;
    int wanted;
    bool stopped;
    uint32_t div_reads, clock_bank;
    uint32_t log[LOG], logged;
} Machine;

static uint32_t encode(GB_gameboy_t *gb, uint8_t r, uint8_t g, uint8_t b) { return r | g << 8 | b << 16; }

static void load_boot(GB_gameboy_t *gb, GB_boot_rom_t type)
{
    Machine *m = GB_get_user_data(gb);
    GB_load_boot_rom_from_buffer(gb, m->boot, m->boot_size);
}

static void execute(GB_gameboy_t *gb, uint16_t pc, uint8_t opcode)
{
    Machine *m = GB_get_user_data(gb);
    if (pc >= 0x8000 || !gb->boot_rom_finished) return;
    uint32_t at = pc < 0x4000 ? pc : (gb->mbc_rom_bank * 0x4000u + pc - 0x4000) & (gb->rom_size - 1);
    for (unsigned i = 0; i < m->hooks; i++) {
        if (m->hook[i] != at) continue;
        m->hits[i]++;
        if (m->wanted == (int)i) m->stopped = true;
    }
}

/* Both games of a pair see the same sequence of DIV values, so that their random numbers agree. Code in clock_bank sees the real
   ones. */
static uint8_t read_memory(GB_gameboy_t *gb, uint16_t address, uint8_t data)
{
    Machine *m = GB_get_user_data(gb);
    if (address != 0xFF04) return data;
    if (m->clock_bank && gb->mbc_rom_bank == m->clock_bank && gb->pc >> 14 == 1) return data;
    uint32_t n = m->div_reads++;
    return (n * 0x9D + 0x35) ^ (n >> 3);
}

static bool write_memory(GB_gameboy_t *gb, uint16_t address, uint8_t data)
{
    Machine *m = GB_get_user_data(gb);
    if (address >= 0xFF10 && address < 0xFF40 && gb->boot_rom_finished && m->logged < LOG) m->log[m->logged++] = address << 8 | data;
    return true;
}

Machine *open_machine(const uint8_t *rom, size_t size, const uint8_t *boot, size_t boot_size, int color)
{
    Machine *m = calloc(1, sizeof *m);
    GB_random_seed(1);
    m->boot = malloc(boot_size);
    memcpy(m->boot, boot, m->boot_size = boot_size);
    m->wanted = -1;
    m->gb = GB_init(GB_alloc(), color ? GB_MODEL_CGB_E : GB_MODEL_DMG_B);
    GB_set_user_data(m->gb, m);
    GB_debugger_set_disabled(m->gb, true);
    GB_set_async_input_callback(m->gb, NULL);
    GB_set_boot_rom_load_callback(m->gb, load_boot);
    GB_set_rgb_encode_callback(m->gb, encode);
    GB_set_pixels_output(m->gb, m->pixels);
    GB_set_color_correction_mode(m->gb, GB_COLOR_CORRECTION_DISABLED);
    GB_load_rom_from_buffer(m->gb, rom, size);
    GB_set_execution_callback(m->gb, execute);
    GB_set_read_memory_callback(m->gb, read_memory);
    GB_set_write_memory_callback(m->gb, write_memory);
    GB_set_turbo_mode(m->gb, true, true);
    GB_set_emulate_joypad_bouncing(m->gb, false);
    GB_reset(m->gb);
    return m;
}

void close_machine(Machine *m) { GB_free(m->gb); GB_dealloc(m->gb); free(m->boot); free(m); }
int add_hook(Machine *m, uint32_t rom_offset) { m->hook[m->hooks] = rom_offset; return m->hooks++; }
uint32_t hook_hits(Machine *m, int hook) { return m->hits[hook]; }
uint64_t dots(Machine *m) { return m->dots; }
void clock_bank(Machine *m, uint32_t bank) { m->clock_bank = bank; }
void restart_div(Machine *m) { m->div_reads = 0; }
const uint32_t *pixels(Machine *m) { return m->pixels; }

/* Run until the hook's address is about to execute (-1: never), or for this many dots. */
int run(Machine *m, int hook, uint32_t limit)
{
    uint64_t end = m->dots + limit;
    m->wanted = hook;
    m->stopped = false;
    while (!m->stopped && m->dots < end) m->dots += GB_run(m->gb) / 2;
    return m->stopped;
}

void press(Machine *m, int keys) { for (int i = 0; i < 8; i++) GB_set_key_state(m->gb, i, keys >> i & 1); }
uint8_t peek(Machine *m, uint16_t address) { return GB_safe_read_memory(m->gb, address); }
void poke(Machine *m, uint16_t address, uint8_t data) { GB_write_memory(m->gb, address, data); }

uint8_t *memory(Machine *m, int kind, size_t *size)
{
    uint16_t bank;
    return GB_get_direct_access(m->gb, kind, size, &bank);
}

uint32_t take_sound(Machine *m, uint32_t *out)
{
    uint32_t n = m->logged;
    memcpy(out, m->log, n * sizeof *out);
    m->logged = 0;
    return n;
}
