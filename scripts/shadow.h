/* Replay one timing sample on an isolated instance. Never run or patch the live ROM. */
static void shadow_sample(GB_gameboy_t *source){
    static GB_gameboy_t *copy;
    static uint8_t *state;
    static size_t size;
    static unsigned entry;
    static FILE *log;
    if(!copy){
        copy=GB_init(GB_alloc(),GB_get_model(source));
        GB_set_async_input_callback(copy,NULL);
        static uint32_t shadow_pixels[256*224];
        GB_set_pixels_output(copy,shadow_pixels);
        copy->turbo=true;
        GB_load_rom_from_buffer(copy,source->rom,source->rom_size);
        size=GB_get_save_state_size(source);
        state=malloc(size);
        FILE *code=fopen(getenv("ONI_SHADOW"),"rb");
        log=fopen("shadow.bin","wbx");
        if(!log || !code || !state || fread(&entry,4,1,code)!=1 ||
           fread(copy->rom+0x150,1,0x200,code)!=0x200 || fread(copy->rom+0x2000,10,56,code)!=56)exit(41);
        fclose(code);
    }
    GB_save_state_to_buffer(source,state);
    if(GB_load_state_from_buffer(copy,state,size))exit(42);
    for(unsigned i=0;i<256;i++)if((i==4||i==5||i==0x44||i==0x41||i==0x0f) &&
        GB_read_memory(copy,0xff00+i)!=GB_read_memory(source,0xff00+i))exit(43);
    GB_registers_t *r=GB_get_registers(copy);
    r->pc=entry;r->de=0x2000;r->sp=0xdfff;
    copy->ime=false;
    uint32_t row[58]={proto_n,source->cycles_since_vblank_callback};
    unsigned elapsed=0,n=0;
    while(n<56 && elapsed<150000){
        elapsed+=GB_run(copy);
        if(GB_read_memory(copy,0xff0f)&5)break;
        if(r->pc==entry){
            unsigned src=0x2000+n*10,dst=copy->rom[src]+256*copy->rom[src+1]-0x8000;
            if(dst<0x800 || dst>0xb70 || r->de!=src+10)exit(44);
            for(int i=0;i<16;i++)if(copy->vram[dst+i]!=copy->rom[src+2+i/2])exit(45);
            row[2+n++]=elapsed/2;
        }
    }
    if(fwrite(row,sizeof row,1,log)!=1)exit(46);
}
