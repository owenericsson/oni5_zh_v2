static FILE *observations;
static unsigned proto_n;
static uint16_t lastbank;
static bool timing, fetching;
static FILE *costs;
static FILE *slot_samples;
static FILE *boxes;
static bool box_active, box_resume;
static bool box_fill;
static bool wait_phase;
static FILE *wait_maps;
static void box_probe(GB_gameboy_t *gb, uint16_t pc, uint8_t opcode)
{
    if (pc==0x1a7b) box_active=true;
    if (!box_active) return;
    GB_registers_t *r=GB_get_registers(gb);
    if (box_resume || pc==0x1a7b || pc==0x1bbc || pc==0x1b3c || pc==0x1bae ||
        pc==0x1d46 || pc==(box_fill?0x1d8f:0x1d8c) || pc==0xd1a || (pc>=0x40 && pc<=0x60 && !(pc&7))) {
        uint32_t row[]={proto_n,pc,gb->cycles_since_vblank_callback,r->sp,
            gb->mbc_rom_bank,r->de,r->af>>8,pc,gb->ram[0x1fff & r->sp] | gb->ram[0x1fff & (r->sp+1)]<<8};
        if (box_resume) {
            row[1]=0x10000;
            if (fwrite(row,sizeof row,1,boxes)!=1) exit(32);
            row[1]=pc;
        }
        if (box_fill && pc==0x1d8f) {
            if (opcode!=0x77) exit(32);
            row[1]=0x1d8c;
            row[5]=r->hl;
        }
        else if (box_fill && pc==0x1d8c) row[1]=0x20000;
        if (fwrite(row,sizeof row,1,boxes)!=1) exit(32);
    }
    box_resume=opcode==0xd9;
    if (pc==0x1bbc) box_active=false;
}
static FILE *map_log;
static uint32_t sample_serial;
static bool line_cost;
static bool at_resume;
static bool in_event, drawing;
static uint16_t min_sp;
static void cost_probe(GB_gameboy_t *gb, unsigned bank, uint16_t pc, uint8_t opcode)
{
    if (pc==0x6e88 && (bank&31)==1) {
        if (in_event) exit(32);
        in_event=true;
        min_sp=0xffff;
    }
    if (!in_event) return;
    GB_registers_t *r=GB_get_registers(gb);
    if (slot_samples && (pc==0x6e88 || pc==0x6e8b || pc==0x1774 ||
        (pc==0x174e && r->sp==0xdffb) || (pc==0x1751 && r->sp==0xdffb))) {
        sample_serial++;
        uint32_t tag[]={proto_n,pc,gb->cycles_since_vblank_callback,r->af>>8,
            gb->hram[0x2a],gb->hram[0x2d] | gb->hram[0x2e]<<8,gb->io_registers[0x40]};
        if (fwrite(tag,sizeof tag,1,slot_samples)!=1 ||
            fwrite(gb->vram+0x1800,2048,1,slot_samples)!=1 ||
            fwrite(gb->oam,160,1,slot_samples)!=1 ||
            fwrite(gb->vram+0x800,56*16,1,slot_samples)!=1) exit(32);
    }
    if (r->sp < min_sp) min_sp=r->sp;
    if (line_cost && at_resume) {
        uint32_t resume[]={proto_n,0x10000,gb->cycles_since_vblank_callback,r->sp,min_sp,0,0,pc,0};
        if (fwrite(resume,sizeof resume,1,costs)!=1) exit(32);
    }
    at_resume = opcode==0xd9;
    if (pc==0x176e) drawing=true;
    if (pc==0x6e88 || pc==0x6e8b || (line_cost &&
        (pc==0x174e || pc==0x1751 || pc==0x1778 || pc==0xd1a ||
         (pc>=0x40 && pc<=0x60 && !(pc&7)))) || (drawing &&
        (pc==0x176e || pc==0x1803 || pc==0x19e5 || pc==0x19f7 || pc==0x19fe ||
         pc==0x1774 || (pc>=0x40 && pc<=0x60 && !(pc&7))))) {
        uint32_t row[]={proto_n,pc,gb->cycles_since_vblank_callback,r->sp,min_sp,
            gb->hram[0x2a],gb->hram[0x2d] | gb->hram[0x2e]<<8,r->hl,r->af};
        if (fwrite(row,sizeof row,1,costs)!=1) exit(32);
    }
    if (pc==0x1774) drawing=false;
    if (pc==0x6e8b && (bank&31)==1) in_event=false;
}
static FILE *stack_file;
static unsigned result_pc;
static FILE *scratch_file;
static FILE *release_file;
static unsigned bridge_pc;
static bool input_edges;
static FILE *phase_ticks;
static bool resident_test;
static unsigned cycle_pc;
static FILE *cycle_file;
static unsigned resident_half;
static uint8_t scratch_access[127];
static uint8_t scratch_all[127];
static bool scratch_live;
static uint8_t scratch_read(GB_gameboy_t *gb,uint16_t addr,uint8_t value){
    if(addr>=0xff80 && addr<0xffff) scratch_all[addr-0xff80]|=1;
    if(scratch_live && addr>=0xff80 && addr<0xffff) scratch_access[addr-0xff80]|=1;
    return value;
}
static bool scratch_write(GB_gameboy_t *gb,uint16_t addr,uint8_t value){
    if(addr>=0xff80 && addr<0xffff) scratch_all[addr-0xff80]|=value?6:2;
    if(scratch_live && addr>=0xff80 && addr<0xffff) scratch_access[addr-0xff80]|=2;
    return true;
}
static unsigned probe_ready,probe_done,probe_id;
static FILE *probe_file;
static uint16_t stack_pc, stack_op;
static FILE *transfer_file;
static unsigned transfer_phase, verify_addr, verify_byte;
/* Counterfactual replay only: invert each uploaded Chinese plane after
   verifying its write. Never invert the restoration or patch the ROM. */
