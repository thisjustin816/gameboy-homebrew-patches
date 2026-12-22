; Draw every tile of a column when the VBlank handler starts late.
;
; The handler calls the tile queue writer (WRITER), then the sprite DMA. The
; queue holds up to 32 tiles, and a full one takes about 3 lines. When the
; handler starts late in VBlank, the writer runs into the picture, where the
; LCD ignores writes to video memory, and those tiles are missing until the
; column scrolls away. Item effect 37 does this.
;
; Called in place of WRITER, and leaves the work to it in the first lines of
; VBlank. An empty queue takes exactly as long as it does in WRITER: the
; handler goes on to change tiles close to the first line of the picture, so
; its timing shows. Otherwise this does the DMA first, then waits for the LCD
; before each tile, and goes on after the handler's own DMA call.
;
; The queue: a count, the address (low byte first), then that many tiles. A
; count of 0 ends it.

draw_tiles:
    ld a,(QUEUE)
    or a
    jp z,WRITER_END
    ldh a,($44)
    sub 144
    cp 4
    jp c,WRITER
    pop hl                  ; the return address: AFTER_DMA is used instead
    call DMA
    ld de,QUEUE
dt_entry:
    ld a,(de)
    or a
    jr z,dt_done
    inc e
    ld b,a
    ld a,(de)
    inc e
    ld l,a
    ld a,(de)
    inc e
    ld h,a
dt_tile:
    ldh a,($41)
    and 2
    jr nz,dt_tile
    ld a,(de)
    ld (hl+),a
    inc e
    dec b
    jr nz,dt_tile
    jr dt_entry
dt_done:
    call WRITER_END         ; empties the queue; A is 0
    jp AFTER_DMA
draw_tiles_end:
