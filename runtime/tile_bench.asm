; Synthetic harness, no game or boot ROM. DE -> 8 bytes, HL -> VRAM.
SECTION "Harness", ROM0[$100]
Harness::
    di
    ld sp,$dfff
    ld a,$93
    ldh [$ff40],a
IF DEF(ROW_BENCH)
    ; Do not sample the abbreviated first scanline after LCD enable.
.sync
    ldh a,[$ff44]
    cp 2
    jr c,.sync
ENDC
    ld de,$4000
.next
IF DEF(ROW_BENCH)
    ld hl,$9a22
    ld a,$d4
    call RowBench
ELSE
    ld hl,$8800
    call ExpandTile
ENDC
    nop
    jr .next
SECTION "Header", ROM0[$147]
    db 0,0,0
SECTION "Code", ROM0[$150]
INCLUDE "expand_tile.asm"
IF DEF(ROW_BENCH)
; Synthetic body only: fixed length, no X wrap, IME off, DE preselected.
RowBench::
    ld b,a
    REPT 3
        : ldh a,[$ff41]
        and 2
        jr nz,:-
        ld a,b
        REPT 6
            ld [hl+],a
        ENDR
    ENDR
    ld hl,$8800
    jp ExpandTile
ENDC
SECTION "Test", ROMX[$4000], BANK[1]
    INCBIN "vectors.bin"
