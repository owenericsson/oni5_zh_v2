static FILE *observations;
static unsigned proto_n;
static uint16_t lastbank;
static void probe(GB_gameboy_t *gb, uint16_t pc, uint8_t opcode)
{
    unsigned bank = gb->mbc_rom_bank;
    bool changed = lastbank != bank;
    lastbank = bank;
    if (!(changed && (bank & 16)) && pc!=0x61 && pc!=0x6e8b && pc!=0x16f0 && pc!=0x17e8 && pc!=0x17ea && pc!=0x1bbd &&
        pc!=0x1803 && pc!=0x1751 && pc!=0x1934 && pc!=0x186a && pc!=0x1829 && pc!=0x1a7b &&
        pc!=0x1be5 && pc!=0x1bd5 && pc!=0x7006 && pc!=0x0d1a && pc!=0x13ae &&
        pc!=0x14e8 && pc!=0x1985 && pc!=0x193a && pc!=0x1a02 && pc!=0x1d58 &&
        pc!=0x6e88 && pc!=0x176e && pc!=0x1771 && pc!=0x194b && pc!=0x194e) return;
    GB_registers_t *r = GB_get_registers(gb);
    uint16_t row[] = {proto_n,bank,pc,r->af,r->bc,r->de,r->hl,r->sp,
        GB_read_memory(gb,r->sp) | GB_read_memory(gb,r->sp+1)<<8,
        gb->hram[0x29],gb->hram[0x2a],gb->hram[0x2d] | gb->hram[0x2e]<<8,
        gb->ime,gb->current_line,gb->ram[0x12e3]|gb->ram[0x12e4]<<8};
    if (fwrite(row, sizeof row, 1, observations)!=1) exit(31);
}
static void proto_begin(GB_gameboy_t *gb)
{
    observations=fopen("observations.bin","wbx");
    if (!observations) exit(31);
    GB_set_execution_callback(gb,probe);
}
static void proto_end(GB_gameboy_t *gb) {}
