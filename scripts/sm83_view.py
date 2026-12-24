"""Local-only mnemonic view for inspecting SM83 hook boundaries; no ROM dumps."""
import sys


def view(rom, pos, end):
    regs = 'b c d e h l [hl] a'.split()
    pairs = 'bc de hl sp'.split()
    cond = 'nz z nc c'.split()
    while pos < end:
        start = pos
        op = rom[pos]
        pos += 1
        x, y, z = op>>6, (op>>3)&7, op&7
        p, q = y>>1, y&1
        a, b = regs[y],regs[z]
        u = rom[pos]
        v = u+256*rom[pos+1]
        r = (pos+1+((u+128)%256)-128)%0x4000+(0x4000 if start>=0x4000 else 0)
        if x==0:
            if z==0: s = ['nop','ld [@],sp','stop','jr ~',*['jr '+c+',~' for c in cond]][y]
            if z==1: s = ('add hl,' if q else 'ld ')+pairs[p]+('' if q else ',@')
            if z==2:
                t = ['[bc]','[de]','[hl+]','[hl-]'][p]
                s = 'ld '+('a,'+t if q else t+',a')
            if z==3: s = ('dec ' if q else 'inc ')+pairs[p]
            if z in (4,5,6): s = ['inc ','dec ','ld '][z-4]+a+(',#' if z==6 else '')
            if z==7: s = 'rlca rrca rla rra daa cpl scf ccf'.split()[y]
        elif x==1: s = 'halt' if op==118 else 'ld '+a+','+b
        elif x==2: s = 'add adc sub sbc and xor or cp'.split()[y]+' '+b
        else:
            t = ['bc','de','hl','af'][p]
            if z==0: s = [*['ret '+c for c in cond],'ldh [#],a','add sp,#','ldh a,[#]','ld hl,sp+#'][y]
            if z==1: s = ['ret','reti','jp hl','ld sp,hl'][p] if q else 'pop '+t
            if z==2: s = [*['jp '+c+',@' for c in cond],'ldh [c],a','ld [@],a','ldh a,[c]','ld a,[@]'][y]
            if z==3: s = ['jp @','cb #','?','?','?','?','di','ei'][y]
            if z==4: s = 'call '+cond[y]+',@' if y<4 else '?'
            if z==5: s = ('call @' if p==0 else '?') if q else 'push '+t
            if z==6: s = 'add adc sub sbc and xor or cp'.split()[y]+' #'
            if z==7: s = 'rst '+format(8*y,'02x')
        pos += 2 if '@' in s else int('#' in s or '~' in s)
        yield f'{start:04x} '+s.replace('@',f'{v:04x}').replace('#',f'{u:02x}').replace('~',f'{r:04x}')


if __name__ == '__main__':
    from .cold_boot import load_inputs
    rom = load_inputs()[-1]
    for span in sys.argv[1:]:
        print('; '.join(view(rom, *(int(i,16) for i in span.split(':')))))
