SECTION "Start",ROM0[$100]
    di
    ld sp,$dfff
    ld a,$97
    ldh [$ff40],a
    : ldh a,[$ff44]
    cp 2
    jr c,:-
    ld de,$4000
    jp BatchStep
SECTION "Header",ROM0[$147]
    db 0,0,0
SECTION "Code",ROM0[$150]
IF DEF(TRIPLE_BENCH)
ExpandTile::
    REPT 2
        ld a,[de]
        inc de
        ld b,a
        ld a,[de]
        inc de
        ld c,a
        ld a,[de]
        inc de
        push de
        ld d,a
        : ldh a,[$ff41]
        and 2
        jr nz,:-
        FOR reg,0,3
            IF reg==0
                ld a,b
            ELIF reg==1
                ld a,c
            ELSE
                ld a,d
            ENDC
            ld [hl+],a
            ld [hl+],a
        ENDR
        pop de
    ENDR
    ld a,[de]
    inc de
    ld b,a
    ld a,[de]
    inc de
    ld c,a
    : ldh a,[$ff41]
    and 2
    jr nz,:-
    ld a,b
    ld [hl+],a
    ld [hl+],a
    ld a,c
    ld [hl+],a
    ld [hl+],a
    ret
ELSE
INCLUDE "expand_tile.asm"
ENDC
; DE -> stream of [destination low, high, eight 1bpp rows].
; AF BC DE HL clobbered. IME off. Count/exit logic still external.
BatchStep::
    ld a,[de]
    inc de
    ld l,a
    ld a,[de]
    inc de
    ld h,a
    call ExpandTile
    jr BatchStep
SECTION "Data",ROMX[$4000],BANK[1]
    INCBIN "stream.bin"
