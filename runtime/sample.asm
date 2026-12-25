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
DispatchReturn::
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
IF DEF(FORWARD)
    call Gateway
LookupDone::
ENDC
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
IF DEF(FORWARD) && !DEF(COLUMN_PROBE)
    jr NativeTail
ELSE
    jp $16f0
ENDC
SelectEnd::

SECTION "Columns", ROM0[$176e]
Columns::
IF DEF(COLUMN_PROBE)
    call ColumnCheck
    call $19e5
ELSE
    call Column
    jp $1774
ENDC
ColumnsEnd::

SECTION "Column", ROM0[$e0]
Column::
IF DEF(COLUMN_PROBE)
CheckHero:
    ldh a, [$ffad]
    cp $0a
    jr nz, NativeEvent
    pop af
    jr StartShort+3
ColumnCheck:
    push af
    ldh a,[$ffbf]
    and a
    jr nz, ProbeColumn
ELSE
    push af
ENDC
    ld a, [$dffb]
    cp LOW(ShortReturn)
    jr nz, NativeResume
    ld a, [$dffc]
    and a
    jr nz, NativeResume
    pop af
    jp Gateway
IF !DEF(COLUMN_PROBE)
CheckHero:
    ldh a, [$ffad]
    cp $0a
    jr nz, NativeEvent
    pop af
    jp StartShort+3
ENDC
IF DEF(FORWARD) && !DEF(COLUMN_PROBE)
NativeTail:
    jp $16f0
ENDC
ColumnEnd::

SECTION "NativeColumn", ROM0[$94]
IF DEF(COLUMN_PROBE)
NativeColumn::
ProbeColumn:
    call Gateway
ProbeReturn:
NativeResume:
    pop af
    jp $1803
ELSE
NativeColumn::
NativeResume:
    pop af
    call $1803
    jp $19e5
ENDC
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

IF DEF(GLYPH_DRAW)
SECTION "GlyphScroll", ROM0[$179f]
GlyphScroll::
    call Gateway
GlyphScrollEnd::
SECTION "MapScan", ROM0[$0c77]
MapScan::
    call Gateway
MapScanEnd::
ENDC
SECTION "Runtime", ROMX[$4000], BANK[16]
Runtime::
Dispatch::
    ld hl, sp+12
    ld a, [hl]
IF DEF(GLYPH_DRAW)
    cp $a2
    jp z,MoveLines
    cp LOW(MapScanEnd)
    jp z,MapScanBridge
ENDC
IF DEF(RELEASE_PROBE)
    inc hl
    ld a,[hl-]
    cp $1b
    jr nz,.existing
    ld a,[hl]
    cp LOW(FrameExitEnd)
    jp z,FrameBridge
    cp LOW(MapExitEnd)
    jp z,MapBridge
.existing
    ld a,[hl]
ENDC
IF DEF(COLUMN_PROBE)
    cp LOW(ProbeReturn)
    jp z,ColumnLoad
    cp $71
    jr nz,.normal
    inc hl
    ld a,[hl-]
    cp $17
    jr nz,.normal
    ld [hl],$74
.normal
    ld a,[hl]
ENDC
    cp LOW(Preload+9)
IF DEF(WAIT_KEYS)
    jp z, WaitLookup
ELSE
    jp z, BeforeOpen
ENDC
    cp LOW(Release+3)
    jp z, AfterClose
    cp LOW(ScrollCallEnd)
    jp z, Scroll
    cp LOW(PickDone)
    jp z, Choice
IF DEF(FORWARD)
    cp LOW(LookupDone)
    jp z, LookupEvent
ENDC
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
IF DEF(WAIT_KEYS)
WaitResult::
IF DEF(COLUMN_PROBE)
IF DEF(DRAW_ID)
    cp DRAW_ID
    jr nz,.unchanged
ENDC
    and a
    jr z,.unchanged
IF DEF(RESIDENT_PROBE)
    ld b,a
    ldh a,[$ffbf]
    and a
    jr z,.first
    bit 6,a
    jp z,ResidentFault
    ldh a,[$ffc0]
    and a
    jp nz,ResidentFault
    ld a,b
    ldh [$ffc0],a
    jr .unchanged
.first
    ld a,b
ENDC
    ldh [$ffbf],a
.unchanged
ENDC
IF DEF(LOAD_PROBE)
    and a
    call nz, ProbeGroup
ENDC
    ; A is the one-based group number or zero, never persisted by this probe.
ENDC
IF DEF(DUAL_EMPTY)
    ; Dispatch SP+12 = $008B; SP+14 = original CALL return.
    ld hl,sp+13
    ld a,[hl+]
    and a
    jr nz,.legacy
    ld a,[hl+]
    cp LOW(PageWaitEnd)
    jr nz,.legacy
    ld a,[hl]
    cp HIGH(PageWaitEnd)
    ret z
.legacy
ENDC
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
IF DEF(COMPACT)
    ld b, 24
    jp RestoreBase
ENDC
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
IF DEF(COMPACT)
    ld a,c
    cp $c4
    jp z,RestoreBase
ENDC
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
IF DEF(COMPACT)
    ld de, ScrollChunk
ELSE
    ld de, ScrollChunk * 19
ENDC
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
IF DEF(COMPACT)
    ld de, ShortChunk
ELSE
    ld de, ShortChunk * 19