static unsigned inverse_stop;
static bool inverse_live;
static FILE *cross_file;
static unsigned cross_first,cross_last,cross_active;
static FILE *audit_file;
static bool batch_audit;
static uint64_t audit_obj;
static unsigned audit_src,audit_col,audit_changes,audit_size;
static uint8_t audit_oam[160];
static void cross_event(GB_gameboy_t *gb,unsigned addr,unsigned value){
    uint32_t row[]={proto_n,gb->cycles_since_vblank_callback,addr,value,stack_pc};
    if(fwrite(row,sizeof row,1,cross_file)!=1)exit(51);
    if(!addr && fwrite(gb->vram+0x1800,2048,1,cross_file)!=1)exit(51);
}
static unsigned fast_read,fast_write;
static bool transfer_write(GB_gameboy_t *gb,uint16_t addr,uint8_t value){
    if(audit_file && transfer_phase && addr>=0x9800 && addr<0xa000){
        unsigned src=(stack_pc==0x19fe || stack_pc==fast_write)?audit_src:0;
        if(stack_pc==0xcdd && getenv("ONI_MAP_LY"))src=GB_read_memory(gb,0xff44);
        if(stack_pc==fast_write && fast_write){if(!src)exit(82);audit_src=0;}
        uint32_t row[]={proto_n,addr,value,stack_pc,src,audit_col};
        if(fwrite(row,sizeof row,1,audit_file)!=1 || verify_addr)exit(52);
        verify_addr=addr;verify_byte=value;
        if(stack_pc==0x19fe){audit_src=0;if(audit_col)audit_col--;}
    }
    if(cross_active && ((addr>=0x9800 && addr<0xa000)||(addr>=0x8800 && addr<0x8b80))){
        cross_event(gb,addr,value);
        if(addr>=0x9800 || !transfer_phase){
            if(verify_addr)exit(51);
            verify_addr=addr;verify_byte=value;
        }
    }
    if(resident_test && transfer_phase==2 && stack_pc==0x19fe && resident_half){
        if(addr<0x9800 || addr>=0xa000 || value!=0x82-resident_half || verify_addr)exit(45);
        verify_addr=addr;verify_byte=value;resident_half--;
    }
    if(transfer_phase && addr>=0x8800 && addr<0x8b80){
        uint16_t row[]={probe_id,transfer_phase,stack_pc,addr,value,gb->ime};
        if(verify_addr || fwrite(row,sizeof row,1,transfer_file)!=1) exit(42);
        verify_addr=addr; verify_byte=value;
    }
    return true;
}
static FILE *state_bus;
static bool rng_bus;
static unsigned state_from=11800;
static void access_stack(GB_gameboy_t *gb,uint16_t addr,uint16_t value){
    if(state_bus){
        if(rng_bus ? ((addr==0xff89 && stack_pc==0x68dc) || (value>=256 && (addr==0xff89 || addr==0xff8b || addr==0xff40 || addr==0xff88))) :
           (value>=256 && ((addr>=0xff04 && addr<=0xff07) || addr==0xff40)) ||
           (proto_n>=state_from && ((addr>>8)==0xd4 || (addr>>8)==0xdf || (addr>>8)==0xf4))){
            uint32_t rec[]={proto_n,gb->cycles_since_vblank_callback,addr,value,stack_pc,GB_get_registers(gb)->sp};
            if(fwrite(rec,sizeof rec,1,state_bus)!=1)exit(54);
        }
        return;
    }
    if(addr<0xdf80 || addr>=0xe000) return;
    uint16_t event[]={proto_n,addr,value,stack_pc,stack_op,GB_get_registers(gb)->sp};
    if(fwrite(event,sizeof event,1,stack_file)!=1) exit(33);
}
static uint8_t stack_read(GB_gameboy_t *gb,uint16_t addr,uint8_t value){
    access_stack(gb,addr,value); return value;
}
static bool stack_write(GB_gameboy_t *gb,uint16_t addr,uint8_t value){
    access_stack(gb,addr,value+256); return true;
}
/* Conservative bus attempts, including blocked writes; no game memory changes. */
static FILE *window_file;
static FILE *handoff;
static FILE *deadline_log;
static unsigned deadline_group;
static bool halt_watch,halt_pending;
static FILE *tail_log;
static bool tail_active, tail_wake;
static unsigned tail_cell,tail_val,tail_pc;
static void tail_mark(GB_gameboy_t *gb,unsigned kind,unsigned cell,unsigned val){
    uint32_t row[]={proto_n,gb->cycles_since_vblank_callback,kind,cell,val};
    if(fwrite(row,sizeof row,1,tail_log)!=1) exit(38);
}
static bool following;
static unsigned pending_cell,pending_value,pending_pc;
static void mark_cell(GB_gameboy_t *gb,unsigned kind,unsigned cell,unsigned val){
    uint32_t row[]={proto_n,gb->cycles_since_vblank_callback,kind,cell,val};
    if(fwrite(row,sizeof row,1,handoff)!=1) exit(36);
}
static uint64_t window_data[6];
static uint8_t window_oam[160], window_size;
static uint64_t slot_bit(unsigned tile){
    return tile>=128 && tile<184 ? UINT64_C(1)<<(tile-128) : 0;
}
static bool window_write(GB_gameboy_t *gb,uint16_t addr,uint8_t value){
    if(tail_active && addr>=0x9800 && addr<0xa000){
        if(tail_cell) exit(38);
        tail_cell=addr;tail_val=value;tail_pc=stack_pc;
    }
    if(following && addr>=0x9800 && addr<0xa000){
        if(pending_cell) exit(36);
        pending_cell=addr; pending_value=value; pending_pc=stack_pc;
    }
    if(map_log && in_event && addr>=0x9800 && addr<0xa000){
        uint32_t row[]={sample_serial,stack_pc,addr-0x9800,value,drawing};
        if(fwrite(row,sizeof row,1,map_log)!=1) exit(35);
    }
    (void)gb;
    if(window_data[0]){
        if(addr>=0x8800 && addr<0x8b80) window_data[4]|=slot_bit((addr-0x8000)/16);
        if(addr>=0x9800 && addr<0xa000) window_data[3]|=slot_bit(value);
    }
    return true;
}
#include "shadow.h"
static FILE *load_log;
static void halt_load(GB_gameboy_t *gb,unsigned tail){
    if(!load_log)return;
    uint32_t meta[]={proto_n,gb->cycles_since_vblank_callback,tail};
    uint8_t regs[]={0x40,0x41,0x42,0x43,0x44,0x4a,0x4b,4,5,7,0xff,0x0f};
    for(unsigned i=0;i<sizeof regs;i++)regs[i]=GB_read_memory(gb,0xff00+regs[i]);
    if(fwrite(meta,sizeof meta,1,load_log)!=1 || fwrite(regs,sizeof regs,1,load_log)!=1 ||
       fwrite(gb->oam,160,1,load_log)!=1)exit(39);
}
static void window_probe(GB_gameboy_t *gb,unsigned bank,uint16_t pc){
    if(tail_active){
        if(tail_cell){
            if(gb->vram[tail_cell-0x8000]!=tail_val) exit(38);
            tail_mark(gb,tail_pc,tail_cell-0x9800,tail_val);
            tail_cell=0;
        }
        if(tail_wake){tail_mark(gb,65539,pc,0);tail_wake=false;}
        if(pc==0xd3d){halt_load(gb,1);tail_mark(gb,65538,pc,0);tail_wake=true;}
        if(bank==0x30 && pc==result_pc && (GB_get_registers(gb)->af>>8)){
            tail_mark(gb,65537,0,0);tail_active=false;
        }
    }
    if(halt_pending){
        mark_cell(gb,65539,pc,0);
        halt_pending=false;
    }
    if(following && pending_cell){
        if(gb->vram[pending_cell-0x8000]!=pending_value) exit(36);
        mark_cell(gb,pending_pc,pending_cell-0x9800,pending_value);
        pending_cell=0;
    }
    if(bank==0x30 && pc==result_pc && (GB_get_registers(gb)->af>>8)){
        if(window_data[0]) exit(34);
        memset(window_data,0,sizeof window_data);
        window_data[0]=GB_get_registers(gb)->af>>8;
        window_data[1]=proto_n;
        if(handoff){
            following=true;
            mark_cell(gb,65536,0,window_data[0]);
            if(fwrite(gb->vram+0x1800,2048,1,handoff)!=1) exit(36);
        }
        for(unsigned i=0x1800;i<0x2000;i++) window_data[2]|=slot_bit(gb->vram[i]);
        window_size=255;
    }
    if(following && (pc==0x176e || (pc==0x6e8b && (bank&31)==1))){
        mark_cell(gb,65536+pc,0,0);
        if(pc==0x6e8b){
            following=false;
            if(tail_log){tail_active=true;tail_mark(gb,65536,0,0);}
        }
    }
    if(!window_data[0] && !following) return;
    if(halt_watch && following && pc==0xd3d){
        halt_load(gb,0);
        uint32_t clock=0;
        if(getenv("ONI_CLOCK")){
            clock=GB_read_memory(gb,0xff05) | (GB_read_memory(gb,0xff07)<<8)
                | (GB_read_memory(gb,0xff44)<<16) | ((uint32_t)GB_read_memory(gb,0xffff)<<24);
        }
        uint32_t entry=pc;
        if(clock) entry|=(uint32_t)GB_read_memory(gb,0xff04)<<16;
        mark_cell(gb,65538,entry,clock);
        halt_pending=true;
    }
    if(deadline_log && window_data[0]==deadline_group){
        uint32_t row[]={proto_n,gb->cycles_since_vblank_callback,pc,
            gb->io_registers[0x41]&3,GB_get_registers(gb)->sp};
        if(fwrite(row,sizeof row,1,deadline_log)!=1) exit(37);
    }
    unsigned size=gb->io_registers[0x40]&4;
    if(size!=window_size || memcmp(window_oam,gb->oam,160)){
        memcpy(window_oam,gb->oam,160);
        window_size=size;
        uint64_t mask=0;
        for(unsigned i=2;i<160;i+=4){
            mask|=slot_bit(window_oam[i]);
            if(size) mask|=slot_bit(window_oam[i]^1);
        }
        window_data[3]|=mask;
        if(following) mark_cell(gb,65537,mask,mask>>32);
    }
    if(window_data[0] && pc==0x176e){
        window_data[5]=proto_n;
        if(fwrite(window_data,sizeof window_data,1,window_file)!=1) exit(34);
        window_data[0]=0;
    }
}
static void probe(GB_gameboy_t *gb, uint16_t pc, uint8_t opcode)
{
    stack_pc=pc; stack_op=opcode;
    if(verify_addr){
        if(gb->vram[verify_addr-0x8000]!=verify_byte)exit(43);
        if(inverse_live && verify_addr>=0x8800 && verify_addr<0x8b80)
            gb->vram[verify_addr-0x8000]^=255;
        verify_addr=0;
    }
    unsigned bank = gb->mbc_rom_bank;
    if(inverse_stop && pc==inverse_stop && bank==0x30)inverse_live=false;
    if(audit_file && transfer_phase){
        if(!fast_read && getenv("ONI_FAST"))sscanf(getenv("ONI_FAST"),"%u,%u",&fast_read,&fast_write);
        if(fast_read && pc==fast_read && opcode==0x1a)audit_src=GB_get_registers(gb)->de;
        if(pc==0x1851)audit_src=GB_get_registers(gb)->hl;
        if(pc==0x176e)audit_col=2;
        if(pc==0x1777 && batch_audit){
            uint32_t row[]={proto_n,1,probe_id,pc,GB_get_registers(gb)->de,gb->hram[64]};
            if(fwrite(row,sizeof row,1,audit_file)!=1)exit(52);
        }else if(pc==0x1774 && !batch_audit && audit_col)exit(52);
        unsigned size=gb->io_registers[0x40]&4;
        if(!audit_changes || size!=audit_size || memcmp(audit_oam,gb->oam,160)){
            audit_changes++;audit_size=size;memcpy(audit_oam,gb->oam,160);
            for(unsigned i=2;i<160;i+=4){
                audit_obj|=slot_bit(audit_oam[i]);
                if(size)audit_obj|=slot_bit(audit_oam[i]^1);
            }
        }
    }
    if(release_file && (pc==0x1bae || pc==0x1bbc || pc==0x1be5 || pc==0x1bd5 || pc==0x0d1a || pc==0x176e || pc==0x6e8b || pc==0x0cae)){
        uint16_t sp=GB_get_registers(gb)->sp;
        uint32_t row[]={proto_n,gb->cycles_since_vblank_callback,pc,gb->ime,sp};
        if(pc==0x1bbc) row[4]|=((uint32_t)GB_read_memory(gb,sp)<<16)|((uint32_t)GB_read_memory(gb,sp+1)<<24);
        if(fwrite(row,sizeof row,1,release_file)!=1)exit(44);
    }
    if(window_file) window_probe(gb,bank,pc);
    if(scratch_file && (pc==0x176e || (pc==result_pc && bank==0x30))){
        unsigned key=pc==0x176e?256:GB_get_registers(gb)->af>>8;
        uint32_t tag[]={proto_n,key,scratch_live};
        if(fwrite(tag,sizeof tag,1,scratch_file)!=1 || fwrite(gb->hram,127,1,scratch_file)!=1 ||
           fwrite(scratch_access,127,1,scratch_file)!=1) exit(41);
        if(key){
            scratch_live=key!=256;
            memset(scratch_access,0,sizeof scratch_access);
        }
    }
    if(map_log && in_event && pc==0x1851){
        unsigned src=GB_get_registers(gb)->hl;
        if(opcode!=0x7e || src<0x9800 || src>=0xa000) exit(35);
        uint32_t row[]={sample_serial,pc,src-0x9800,gb->vram[src-0x8000],0};
        if(fwrite(row,sizeof row,1,map_log)!=1) exit(35);
    }
    if (wait_maps && (pc==0xd28 || pc==0x1a7b || pc==0x176e)) {
        uint32_t state[]={proto_n,pc,gb->cycles_since_vblank_callback,gb->io_registers[0x40]};
        if (fwrite(state,sizeof state,1,wait_maps)!=1 ||
            fwrite(gb->vram+0x1800,2048,1,wait_maps)!=1 ||
            fwrite(gb->oam,160,1,wait_maps)!=1) exit(32);
    }
    if (boxes) box_probe(gb,pc,opcode);
    if(cycle_file && bank==0x30 && (pc==cycle_pc || pc==probe_done)){
        unsigned sp=GB_get_registers(gb)->sp;
        unsigned ret=GB_read_memory(gb,sp+12)+256*GB_read_memory(gb,sp+13);
        if(pc==cycle_pc && ret==0x1bb1)ret=GB_read_memory(gb,sp+18)+256*GB_read_memory(gb,sp+19);
        uint32_t meta[]={proto_n,gb->cycles_since_vblank_callback,ret,gb->hram[63],gb->hram[64],gb->ime,sp};
        if(fwrite(meta,sizeof meta,1,cycle_file)!=1 || fwrite(gb->vram+0x1800,2048,1,cycle_file)!=1)exit(50);
    }
    if(probe_file && bank==0x30 && (pc==result_pc || pc==probe_ready || pc==probe_done)){
        GB_registers_t *r=GB_get_registers(gb);
        if(pc==result_pc) probe_id=r->af>>8;
        if(audit_file){
            if(pc==result_pc){audit_obj=0;audit_changes=0;audit_src=0;audit_col=2;}
            uint32_t row[]={proto_n,0,probe_id,pc,audit_obj,audit_obj>>32};
            if(fwrite(row,sizeof row,1,audit_file)!=1 || fwrite(gb->vram+0x1800,2048,1,audit_file)!=1)exit(52);
        }
        if(cross_file){
            if(pc==result_pc && probe_id==cross_first)cross_active=1;
            if(cross_active)cross_event(gb,0,probe_id);
            if(pc==probe_done && probe_id==cross_last)cross_active=0;
        }
        if(transfer_file) transfer_phase=pc==result_pc?1:pc==probe_ready?2:0;
        if(inverse_stop && pc==result_pc)inverse_live=true;
        if(probe_id){
            uint32_t tag[]={proto_n,gb->cycles_since_vblank_callback,pc,probe_id,r->sp,r->de,gb->ime,gb->io_registers[0]};
            if(fwrite(tag,sizeof tag,1,probe_file)!=1 || fwrite(gb->vram+0x800,896,1,probe_file)!=1) exit(39);
            if(resident_test && pc==probe_done){
                if(resident_half || (gb->hram[63]&127)!=(64|probe_id))exit(48);
                if(gb->hram[64]!=strtoul(getenv("ONI_RESIDENT"),NULL,0))exit(49);
                probe_id=0;
            }
        }
    }
    if (costs) cost_probe(gb,bank,pc,opcode);
    bool changed = lastbank != bank;
    lastbank = bank;
    static bool dispatch_stack;
    if (pc==0x61) dispatch_stack = getenv("ONI_DISPATCH_STACK")!=NULL;
    bool dispatch = dispatch_stack && bank==0x30 && pc==0x4000;
    bool field = bank==0x21 && proto_n>=28520 && proto_n<=29960 &&
        (pc==0x60ec || pc==0x68d8 || pc==0x6108 || pc==0x6122 || pc==0x612d) && getenv("ONI_FIELD_SCAN");
    bool sample = dispatch || (result_pc && pc==result_pc && bank==0x30) || (wait_phase && (pc==0xd26 || pc==0xd28 || pc==0x40 || pc==0xd47 || pc==0x1bbc));
    if(field || (rng_bus && pc==0x68d8 && proto_n>=12000))sample=true;
    if(phase_ticks && (pc==0x7abe || pc==0x7ac6 || pc==0x18c1 || pc==0x18c4 ||
       pc==0x1bae || pc==0x1bb1 || pc==0x1bd8 || pc==0x17fe || pc==0x1a59 || pc==0x1be8))sample=true;
    if(phase_ticks && bank==0x21 && (pc==0x6123 || pc==0x6126 || pc==0x612d))sample=true;
    if(phase_ticks && (pc==0x50 || pc==0x314 || pc==0x316 || pc==0x321 || pc==0x323))sample=true;
    if(input_edges && (pc==0x1915 || pc==0x18c9 || pc==0x18cb || pc==0x1882))sample=true;
    if(bridge_pc && (pc==0x1bae || pc==0x1bb1 || pc==0x1bd5 || pc==0x1bd8 || pc==0x1bbc || (pc==bridge_pc && bank==0x30)))sample=true;
    if(resident_test && transfer_phase==2 && bank==0x30 && pc==bridge_pc){
        if(resident_half || (gb->hram[63]&127)!=(64|probe_id))exit(46);
        resident_half=2;
    }
    if(resident_test && pc==0x1774 && resident_half)exit(47);
    if (timing) {
        if ((pc==0x173b || pc==0x16fc || pc==0x17ea || pc==0x17ed ||
             pc==0x17c2 || pc==0x18c4 || pc==0x7ac4) && getenv("ONI_SEMANTICS")) sample=true;
        if ((bank & 31)==1 && (pc==0x695d || pc==0x6960)) {
            fetching = pc==0x695d;
            sample = true;
        }
        if ((fetching && pc==0x2030) || pc==0x16f3 || pc==0x1a08) sample=true;
    }
    if (!sample && !(changed && (bank & 16)) && pc!=0x61 && pc!=0x6e8b && pc!=0x16f0 && pc!=0x17e8 && pc!=0x17ea && pc!=0x1bbd &&
        pc!=0x1803 && pc!=0x1751 && pc!=0x1934 && pc!=0x186a && pc!=0x1829 && pc!=0x1a7b &&
        pc!=0x1be5 && pc!=0x1bd5 && pc!=0x7006 && pc!=0x0d1a && pc!=0x13ae &&
        pc!=0x14e8 && pc!=0x1985 && pc!=0x193a && pc!=0x1a02 && pc!=0x1d58 &&
        pc!=0x6e88 && pc!=0x176e && pc!=0x1771 && pc!=0x194b && pc!=0x194e &&
        pc!=0x70 && pc!=0xa3) return;
    GB_registers_t *r = GB_get_registers(gb);
    uint16_t row[] = {proto_n,bank,pc,r->af,r->bc,r->de,r->hl,r->sp,
        GB_read_memory(gb,r->sp) | GB_read_memory(gb,r->sp+1)<<8,
        gb->hram[0x29],gb->hram[0x2a],gb->hram[0x2d] | gb->hram[0x2e]<<8,
        gb->ime,gb->current_line,gb->ram[0x12e3]|gb->ram[0x12e4]<<8};
    if(field){
        row[13]=gb->hram[9] | gb->hram[11]<<8;
        row[14]=gb->ram[0x10fc];
    }
    if(phase_ticks){
        if(pc==0x50 || pc==0x314 || pc==0x316 || pc==0x321 || pc==0x323)
            row[14]=gb->io_registers[15];
        uint32_t tick[]={proto_n,pc,gb->cycles_since_vblank_callback};
        if(fwrite(tick,sizeof tick,1,phase_ticks)!=1)exit(53);
    }
    if (dispatch) {
        row[3]=GB_read_memory(gb,r->sp+12) | GB_read_memory(gb,r->sp+13)<<8;
        row[4]=GB_read_memory(gb,r->sp+14) | GB_read_memory(gb,r->sp+15)<<8;
    }
    if (fwrite(row, sizeof row, 1, observations)!=1) exit(31);
}
static FILE *close_scan;
static bool trace_close(GB_gameboy_t *gb,uint16_t addr,uint8_t value){
    if(addr>=0x9800 && addr<0xa000 && ((proto_n>=15671 && proto_n<=15675) ||
                                      (proto_n>=16111 && proto_n<=16115) ||
                                      (proto_n>=18744 && proto_n<=18755))){
        uint32_t row[]={proto_n,addr,value,stack_pc,GB_read_memory(gb,0xff44),
                        GB_read_memory(gb,0xff42),GB_read_memory(gb,0xff43)};
        if(fwrite(row,sizeof row,1,close_scan)!=1 || verify_addr)exit(52);
        verify_addr=addr;verify_byte=value;
    }
    return true;
}
static void proto_begin(GB_gameboy_t *gb)
{
    timing = getenv("ONI_EVENT_TIMING")!=NULL;
    if(getenv("ONI_RESULT_PC")) result_pc=atoi(getenv("ONI_RESULT_PC"));
    if(getenv("ONI_INVERSE_STOP"))inverse_stop=atoi(getenv("ONI_INVERSE_STOP"));
    if(getenv("ONI_PROBE_PC")){
        if(sscanf(getenv("ONI_PROBE_PC"),"%u,%u",&probe_ready,&probe_done)!=2 || !result_pc) exit(39);
        probe_file=fopen("probe.bin","wbx");
        if(!probe_file) exit(39);
    }
    wait_phase = getenv("ONI_WAIT_PHASE")!=NULL;
    if (wait_phase && getenv("ONI_WAIT_MAPS")) {
        wait_maps=fopen("wait-maps.bin","wbx");
        if (!wait_maps) exit(32);
    }
    if (getenv("ONI_BOX_COST")) {
        box_fill=getenv("ONI_BOX_FILL")!=NULL;
        boxes=fopen("boxes.bin","wbx");
        if (!boxes) exit(32);
    }
    line_cost = getenv("ONI_LINE_COST")!=NULL;
    if (getenv("ONI_SLOT_SAMPLES")) {
        slot_samples=fopen("slot-samples.bin","wbx");
        if (!slot_samples) exit(32);
    }
    if (getenv("ONI_DRAW_COST")) {
        costs=fopen("draw-cost.bin","wbx");
        if (!costs) exit(32);
    }
    observations=fopen("observations.bin","wbx");
    if (!observations) exit(31);
    GB_set_execution_callback(gb,probe);
    resident_test=getenv("ONI_RESIDENT")!=NULL;
    input_edges=getenv("ONI_INPUT_EDGES")!=NULL;
    if(getenv("ONI_PHASE_TICKS")){
        phase_ticks=fopen("phase-ticks.bin","wbx");
        if(!phase_ticks)exit(53);
    }
    if(getenv("ONI_CYCLE")){
        cycle_pc=strtoul(getenv("ONI_CYCLE"),NULL,0);
        cycle_file=fopen("cycle.bin","wbx");
        if(!cycle_file)exit(50);
    }
    if(getenv("ONI_BRIDGE"))bridge_pc=strtoul(getenv("ONI_BRIDGE"),NULL,0);
    if(getenv("ONI_RELEASE")){
        release_file=fopen("release.bin","wbx");
        if(!release_file)exit(44);
    }
    if(getenv("ONI_TRANSFER")){
        if(!probe_file || getenv("ONI_SLOT_WINDOW") || getenv("ONI_SCRATCH") || getenv("ONI_STACK_ACCESS"))exit(42);
        transfer_file=fopen("transfer.bin","wbx");
        if(getenv("ONI_AUDIT")){
            batch_audit=getenv("ONI_BATCH_AUDIT")!=NULL;
            audit_file=fopen("audit.bin","wbx");
            if(!audit_file)exit(52);
        }
        if(getenv("ONI_CROSS")){
            cross_file=fopen("cross.bin","wbx");
            if(!cross_file || sscanf(getenv("ONI_CROSS"),"%u,%u",&cross_first,&cross_last)!=2)exit(51);
        }
        if(!transfer_file)exit(42);
        GB_set_write_memory_callback(gb,transfer_write);
    }
    if(getenv("ONI_SCRATCH")){
        if(!result_pc || getenv("ONI_STACK_ACCESS") || getenv("ONI_SLOT_WINDOW")) exit(41);
        scratch_file=fopen("scratch.bin","wbx");
        if(!scratch_file) exit(41);
        GB_set_read_memory_callback(gb,scratch_read);
        GB_set_write_memory_callback(gb,scratch_write);
    }
    if(getenv("ONI_SLOT_WINDOW")){
        if(!result_pc || getenv("ONI_STACK_ACCESS")) exit(34);
        window_file=fopen("window.bin","wbx");
        if(!window_file) exit(34);
        GB_set_write_memory_callback(gb,window_write);
        if(getenv("ONI_HANDOFF")){
            handoff=fopen("handoff.bin","wbx");
            if(!handoff) exit(36);
            halt_watch=getenv("ONI_HALT_WATCH")!=NULL;
            if(getenv("ONI_HALT_LOAD")){
                load_log=fopen("halt-load.bin","wbx");
                if(!load_log || !halt_watch)exit(39);
            }
            if(getenv("ONI_TAIL")){
                tail_log=fopen("tail.bin","wbx");
                if(!tail_log) exit(38);
            }
            if(getenv("ONI_DEADLINE_GROUP")){
                deadline_group=atoi(getenv("ONI_DEADLINE_GROUP"));
                deadline_log=fopen("deadline.bin","wbx");
                if(!deadline_group || !deadline_log) exit(37);
            }
        }
        if(getenv("ONI_MAP_LOG")){
            map_log=fopen("map-log.bin","wbx");
            if(!map_log) exit(35);
        }
    }
    if(getenv("ONI_STACK_ACCESS")) {
        stack_file=fopen("stack.bin","wbx");
        if(!stack_file) exit(33);
        GB_set_read_memory_callback(gb,stack_read);
        GB_set_write_memory_callback(gb,stack_write);
    }
    if(getenv("ONI_STATE_BUS")){
        rng_bus=getenv("ONI_RNG_BUS")!=NULL;
        if(getenv("ONI_WAIT_BUS"))state_from=9200;
        if(stack_file || transfer_file || scratch_file || window_file)exit(54);
        state_bus=fopen("state-bus.bin","wbx");
        if(!state_bus)exit(54);
        GB_set_read_memory_callback(gb,stack_read);
        GB_set_write_memory_callback(gb,stack_write);
    }
    if(getenv("ONI_CLOSE_SCAN")){
        if(stack_file || transfer_file || scratch_file || window_file || state_bus)exit(54);
        close_scan=fopen("close-scan.bin","wbx");
        if(!close_scan)exit(54);
        GB_set_write_memory_callback(gb,trace_close);
    }
}
static void proto_end(GB_gameboy_t *gb) {
    if(scratch_file){
        uint32_t tag[]={proto_n,257,0};
        if(fwrite(tag,sizeof tag,1,scratch_file)!=1 || fwrite(gb->hram,127,1,scratch_file)!=1 ||
           fwrite(scratch_all,127,1,scratch_file)!=1) exit(41);
        memset(scratch_all,0,sizeof scratch_all);
    }
}
