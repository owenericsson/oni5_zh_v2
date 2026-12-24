; Short-dialogue experiment. Only enter the wrapper for the witnessed caller.
SECTION "Event call", ROMX[$6e88], BANK[1]
EventCall::
    call SelectEvent
EventCallEnd::

SECTION "Gateway", ROM0[$0061]
Gateway::
    push af
    push bc
    push de
    push hl
    ldh a, [$ffa9]
    push af
    ld a, BANK(Dispatch)
    call $2050
    call Dispatch
    pop af
    call $2050
    pop hl
    pop de
    pop bc
    pop af
    ret
GatewayEnd::

SECTION "Open", ROMX[$7abe], BANK[2]
Open::
    call Preload
    call $0d1a
    ; Match final dec b / untaken jr nz (3 M-cycles). BC is popped below.
    inc bc
    nop
OpenEnd::

SECTION "Close", ROMX[$7aab], BANK[2]
Close::
    call Release
    nop
CloseEnd::

SECTION "Release", ROM0[$c5]
Release::
    call Gateway
    ld a, 1
    ldh [$ff88], a
    ret
ReleaseEnd::

SECTION "Preload", ROM0[$82]
Preload::
    call $0d1a
    call $0d1a
TransferWait:
    call Gateway
NativeWait:
    jp $0d1a
WaitRelay:
    jr WaitTest
PreloadEnd::
SECTION "Start", ROM0[$79]
Start::
StartShort:
    call Gateway
    call $16f0
ShortReturn:
    ret
StartEnd::

SECTION "Select", ROM0[$a0]
Select::
SelectEvent:
    push af
    ldh a, [$ffaa]
    cp $0c
    jr nz, NativeEvent
    ldh a, [$ffae]
    cp $0d
    jr z, CheckHero
    cp $0e
    jr nz, NativeEvent
    ldh a, [$ffad]
    cp $e8
    jr nz, NativeEvent
    pop af
    jr StartShort
NativeEvent:
    pop af
    jp $16f0
SelectEnd::

SECTION "Columns", ROM0[$176e]
Columns::
    call Column
    jp $1774
ColumnsEnd::

SECTION "Column", ROM0[$e0]
Column::
    push af
    ld a, [$dffb]
    cp LOW(ShortReturn)
    jr nz, NativeColumn
    ld a, [$dffc]
    and a
    jr nz, NativeColumn
    pop af
    jp Gateway
CheckHero:
    ldh a, [$ffad]
    cp $0a
    jr nz, NativeEvent
    pop af
    jp StartShort+3
ColumnEnd::

SECTION "NativeColumn", ROM0[$94]
NativeColumn::
    pop af
    call $1803
    jp $19e5
NativeColumnEnd::

SECTION "ScrollCall", ROMX[$76d2], BANK[1]
ScrollCall::
    call Gateway
ScrollCallEnd::

; Both wait callers overwrite AF immediately afterwards. Other pages
; must not pay for a bank switch before the original frame wait.
SECTION "WaitPage", ROM0[$cd]
WaitPage::
    ldh a,[$ffae]
    jr WaitRelay
WaitPageEnd::
SECTION "WaitTest", ROM0[$33]
WaitTest::
    cp $27
    jr WaitBranch
WaitTestEnd::
SECTION "WaitBranch", ROM0[$2b]
WaitBranch::
    jr z,TransferWait
    jr NativeWait
WaitBranchEnd::
SECTION "Approach", ROMX[$6320], BANK[1]
Approach::
    call WaitPage
ApproachEnd::
SECTION "MapReady", ROM0[$1be5]
MapReady::
    call WaitPage
MapReadyEnd::

; A holds the number of rows. Select the loop once, not once per row.
SECTION "RowEntry", ROM0[$14df]
RowEntry::
    jp RowPage
RowEntryEnd::
SECTION "RowPage", ROM0[$43]
RowPage::
    ld b,a
    ld a,h
    jr RowTest
