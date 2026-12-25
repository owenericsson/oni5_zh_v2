    ; Consume the saved AF and bypass both native glyph stores. Preserve
    ; $1774 timing/input continuation and the original DE column counter.
    ld hl,sp+12
    ld [hl],LOW(GatewayEnd-1)
    inc hl
    ld [hl],0
    inc hl
    ld [hl],LOW(GatewayEnd-1)
    inc hl
    ld [hl],0
    inc hl
IF DEF(GLYPH_DRAW)
    ; Accelerate reveals in this group only, never a control wait.
    ld [hl],$74
    ; $123a rotates 1 right (flag & 7)+1 times: flag $0a => $20.
    ld a,[$d10e]
    bit 5,a
    jr nz,.restart
    ldh a,[$ffc0]
    bit 7,a
    jr nz,.quick
    call $0402
    and $0b
    jr z,.restart
    ldh a,[$ffc0]
    or $80
    ldh [$ffc0],a
.quick
    ld [hl],$77
ELSE
    ld [hl],$74
ENDC
.restart
    ldh a,[$ffbf]
    and 63
    add a
    ld e,a
    ld d,0
    ld hl,ProbeIndex-2
    add hl,de
    ld a,[hl+]
    ld h,[hl]
    res 7,h
    ld l,a
    ldh a,[$ffc0]
IF DEF(GLYPH_DRAW)
    and 63
ENDC
    cp 55
    jr nc,ResidentFault
    ld c,a
    ld d,$80
.tick
    ld a,[hl+]
    bit 6,a
    jr z,.count
    ld e,0
.count
IF DEF(GLYPH_DRAW)
    and 31
ELSE
    and 63
ENDC
    ld b,a
    jr z,.endTick
IF DEF(GLYPH_DRAW)
    ld a,c
    and a
    jr nz,.notHere
    bit 7,e
    call z,CommitWindow
    res 7,e
.notHere
ENDC
.slot
    ld a,[hl+]
    bit 7,a
    jr z,.repeat
IF DEF(GLYPH_DRAW)
    bit 6,a
    jr z,.normal
    dec c
    call z,FinishGlyph
    inc c
.normal
ENDC
    inc hl
    ld a,d
    inc d
    jr .resolve
.repeat
    add $80
.resolve
    push af
    ld a,c
    and a
    jr nz,.skip
    pop af
IF DEF(GLYPH_DRAW)
    call MapGlyph
ELSE
    push bc
    ld c,a
    ldh a,[$ffbf]
    bit 7,a
    ld a,c
    pop bc
    jr z,.write
    cp $98
    jr c,.write
    inc a
    cp $b2
    jr c,.write
    inc a
ENDC
.write
    push de
    push hl
    push bc
    ld hl,sp+13
    ld d,[hl]
    bit 0,b
    jr nz,.bottom
    dec d
.bottom
    call $19e5
    pop bc
    pop hl
    pop de
    jr .advance
.skip
    pop af
.advance
    bit 0,b
    jr z,.next
    inc e
.next
    dec b
    jr nz,.slot
.endTick
    dec c
    bit 7,c
    jr nz,.done
    bit 7,[hl]
    jr z,.tick
    jp ResidentFault
.done
    xor a
    bit 7,[hl]
    jr nz,.save
    ldh a,[$ffc0]
    inc a
IF DEF(GLYPH_DRAW)
    bit 5,[hl]
    jr z,.save
    ldh [$ffc0],a
    ; Same CommitWindow rules for the extra sub-tick, including LCD off.
    jp .restart
ENDC
.save
    ldh [$ffc0],a
IF DEF(GLYPH_DRAW)
    ret
MapGlyph:
    push hl
    ld hl,$ffbf
    bit 7,[hl]
    pop hl
    ret z
    cp $98
    ret c
    inc a
    cp $b2
    ret c
    inc a
    ret
FinishGlyph::
    push bc
    push de
    push hl
    push af
    bit 7,e
    call z,CommitWindow
    pop af
    and 63
    ld l,[hl]
    ld h,a
    ld bc,PlanePool
    add hl,bc
    ld a,d
    call MapGlyph
.addr
    swap a
    ld e,a
    and 15
    or $80
    ld d,a
    ld a,e
    and $f0
    ld e,a
    call ProbeCopy
    pop hl
    pop de
    set 7,e
    pop bc
    ret
MoveLines::
    ldh a,[$ffbf]
    bit 6,a
    jr nz,.live
    ld [hl],$29
    inc hl
    ld [hl],$18
    ret
.live
    ld hl,sp+7
    dec [hl]
    dec [hl]
    ld hl,$d2e4
    ld d,[hl]
    dec hl
    ld e,[hl]
    call $1d58
    ldh a,[$ff40]
    bit 7,a
    jr z,.copy
    call ScreenRow
    add 48
    ld b,a
.sync
    ldh a,[$ff44]
    sub b
    cp 8
    jr nc,.sync
.copy
    ld c,4
.row
    push hl
    ld b,18
.cell
    ld a,l
    add 64
    ld e,a
    ld a,h
    adc 0
    and $fb
    ld d,a
.read
    ldh a,[$ff41]
    bit 1,a
    jr nz,.read
FastRead::
    ld a,[de]
    push af
.write
    ldh a,[$ff41]
    bit 1,a
    jr nz,.write
    pop af
FastWrite::
    ld [hl],a
.erase
    ldh a,[$ff41]
    bit 1,a
    jr nz,.erase
    ld a,$cd
    ld [de],a
    inc l
    ld a,l
    and 31
    jr nz,.next
    ld a,l
    sub 32
    ld l,a
.next
    dec b
    jr nz,MoveLines.cell
    pop hl
    ld de,32
    add hl,de
    res 2,h
    dec c
    jr nz,MoveLines.row
    ret
ScreenRow:
    ldh a,[$ff42]
    ld b,a
    ld a,[$d2e4]
    add a
    add a
    add a
    sub b
    ret
CommitWindow::
    ; The native row is a BG coordinate, not a screen coordinate.
    ldh a,[$ff40]
    bit 7,a
    ret z
    push bc
    call ScreenRow
    pop bc
    cp 64
    jr c,.upper
.lower
    ldh a,[$ff44]
    cp 54
    jr nc,.lower
    ret
.upper
    ldh a,[$ff44]
    sub 64
    cp 54
    jr nc,.upper
ENDC
