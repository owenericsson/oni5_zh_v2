; RGBDS. Fixed bank gateway, no WRAM allocation. The original bank switch
; updates the same shadow used by the music interrupt. Never modify IME.
SECTION "Event call", ROMX[$6e88], BANK[1]
EventCall::
    call EnterDialogue
EventCallEnd::

SECTION "Gateway", ROM0[$0061]
Gateway::
EnterDialogue::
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
Forward::
    jp $16f0
GatewayEnd::
ASSERT GatewayEnd <= $0080

SECTION "Runtime", ROMX[$4000], BANK[16]
Runtime::
Dispatch::
    ret
RuntimeEnd::