RowPageEnd::
SECTION "RowTest", ROM0[$49]
RowTest::
    cp $71
    jp nz,NativeRows
    jr ChoiceRows
RowTestEnd::
SECTION "ChoiceRows", ROM0[$3b]
ChoiceRows::
    ld d,1
    jp $14e2
ChoiceRowsEnd::
SECTION "ChoiceCall", ROM0[$14e5]
ChoiceCall::
    call Pick
ChoiceCallEnd::
SECTION "Pick", ROM0[$23]
Pick::
    call Gateway
PickDone:
    ret
PickEnd::
SECTION "NativeRows", ROM0[$2f4c]
NativeRows::
    ld d,1
.row:
    ld e,0
    push bc
    call $1934
    pop bc
    dec b
    jr nz,.row
    pop hl
    ret
NativeRowsEnd::

SECTION "Runtime", ROMX[$4000], BANK[16]
Runtime::
Dispatch::
    ld hl, sp+12
    ld a, [hl]
    cp LOW(Preload+9)
    jp z, BeforeOpen
    cp LOW(Release+3)
    jp z, AfterClose
    cp LOW(ScrollCallEnd)
    jp z, Scroll
    cp LOW(PickDone)
    jp z, Choice
    inc hl
    ld a, [hl]
    ld hl, ShortMaps
    and a
    jr nz, .tick
    ld de, $0100
    jr .draw
.tick:
    ldh a, [$ffae]
    cp $0d
    jr z, .hero
    ld a, d
    dec a
    jr nz, .notName
    ld a, e
    cp 1
    ret nz
    ld hl, ShortLoad1_0
    jp LoadBatch
.notName:
    ld bc, 48
    add hl, bc
    cp 2
    jr z, .body
    add hl, bc
.body:
    ld a, e
    ld bc, 8
.index:
    cp 3
    jr c, .found
    sub 3
    add hl, bc
    jr .index
.found:
    and a
    jr z, .draw
    cp 1
    ret nz
    ld a, e
    cp 16
    jr c, .next
    ld hl, ShortLoad2_0
    jp LoadBatch
.next:
    cp 10
    ret nc
    add hl, bc
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    ld a, h
    or l
    ret z
    jp LoadBatch
.hero:
    ld hl, HeroMaps
    ld a, d
    cp 1
    jr z, .group
    ld hl, HeroMaps+48
.group:
    ld a, e
    and a
    jr z, .draw
    cp 3
    ret nz
    ld bc, 8
    add hl, bc
.draw:
    inc hl
    inc hl
    push hl
    dec d
    ld a, [$d2e3]
    add e
    ld e, a
    ld a, [$d2e4]
    add d
    ld d, a
    call $1d58
    ld d, h
    ld e, l
    pop hl
    push de
    push hl
    call .row
    pop hl
    inc hl
    pop de
    ld a, e
    add 32
    ld e, a
    jr nc, .row
    inc d
.row:
    ld b, 3
.column:
    ld a, [hl+]
    and a
    ret z
    ld c, a
    inc hl
.wait:
    ldh a, [$ff41]
    and 2
    jr nz, .wait
    ld a, c
    ld [de], a
    inc de
    dec b
    jr nz, .column
    ret

BeforeOpen:
    ld hl,sp+14
    ld a,[hl+]
    cp LOW(ApproachEnd)
    jr z,.approach
    cp LOW(MapReadyEnd)
    jr z,.map
    ldh a, [$ffaa]
    cp $0c
    ret nz
    ldh a, [$ffae]
    cp $0d
    jr nz, .short
    ldh a, [$ffad]
    ld hl, HeroAll
    cp $09
    jr z, .transfer
    cp $1b
    ret nz
    ld hl, HeroOriginal
.transfer:
    ld b, 24
    jp RestoreShort.tile
.short:
    cp $0e
    ret nz
    ldh a, [$ffad]
    cp $e6
    ret nz
    ld hl, ShortLoad0_0
    jr LoadBatch
.approach:
    ld a,[hl]
    cp HIGH(ApproachEnd)
    ret nz
    ld a,d
    cp 4
    ret nz
    ld a,e
    cp 5
    ret nz
    ldh a,[$ffa7]
    bit 5,a
    ret nz
    ld a,[$d154]
    cp 4
    ret nz
    ld a,[$d155]
    cp e
    ret nz
    ld a,[$d156]
    cp d
    ret nz
    ld hl,ChoiceTiles
    ld c,$ba
    jr .inn
.map:
    ld a,[hl]
    cp HIGH(MapReadyEnd)
    ret nz
    ld hl,ChoiceOriginal
    ld c,$c4
.inn:
    ldh a,[$ffaa]
    cp $0c
    ret nz
    ldh a,[$ffae]
    cp $27
    ret nz
    ldh a,[$ffad]
    cp c
    ret nz
    ld b,8
    jp RestoreShort.tile
LoadBatch:
    ld a, [hl+]
    and a
    ret z
    ld d, a
    ld a, [hl+]
    ld e, a
    ld a, [hl+]
    ld c, a
    ld b, 0
    call $0521
    jr LoadBatch
Choice:
    ld hl,sp+3
    ld a,[hl]
    cp 1
    jr nz,.native
    ldh a,[$ffaa]
    cp $0c
    jr nz,.native
    ldh a,[$ffae]
    cp $27
    jr nz,.native
    ldh a,[$ffad]
    cp $c3
    jr nz,.native
    ld hl,sp+4
    ld a,[hl]
    cp $37
    jr z,.yes
    cp $3b
    jr nz,.native
    ld [hl],$3f
    ld hl,sp+7
    ld [hl],5
    ret
.native:
    ld hl,sp+12
    ld [hl],$34
    inc hl
    ld [hl],$19
    ret
.yes:
    ld [hl],$3b
    ld hl,sp+7
    ld [hl],3
    ld hl,ChoiceMaps
    FOR row,4
        ld de,$9822+row*32
        ld bc,3
        call $0521
    ENDR
    ret
Scroll:
    ld a, [$d2e4]
    sub 18
    cp 10
    jr nc, .blank
    ld c, a
    ld b, 0
    ld hl, ScrollMaps
    add hl, bc
    ld a, [hl+]
    ld h, [hl]
    ld l, a
    push bc
    ld b, 13
    call RestoreShort.tile
    pop bc
    ld d, $9a
    bit 3, c
    jr z, .page
    inc d
.page:
    ld a, c
    and 7
    rrca
    rrca
    rrca
    add $42
    jr nc, .low
    inc d
.low:
    ld e, a
    ld bc, 18
    call $0521
    ld a, e
    add 14
    ld e, a
    ld bc, 18
    jp $0521
.blank:
    ld hl, $d365
    jp $1934
AfterClose:
    ld a, b
    cp 3
    ret c
    cp 6
    ret nc
    ldh a, [$ffaa]
    cp 4
    jr nz, .regular
    ldh a, [$ffae]
    cp $33
    ret nz
    ldh a, [$ffad]
    cp $68
    ret nz
    ld hl, ScrollOriginal
    ld de, ScrollChunk * 19
    jr RestoreShort.split
.regular:
    ld a, [$dffb]
    cp LOW(ShortReturn)
    ret nz
    ld a, [$dffc]
    and a
    ret nz
RestoreShort:
    ld hl, ShortOriginal
    ld de, ShortChunk * 19
.split:
    ASSERT ScrollChunk == ShortChunk
    ld a, b
    cp 5
    jr z, .copy
    add hl, de
    cp 4
    jr z, .copy
    add hl, de
.copy:
    ld b, ShortChunk
.tile:
    ld a, [hl+]
    and a
    ret z
    ld d, a
    ld a, [hl+]
    ld e, a
    inc hl
    REPT 16
        ldh a, [$ff41]
        and 2
        jr nz, @-4
        ld a, [hl+]
        ld [de], a
        inc e
    ENDR
    dec b
    jp nz, .tile
    ret
    INCLUDE "resources.inc"
RuntimeEnd::
