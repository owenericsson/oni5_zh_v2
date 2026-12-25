; Diagnostic only. WaitResult has IME on. Keep intermediate tiles unreferenced.
IF DEF(COLUMN_PROBE)
ColumnLoad::
    ldh a,[$ffbf]
IF DEF(RESIDENT_PROBE)
    bit 6,a
    jp nz,ResidentColumn
ENDC
ENDC
ProbeGroup::
    push bc
    push de
IF DEF(RESIDENT_PROBE)
    ld c,a
ENDC
    dec a
    add a
    ld l,a
    ld h,0
    ld de,ProbeIndex
    add hl,de
    ld a,[hl+]
    ld h,[hl]
    ld l,a
IF DEF(COLUMN_PROBE)
    ld a,h
    and $80
IF DEF(RESIDENT_PROBE)
    or c
ENDC
    ldh [$ffbf],a
    res 7,h
    ld a,l
ENDC
    or h
    jr z,ProbeDone
    ld de,$8800
    jr ProbeHeader
ProbeTick:
    bit 7,[hl]
    jr nz,ProbeReady
ProbeHeader:
    ld a,[hl+]
IF DEF(GLYPH_DRAW)
    and 31
ELSE
    and 63
ENDC
    jr z,ProbeTick
    ld b,a
.ref
    ld a,[hl+]
    bit 7,a
    jr z,.next
IF DEF(GLYPH_DRAW)
    push bc
    push af
    and $3f
ELSE
    and $7f
ENDC
    ld c,[hl]
    inc hl
    push hl
    ld h,a
    ld l,c
    push de
    ld de,PlanePool
    add hl,de
    pop de
IF DEF(COLUMN_PROBE)
    call SkipOwned
ENDC
IF DEF(GLYPH_DRAW)
    pop bc
    pop af
    push bc
    ld c,$ff
    bit 6,a
    jr z,.loaded
    ld c,$f0
.loaded
    call CopyMasked
    pop hl
    pop bc
ELSE
    call ProbeCopy
    pop hl
ENDC
.next
    dec b
    jr nz,.ref
    jr ProbeTick
ProbeReady::
IF DEF(RESIDENT_PROBE)
    pop de
    pop bc
    ldh a,[$ffbf]
    set 6,a
    ldh [$ffbf],a
    jp ResidentColumn
ENDC
    ld b,d
    ld c,e
IF DEF(CYCLE_PROBE)
RestoreStart::
ENDC
    ld hl,BasePlanes
    ld de,$8800
.restore
IF DEF(COLUMN_PROBE)
    call SkipOwned
    jr nc,.write
    REPT 8
        inc hl
    ENDR
.write
ENDC
    call ProbeCopy
    ld a,e
    cp c
    jr nz,.restore
    ld a,d
    cp b
    jr nz,.restore
ProbeDone::
IF DEF(CYCLE_PROBE)
    ldh a,[$ffc0]
    ldh [$ffbf],a
    xor a
    ldh [$ffc0],a
CycleDone::
ELSE
IF DEF(COLUMN_PROBE)
    xor a
    ldh [$ffbf],a
ENDC
ENDC
    pop de
    pop bc
    ret
IF DEF(COLUMN_PROBE)
SkipOwned:
    ldh a,[$ffbf]
IF DEF(RESIDENT_PROBE)
    and $80
ELSE
    and a
ENDC
    ret z
    ld a,d
    cp $89
    jr nz,.second
    ld a,e
    cp $80
    jr .test
.second
    cp $8b
    jr nz,.no
    ld a,e
    cp $20
.test
    jr nz,.no
    add $10
    ld e,a
    scf
    ret
.no
    and a
    ret
ENDC
ProbeCopy::
IF DEF(GLYPH_DRAW)
    push bc
    ld c,$ff
    call CopyMasked
    pop bc
    ret
CopyMasked::
    ld b,8
.row
    REPT 2
        di
        ldh a,[$ff41]
        and 2
        jr nz,@-4
        ld a,[hl]
        and c
        ld [de],a
        ei
        inc de
    ENDR
    inc hl
    dec b
    jr nz,.row
    ret
ELSE
IF DEF(PAIR_COPY)
    ; DE is tile-aligned. Only the last byte may carry into D.
    FOR row, 8
        di
        ldh a,[$ff41]
        and 2
        jr nz,@-4
        ld a,[hl+]
        ld [de],a
        inc e
        ld [de],a
        ei
        IF row == 7
            inc de
        ELSE
            inc e
        ENDC
    ENDR
ELSE
    REPT 8
        di
        ldh a,[$ff41]
        and 2
        jr nz,@-4
        ld a,[hl]
        ld [de],a
        ei
        inc de
        di
        ldh a,[$ff41]
        and 2
        jr nz,@-4
        ld a,[hl+]
        ld [de],a
        ei
        inc de
    ENDR
ENDC
    ret
ENDC
ProbeIndex::
    INCLUDE "probe.inc"
