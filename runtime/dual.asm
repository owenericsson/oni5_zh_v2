DEF DUAL_EMPTY EQU 1
INCLUDE "combined.asm"
SECTION "Page wait", ROM0[$18c1]
PageWait::
    call TransferWait
PageWaitEnd::
