#include <Core/gb.h>
#include <stdio.h>
#include <stdlib.h>
static uint32_t pixels[256*224];
static uint32_t color(GB_gameboy_t *gb,uint8_t r,uint8_t g,uint8_t b){return 0;}
int main(int argc,char **argv){
    unsigned char rom[32768];
    if(argc!=5 || fread(rom,1,sizeof rom,stdin)!=sizeof rom)return 2;
    int mode=atoi(argv[4]),row=mode==1;
    GB_gameboy_t *g=GB_init(GB_alloc(),atoi(argv[1])?GB_MODEL_SGB_NTSC:GB_MODEL_DMG_B);
    GB_set_async_input_callback(g,NULL);
    GB_set_pixels_output(g,pixels);
    GB_set_rgb_encode_callback(g,color);
    GB_load_rom_from_buffer(g,rom,sizeof rom);
    g->boot_rom_finished=true;
    for(int i=0;i<160;i++)g->oam[i]=0;
    GB_registers_t *r=GB_get_registers(g);
    r->pc=0x100;
    unsigned cycles=0,start=0,n=0;
    while(cycles<20000000){
        if(mode>=2){
            if(mode==3){
                unsigned y=GB_read_memory(g,0xff44);
                for(int i=0;i<10;i++){
                    g->oam[4*i]=y+16;
                    g->oam[4*i+1]=8+i*16;
                }
            }
            if(r->pc==atoi(argv[2])){
                if(start){
                    unsigned src=0x4000+10*n;
                    unsigned dst=rom[src]+256*rom[src+1]-0x8000;
                    for(int i=0;i<16;i++)if(g->vram[dst+i]!=rom[src+2+i/2])return 6;
                    if(r->sp!=0xdfff || r->de!=src+10)return 7;
                    printf("%u\n",(cycles-start)/2);
                    if(++n==atoi(argv[3]))return 0;
                }
                unsigned src=0x4000+10*n;
                unsigned dst=rom[src]+256*rom[src+1]-0x8000;
                if(dst<0x800 || dst>=0xb80 || dst%16)return 8;
                for(int i=0;i<16;i++)g->vram[dst+i]=~rom[src+2+i/2];
                GB_write_memory(g,0xff43,n&7);
                start=cycles;
            }
            cycles+=GB_run(g);
            continue;
        }
        if(r->pc==atoi(argv[2])){
            start=cycles;
            if(row)for(int i=0;i<20;i++)g->vram[0x1a21+i]=0x55;
            for(int i=0;i<16;i++)g->vram[0x800+i]=~rom[0x4000+8*n+i/2];
        }
        if(start && r->hl==0x8810 && r->sp==0xdfff){
            if(row)for(int i=0;i<20;i++)if(g->vram[0x1a21+i]!=(i==0||i==19?0x55:0xd4)){
                fprintf(stderr,"row mismatch vector=%u offset=%d value=%02x dots=%u\n",n,i,g->vram[0x1a21+i],(cycles-start)/2);return 5;
            }
            for(int i=0;i<16;i++)if(g->vram[0x800+i]!=rom[0x4000+8*n+i/2])return 3;
            printf("%u\n",(cycles-start)/2);
            start=0;
            if(++n==atoi(argv[3]))return 0;
        }
        cycles+=GB_run(g);
    }
    return 4;
}
