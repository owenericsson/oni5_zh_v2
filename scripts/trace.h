/* SameBoy 1.0.2, little-endian DMG/SGB. CPU hooks only observe, never transform. */
static FILE *trace_file;
static unsigned trace_frame;
static uint16_t pc, previous_pc, source_addr, source_bank, source_value;
static uint8_t op;

static void trace_exec(GB_gameboy_t *gb, uint16_t addr, uint8_t opcode)
{
    previous_pc = pc;
    pc = addr;
    op = opcode;
    if (opcode == 0x2a) { /* LD A,(HL+) */
        source_addr = GB_get_registers(gb)->hl;
        source_bank = gb->mbc_rom_bank;
        source_value = 0xffff;
    }
}

static uint8_t trace_read(GB_gameboy_t *gb, uint16_t addr, uint8_t value)
{
    if (op == 0x2a && addr == source_addr && source_value == 0xffff) source_value = value;
    return value;
}

void trace_store(GB_gameboy_t *gb, uint16_t addr, uint8_t value)
{
    GB_registers_t *r = GB_get_registers(gb);
    uint16_t record[] = {trace_frame, gb->io_registers[0x44], addr, value,
        gb->mbc_rom0_bank, gb->mbc_rom_bank, pc, op, r->af, r->bc, r->de, r->hl, r->sp,
        previous_pc, source_addr, source_bank, source_value};
    if (fwrite(record, sizeof record, 1, trace_file) != 1) exit(9);
    uint8_t stack[12] = {0};
    if (r->sp >= 0xc000 && r->sp < 0xe000) {
        unsigned n = 0xe000 - r->sp;
        memcpy(stack, gb->ram + (r->sp - 0xc000), n < sizeof stack ? n : sizeof stack);
    }
    if (fwrite(stack, sizeof stack, 1, trace_file) != 1) exit(9);
}

static bool trace_write(GB_gameboy_t *gb, uint16_t addr, uint8_t value)
{
    /* WRAM candidate writes; verify against the subsequent observed read. */
    if (addr >= 0xc500 && addr < 0xc600) trace_store(gb, addr, value);
    return true;
}

static bool trace_end(GB_gameboy_t *gb)
{
    return fwrite(gb->vram, 8192, 1, trace_file) && fwrite(gb->oam, 160, 1, trace_file)
        && fwrite(gb->io_registers, 128, 1, trace_file) && !fclose(trace_file);
}
