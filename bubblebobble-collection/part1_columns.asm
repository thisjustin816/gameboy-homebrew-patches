; Part 1's VBlank handler calls its tile queue writer, then the sprite DMA. When the handler starts late in VBlank, a
; full column of tiles runs into the picture, where the LCD ignores writes to video memory. This runs in place of the
; writer. It leaves the early frames to the game's own code. In the late ones it does the DMA first, then waits for each
; tile's turn. Queue at $DD00: count, address low, address high, tiles; a count of 0 ends it.
DEF WRITER EQU $4301
DEF WRITER_END EQU $431A    ; empties the queue; A is 0
DEF AFTER_DMA EQU $4C7E     ; where the handler goes on after both calls

SECTION "Columns", ROMX[$40C6], BANK[1]
columns::
    ldh a,[$FF44]
    sub 144
    cp 4
    jp c,WRITER
    pop hl
    call HOST_DMA
    ld de,$DD00
.entry:
    ld a,[de]
    or a
    jr z,.done
    inc e
    ld b,a
    ld a,[de]
    inc e
    ld l,a
    ld a,[de]
    inc e
    ld h,a
.tile:
    ldh a,[$FF41]
    and 2
    jr nz,.tile
    ld a,[de]
    ld [hl+],a
    inc e
    dec b
    jr nz,.tile
    jr .entry
.done:
    call WRITER_END
    jp AFTER_DMA
columns_end::
    ASSERT columns_end <= $4100
