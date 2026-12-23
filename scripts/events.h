/* Observe map setup, object selection and event reads; never replace values. */
static FILE *events;
static FILE *names;
static FILE *windows;
static bool crosscheck;
static unsigned frame_number;

static void event_exec(GB_gameboy_t *gb, uint16_t pc, uint8_t op)
{
    GB_registers_t *r = GB_get_registers(gb);
    if (windows && (pc == 0x1934 || pc == 0x1935 || pc == 0x1803 || pc == 0x1751)) {
        uint16_t sample[] = {frame_number, gb->mbc_rom_bank, pc, r->hl, r->af, r->de,
                             GB_read_memory(gb, r->sp) | (GB_read_memory(gb, r->sp+1) << 8)};
        if (fwrite(sample, sizeof sample, 1, windows) != 1) exit(18);
    }
    if (names && (pc == 0x1741 || pc == 0x1743 || pc == 0x174c ||
                  pc == 0x19da || pc == 0x19dc)) {
        uint16_t sample[] = {frame_number, pc, r->af, r->bc, r->hl};
        if (fwrite(sample, sizeof sample, 1, names) != 1) exit(18);
    }
    if (!events) return;
    bool bank1 = (gb->mbc_rom_bank & 15) == 1;
    bool interaction = (frame_number >= 15439 && frame_number <= 15660) ||
                       (frame_number >= 15879 && frame_number <= 16100);
    if (!(bank1 && (pc == 0x6b95 || pc == 0x6b98 || pc == 0x6d0a)) &&
        !(crosscheck && (pc == 0x1751 || pc == 0x174e ||
                        (bank1 && (pc == 0x6e88 || pc == 0x76af)))) &&
        !(pc == 0x2030 || pc == 0x2031) &&
        !(interaction && ((pc >= 0x11b2 && pc <= 0x1217) ||
          (bank1 && ((pc >= 0x61e4 && pc <= 0x61e9) || (pc >= 0x62f6 && pc <= 0x6306) ||
                     (pc >= 0x68e5 && pc <= 0x695d) || pc == 0x6960 || pc == 0x69af))))) return;
    uint16_t row[] = {frame_number, gb->mbc_rom_bank, pc, op,
                      r->af, r->bc, r->de, r->hl, r->sp};
    if (fwrite(row, sizeof row, 1, events) != 1) exit(18);
}

static void event_frame(GB_gameboy_t *gb, unsigned frame)
{
    frame_number = frame;
    if (frame == 1) crosscheck = getenv("ONI_CROSSCHECK") != NULL;
    if (frame == 1 && getenv("ONI_WINDOW_TRACE")) {
        windows = fopen("windows.bin", "wbx");
        if (!windows) exit(18);
        GB_set_execution_callback(gb, event_exec);
    }
    if (frame == 1 && getenv("ONI_NAME_TRACE")) {
        names = fopen("names.bin", "wbx");
        if (!names) exit(18);
        GB_set_execution_callback(gb, event_exec);
    }
    if (frame == 13300 || (frame == 1 && crosscheck)) {
        if (!events) events = fopen("events.bin", "wbx");
        if (!events) exit(18);
        GB_set_execution_callback(gb, event_exec);
    }
}
