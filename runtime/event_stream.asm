; Bank 16 only. Enter after $57, before any macro borrows the script cursor.
; Clobbers AF BC DE HL. Carry set: HL = stream. Clear: original event.
IF !DEF(COMPACT)
SECTION "Event stream", ROMX[$4000], BANK[16]
ENDC
LookupEvent::
IF DEF(EMPTY_GATEWAY)
    ret
ENDC
IF DEF(DIRECT)
    ldh a, [$ffae]
    ld d,a
    ldh a, [$ffad]
    ld c,a
    sub d
    ld l,a
    ld h,0
    ld de,DirectOffsets
    add hl,de
    ld l,[hl]
    ld h,0
    ld de,EventIndex
    add hl,de
    ld a,[hl+]
    and a
    ret z
    ld b,a
    ldh a, [$ffaa]
    cp b
    jr nz,.miss
    ld a,[hl+]
    cp c
    jr nz,.miss
    ldh a, [$ffae]
    cp [hl]
    jr nz,.miss
    inc hl
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    scf
    ret
.miss:
    and a
    ret
DirectOffsets::
    INCLUDE "offsets.inc"
ELSE
    ldh a, [$ffaa]
    ld b, a
    ldh a, [$ffad]
    ld c, a
    ldh a, [$ffae]
    ld d, a
    ld hl, EventIndex
.next:
    ld a, [hl+]
    and a
    ret z
    cp b
    jr nz, .skip4
    ld a, [hl+]
    cp c
    jr nz, .skip3
    ld a, [hl+]
    cp d
    jr nz, .skip2
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    scf
    ret
.skip4:
    inc hl
.skip3:
    inc hl
.skip2:
    inc hl
    inc hl
    jr .next
ENDC
EventIndex::
    INCLUDE "events.inc"
EventEnd::
