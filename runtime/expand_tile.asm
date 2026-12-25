; IME off throughout. BC,AF clobbered. Each STAT poll gates four writes.
ExpandTile::
    REPT 4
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
    ENDR
    ret
