#include "gb.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static FILE *out;
static uint8_t flags[384], first[384], last[384], rows[64][32], actions[8];
static uint8_t from[64], to[64], modes;
static void pc_hook(GB_gameboy_t *gb, uint16_t pc, uint8_t op)
{
    if (pc == 0x1751) {
        unsigned a = GB_get_registers(gb)->af >> 8;
        if (a >= 0x7c && a <= 0x7f) actions[a-0x7c]++;
    }
    if (pc == 0x1743) {
        GB_registers_t *r = GB_get_registers(gb);
        if (r->hl >= 0xd002 && r->hl <= 0xd006 &&
            gb->ram[r->hl - 0xc001] == (r->af >> 8))
            actions[4] |= 1 << (r->hl - 0xd002);
    }
    if (pc == 0x1803) actions[5]++;
    if (pc == 0x1934) actions[6]++;
    if (pc == 0x174c) actions[7]++;
}
void tiles_begin(GB_gameboy_t *gb)
{
    out = fopen("tiles.bin", "wbx");
    if (!out) exit(21);
    GB_set_execution_callback(gb, pc_hook);
    memset(first, 255, sizeof first);
    memset(from, 255, sizeof from);
}
void tiles_fetch(unsigned addr, unsigned layer, unsigned map, unsigned ly, unsigned lcdc)
{
    if (addr >= 0x1800) exit(22);
    unsigned i = addr >> 4;
    flags[i] |= 1 << layer;
    if (first[i] == 255) first[i] = ly;
    last[i] = ly;
    if (layer != 2) {
        modes |= (lcdc & 16) ? 2 : 1;
        unsigned row = (map & 2047) >> 5;
        if (from[row] == 255) from[row] = ly;
        to[row] = ly;
        rows[row][(i & 255) >> 3] |= 1 << (i & 7);
    }
}
void tiles_write(unsigned addr)
{
    if (addr < 0x9800) flags[(addr & 8191) >> 4] |= 8;
}
void tiles_flush(GB_gameboy_t *gb, unsigned frame)
{
    uint8_t regs[] = {gb->io_registers[0x40],gb->io_registers[0x42],gb->io_registers[0x43],
                      gb->io_registers[0x4a],gb->io_registers[0x4b]};
#define SAVE(a) do { if (fwrite(&(a),sizeof(a),1,out)!=1) exit(23); memset(&(a),0,sizeof(a)); } while (0)
    SAVE(flags); SAVE(first); SAVE(last); SAVE(rows); SAVE(actions); SAVE(regs);
    SAVE(from); SAVE(to); SAVE(modes);
    memset(from,255,sizeof from);
    if (fwrite(gb->vram+0x1800,2048,1,out)!=1) exit(25);
    memset(first,255,sizeof first);
    if (!(frame % 256) && fflush(out)) exit(24);
}
