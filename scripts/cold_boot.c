/* stdin: boot + cartridge, then one key mask per frame in replay mode. */
#include <Core/gb.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint32_t pixels[256 * 224];
static uint8_t boot[256], rom[524288];
#ifdef ONI_PROTOTYPE
#include "prototype.h"
#endif

#ifdef ONI_TRACE
#include "trace.h"
#endif
#ifdef ONI_EVENTS
#include "events.h"
#endif

static void log_message(GB_gameboy_t *gb, const char *message, GB_log_attributes_t attributes)
{
    fputs(message, stderr);
}

static uint32_t rgb(GB_gameboy_t *gb, uint8_t r, uint8_t g, uint8_t b)
{
    return r | (g << 8) | (b << 16);
}

int main(int argc, char **argv)
{
    if (argc != 4 || (strcmp(argv[1], "dmg") && strcmp(argv[1], "sgb"))) return 2;
    bool sgb = !strcmp(argv[1], "sgb");
    int frames = atoi(argv[2]), step = atoi(argv[3]);
    bool route = !strcmp(argv[3], "route");
    bool replay = !strcmp(argv[3], "replay") || route;
    size_t rom_size = 262144;
#ifdef ONI_PROTOTYPE
    if (getenv("ONI_EXPAND")) rom_size *= 2;
#endif
    if (frames <= 0 || (!replay && step <= 0) || fread(boot, 1, sizeof boot, stdin) != sizeof boot ||
        fread(rom, 1, rom_size, stdin) != rom_size || (!replay && getchar() != EOF)) return 3;
    GB_random_seed(1);
    GB_model_t model = sgb ? GB_MODEL_SGB_NTSC : GB_MODEL_DMG_B;
    GB_gameboy_t *gb = GB_init(GB_alloc(), model);
    GB_set_log_callback(gb, log_message);
    GB_set_border_mode(gb, GB_BORDER_SGB);
    GB_set_rgb_encode_callback(gb, rgb);
    GB_set_color_correction_mode(gb, GB_COLOR_CORRECTION_DISABLED);
    GB_set_pixels_output(gb, pixels);
#ifdef ONI_PROTOTYPE
    if (getenv("ONI_HIDE_OBJ")) GB_set_object_rendering_disabled(gb, true);
    if (getenv("ONI_HIDE_BG")) GB_set_background_rendering_disabled(gb, true);
#endif
    GB_set_emulate_joypad_bouncing(gb, false);
    GB_load_boot_rom_from_buffer(gb, boot, sizeof boot);
    GB_load_rom_from_buffer(gb, rom, rom_size);
    if (route) {
        GB_set_async_input_callback(gb, NULL); /* stdin carries a binary route, not debugger commands. */
        uint32_t n;
        if (fread(&n, 4, 1, stdin) != 1) return 10;
        if (n) {
            if (n != GB_save_battery_size(gb)) return 11;
            uint8_t *data = malloc(n);
            if (!data || fread(data, n, 1, stdin) != 1) return 12;
            GB_load_battery_from_buffer(gb, data, n);
            free(data);
        }
    }
    unsigned w = GB_get_screen_width(gb), h = GB_get_screen_height(gb);
    if (GB_get_model(gb) != model || GB_is_sgb(gb) != sgb ||
        w != (sgb ? 256 : 160) || h != (sgb ? 224 : 144)) return 4;
#ifdef ONI_TRACE
    trace_file = fopen("writes.bin", "wbx");
    if (!trace_file) return 8;
    GB_set_execution_callback(gb, trace_exec);
    GB_set_read_memory_callback(gb, trace_read);
    GB_set_write_memory_callback(gb, trace_write);
#endif
#ifdef ONI_TILES
    extern void tiles_begin(GB_gameboy_t *);
    extern void tiles_flush(GB_gameboy_t *, unsigned);
    tiles_begin(gb);
#endif
#ifdef ONI_PROTOTYPE
    proto_begin(gb);
#endif
    for (int i = 0; i < frames; i++) {
#ifdef ONI_PROTOTYPE
        proto_n = i+1;
#endif
#ifdef ONI_EVENTS
        event_frame(gb, i + 1);
#endif
#ifdef ONI_TRACE
        trace_frame = i + 1;
#endif
        int keys = replay ? getchar() : 0;
        if (route && keys == EOF) return 13;
        if (keys == EOF) break; /* Host stopped at a breakpoint. */
        GB_set_key_mask(gb, keys);
#ifdef ONI_PROTOTYPE
        if(getenv("ONI_SHADOW")){
            gb->turbo=true;gb->turbo_dont_skip=true;gb->turbo_cap_multiplier=0;
            gb->cycles_since_last_sync=0;
            do{
                if((following || tail_active) && GB_get_registers(gb)->pc==0xd3d &&
                   !(GB_read_memory(gb,0xff0f)&5))shadow_sample(gb);
                GB_run(gb);
            }while(!gb->vblank_just_occured);
        }else
#endif
        GB_run_frame(gb);
#ifdef ONI_PROTOTYPE
        proto_end(gb);
        static FILE *display;
        if (i+1>=3300 && getenv("ONI_DISPLAY")) {
            int strict=getenv("ONI_RGB")!=NULL;
            if (!display) display=fopen(strict?"ink.bin":"display.bin","wbx");
            uint32_t paper=w==160?0xffffff:0xe7f7ff;
            uint8_t row[160];
            for (int y=0;y<144;y++) {
                for (int x=0;x<160;x++) {
                    uint32_t rgb=pixels[(y+(h-144)/2)*w+x+(w-160)/2]&0xffffff;
                    row[x]=strict?(rgb==0?0:rgb==paper?255:127):rgb;
                }
                if (!display || fwrite(row,1,160,display)!=160) return 81;
            }
        }
#endif
#ifdef ONI_TILES
        tiles_flush(gb, i + 1);
#endif
        if (route) {
            int sample = getchar();
            if (sample == EOF) return 15;
            if (!sample) continue;
            if (fwrite(gb->vram, 8192, 1, stdout) != 1 || fwrite(gb->oam, 160, 1, stdout) != 1 ||
                fwrite(gb->io_registers, 128, 1, stdout) != 1 || fwrite(gb->hram, 127, 1, stdout) != 1) return 16;
        }
        if (replay) {
            size_t size;
            uint16_t bank;
            void *ram = GB_get_direct_access(gb, GB_DIRECT_ACCESS_RAM, &size, &bank);
            GB_registers_t *r = GB_get_registers(gb);
            uint16_t regs[] = {r->af, r->bc, r->de, r->hl, r->sp, r->pc};
            if (!ram || size != 8192 || fwrite(regs, 1, sizeof regs, stdout) != sizeof regs ||
                fwrite(ram, 1, size, stdout) != size) return 6;
        }
        if ((replay || (i + 1) % step == 0) && fwrite(pixels, sizeof *pixels, w*h, stdout) != w*h) return 5;
        if (replay && fflush(stdout)) return 7;
    }
#ifdef ONI_TRACE
    if (!trace_end(gb)) return 8;
#endif
#ifdef ONI_EVENTS
    if (!events || fclose(events)) return 18;
    if (names && fclose(names)) return 18;
    if (windows && fclose(windows)) return 18;
#endif
    if (route) {
        if (getchar() != EOF) return 14;
        uint32_t n = GB_save_battery_size(gb);
        uint8_t *data = malloc(n);
        if (!data || GB_save_battery_to_buffer(gb, data, n) || fwrite(&n, 4, 1, stdout) != 1 ||
            fwrite(data, n, 1, stdout) != 1) return 17;
        free(data);
    }
    GB_dealloc(gb);
    return 0;
}