ENDC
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
IF DEF(COMPACT)
    jp RestoreBase
ENDC
.tile:
    ld a, [hl+]
    and a
    ret z
    ld d, a
    ld a, [hl+]
    ld e, a
    inc hl
IF DEF(COMPACT)
    call CopyPlanes
ELSE
    REPT 16
        ldh a, [$ff41]
        and 2
        jr nz, @-4
        ld a, [hl+]
        ld [de], a
        inc e
    ENDR
ENDC
    dec b
    jp nz, .tile
    ret
IF DEF(COMPACT)
; B = upper bound, HL = zero-terminated list of $80..$b7 tile IDs.
RestoreBase:
    ld a,[hl+]
    and a
    ret z
    push hl
    sub $80
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    push hl
    add hl,hl
    ld a,h
    add $88
    ld d,a
    ld e,l
    pop hl
    push de
    ld de,BasePlanes
    add hl,de
    pop de
    call CopyPlanes
    pop hl
    dec b
    jr nz,RestoreBase
    ret
CopyPlanes:
    REPT 8
        ldh a,[$ff41]
        and 2
        jr nz,@-4
        ld a,[hl]
        ld [de],a
        inc e
        ldh a,[$ff41]
        and 2
        jr nz,@-4
        ld a,[hl+]
        ld [de],a
        inc e
    ENDR
    ret
ENDC
    INCLUDE "resources.inc"
IF DEF(COMPACT)
    INCLUDE "event_stream.asm"
ENDC
IF DEF(WAIT_KEYS)
    INCLUDE "wait_lookup.asm"
ENDC
IF DEF(RELEASE_PROBE)
; Gateway saved HL at +4. Frame prologue saved DE and HL below caller.
FrameBridge::
    ld hl,sp+4
    ld [hl],6
    inc hl
    ld [hl],0
    ld hl,sp+18
    ld a,[hl+]
    cp $fe
    jr nz,.other
    ld a,[hl]
    cp $17
    ret nz
    jr ReleaseCandidate
.other
    cp $59
    ret nz
    ld a,[hl]
    cp $1a
    ret nz
    jr ReleaseCandidate
IF DEF(GLYPH_DRAW)
MapScanBridge::
    ; Restore displaced E=$FF90 in saved DE. A is overwritten at $0c7a.
    ld hl,sp+6
    ldh a,[$ff90]
    ld [hl],a
    ldh a,[$ffbf]
    bit 6,a
    ret z
    ld hl,sp+14
    ld a,[hl+]
    cp LOW(MapExit)
    ret nz
    ld a,[hl]
    cp HIGH(MapExit)
    ret nz
    ; Start the native 9-row redraw behind the beam, ahead of next frame.
.scan
    ldh a,[$ff40]
    bit 7,a
    ret z
    ldh a,[$ff44]
    cp 35
    jr nz,.scan
    ret
ENDC
MapBridge::
    ld hl,sp+4
    ld [hl],$83
    inc hl
    ld [hl],$d0
ReleaseCandidate::
IF DEF(RESIDENT_PROBE)
    ldh a,[$ffbf]
    bit 6,a
    ret z
ResidentBoundary::
IF DEF(CYCLE_PROBE)
    push bc
    push de
    and 63
    ld l,a
    ld h,0
    ld de,RestoreEnds-1
    add hl,de
    ld a,[hl]
    swap a
    ld b,a
    and $f0
    ld c,a
    ld a,b
    and $0f
    or $80
    ld b,a
    jp RestoreStart
ELSE
    jr ResidentBoundary
ENDC
ResidentFault::
    jr ResidentFault
ResidentColumn::
    ; Replace saved AF from ColumnCheck with a second return to the
    ; native paired writer. The original $1771 continuation stays intact.
    ld hl,sp+16
    ld a,[hl+]
    cp $71
    jr nz,ResidentFault
    ld a,[hl]
    cp $17
    jr nz,ResidentFault
IF DEF(DRAW_BATCH)
    INCLUDE "batch_column.asm"
ELSE
IF DEF(DRAW_ID)
    ; Saved DE is the native row and column, not the source character.
    ld hl,sp+6
    ld a,[hl+]
    ld c,a
    ld a,[hl]
    cp 1
    jr nz,.body
    ld a,c
    cp DRAW_HEAD
    jr nc,ResidentFault
    jr .index
.body
    cp 3
    jr nz,ResidentFault
    ld a,c
    cp DRAW_BODY
    jr nc,ResidentFault
    add DRAW_HEAD
.index
    add a
    ld e,a
    ld d,0
    ld hl,DrawPairs
    add hl,de
    ld a,[hl+]
    ld c,[hl]
    ld hl,sp+9
    ld [hl],a
    inc hl
    inc hl
    ld [hl],c
ELSE
    ld hl,sp+9
    ld [hl],$80
    inc hl
    inc hl
    ld [hl],$81
ENDC
    inc hl
    ld [hl],LOW(GatewayEnd-1)
    inc hl
    ld [hl],0
    inc hl
    ld [hl],$0c
    inc hl
    ld [hl],$18
ENDC
ENDC
    ret
ENDC
IF DEF(LOAD_PROBE) || DEF(COLUMN_PROBE)
    INCLUDE "probe_group.asm"
ENDC
RuntimeEnd::
