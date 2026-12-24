"""Patch only the checked SameBoy scratch build, keeping both renderer paths."""
from pathlib import Path


def instrument(core):
    def patch(file, edits):
        code = file.read_text()
        for needle, replacement, count in edits:
            if code.count(needle) != count:
                raise ValueError(f'unexpected hook count: {needle}')
            code = code.replace(needle, replacement)
        file.write_text(code)

    store = 'gb->vram[(addr & 0x1FFF) + (gb->cgb_vram_bank? 0x2000 : 0)] = value;'
    patch(core/'memory.c', [(store, store+'\n extern void tiles_write(unsigned); tiles_write(addr);',1)])
    slow = 'static inline uint8_t vram_read(GB_gameboy_t *gb, uint16_t addr)\n{'
    call = 'get_tile_data(gb, tile_x, y, map,'
    obj = 'uint8_t data0 = gb->vram[line_address];'
    patch(core/'display.c', [
        (slow, 'extern void tiles_fetch(unsigned, unsigned, unsigned, unsigned, unsigned);\n'+slow+'''
    if (addr < 0x1800) tiles_fetch(addr, object ? 2 : gb->wx_triggered, gb->last_tile_index_address, gb->current_line, gb->io_registers[GB_IO_LCDC]);''',1),
        ('vram_read(GB_gameboy_t *gb, uint16_t addr)', 'vram_read(GB_gameboy_t *gb, bool object, uint16_t addr)',1),
        ('vram_read(gb, ', 'vram_read(gb, false, ',10),
        ('vram_read(gb, false, gb->object_low_line_address','vram_read(gb, true, gb->object_low_line_address',2),
        (obj,'tiles_fetch(line_address, 2, 0, gb->current_line, 0); '+obj,2),
        ('get_tile_data(const GB_gameboy_t *gb,', 'get_tile_data(const GB_gameboy_t *gb, bool win,',1),
        ('unsigned fractional_scroll =', 'bool win = false; unsigned fractional_scroll =',2),
        ('y = ++gb->window_y;', 'win = true; y = ++gb->window_y;',2),
        (call, 'get_tile_data(gb, win, tile_x, y, map,',7),
        ('*data0 = gb->vram[tile_address', '''tiles_fetch(tile_address, win, map + (tile_x & 31) + y/8*32, gb->current_line, gb->io_registers[GB_IO_LCDC]);
    *data0 = gb->vram[tile_address''',1)])
    (core/'oni_tiles.c').write_bytes(Path(__file__).with_name('tile_hooks.c').read_bytes())
