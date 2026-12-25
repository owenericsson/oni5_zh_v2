; Enter by JP: no additional stack use. Low cursor selects a bucket.
WaitLookup::
    ld hl,sp+13
    ld a,[hl]
    and a
    jr z,.valid
    xor a
    jp .restore
.valid
    ld hl,sp+3
    ld c,[hl]
    ldh a,[$ffad]
    ld l,a
    ld h,0
IF DEF(GLYPH_DRAW)
    ld de,WaitBuckets
    add hl,de
    ld l,[hl]
    ld h,0
    add hl,hl
    ld de,WaitMiss
    add hl,de
ELSE
    add hl,hl
    ld de,WaitBuckets
    add hl,de
    ld a,[hl+]
    ld h,[hl]
    ld l,a
ENDC
.next
    ld a,[hl+]
    and a
    jp z,.restore
    ld b,a
    ld d,h
    ld e,l
    ldh a,[$ffae]
    cp [hl]
    jr nz,.miss
    inc hl
    ldh a,[$ffaa]
    cp [hl]
    jr nz,.miss
    inc hl
    ld a,[hl+]
    cp c
    jr nz,.miss
    ld d,h
    ld e,l
    ld hl,sp+14
    ld a,[de]
    cp l
    jr nz,.tail
    inc de
    ld a,[de]
    cp h
    jr nz,.tail2
    inc de
    ld a,[de]
    cp [hl]
    jr nz,.tail3
    inc hl
    inc de
    ld a,[de]
    cp [hl]
    jr nz,.tail4
    ld a,b
.restore
    ; BeforeOpen consumes live BC/DE before the outer Gateway pops them.
    ld hl,sp+6
    ld e,[hl]
    inc hl
    ld d,[hl]
    inc hl
    ld c,[hl]
    inc hl
    ld b,[hl]
    jp WaitResult
.miss
    inc de
    inc de
    inc de
.tail
    inc de
.tail2
    inc de
.tail3
    inc de
.tail4
    inc de
    ld h,d
    ld l,e
    jr .next
INCLUDE "wait_keys.inc"
