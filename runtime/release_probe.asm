DEF RELEASE_PROBE EQU 1
INCLUDE "column_probe.asm"

SECTION "FrameExit", ROM0[$1bae]
FrameExit::
    call Gateway
FrameExitEnd::
SECTION "MapExit", ROM0[$1bd5]
MapExit::
    call Gateway
MapExitEnd::
