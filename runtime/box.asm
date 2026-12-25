INCLUDE "combined.asm"

; Isolated throughput control, not a release patch. All $1d7c callers.
; $1d58 computes the native row (including Y wrap); retain its high byte
; and the top three bits of L for X wrap. No bank or IME change.
SECTION "Box fill", ROM0[$1d7c]
BoxFill::
    push de
    push bc
    push af
    call $1d58
    pop af
    ld c, a
    ld a, l
    and $e0
    ld d, a
.wait:
    ldh a, [$ff41]
    and 2
    jr nz, .wait
    ld a, c
BoxWrite::
    ld [hl], a
    inc l
    ld a, l
    and $1f
    or d
    ld l, a
    dec b
    jr nz, BoxFill.wait
    ld l, d
    ld h, b
    pop bc
    pop de
    ld a, e
    add b
    ld e, a
    ret
    ds $1da2-@, 0
BoxFillEnd::
