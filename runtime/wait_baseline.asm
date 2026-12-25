; Opt-in link only. No caller discrimination, bank switch or VRAM write.
DEF WAIT_BASELINE EQU 1
INCLUDE "combined.asm"

IF DEF(WAIT_BASELINE)
; Compact Column occupies $00e0..$00fb. Its remaining four fill bytes
; are not available in FORWARD builds. Source: ff ff ff ff.
ASSERT ColumnEnd == $00fc
SECTION "Wait baseline read", ROM0[$00fc]
WaitBaselineRead::
    ldh a, [$ff88]
    and a
    ret
WaitBaselineReadEnd::
ASSERT WaitBaselineReadEnd == $0100

; Original f0 88 a7. CALL pushes $0d3b transiently. RET preserves Z.
; $0d3b..42 remain original, including the post-HALT loop to $0d3e.
SECTION "Wait baseline call", ROM0[$0d38]
WaitBaselineCall::
    call WaitBaselineRead
WaitBaselineCallEnd::
ASSERT WaitBaselineCallEnd == $0d3b
ENDC
