; Part 2's colors, in their own bank. Used by the color patch (bb2colorhome.asm) and by Bubble Bobble DX (part2.py). ADDRESS is where
; the code goes. The game writes tiles and background maps only in its VBlank handler, so the
; handler calls color_graphics after a graphics copy and color_map or color_blocks after a map write. They look up
; palettes by where the graphics came from (bb2color.py). color_frame runs once a frame after the handler and
; keeps the palettes in line with BGP.
;
; WRAM $DA80: object palette for each pair of tiles. WRAM bank 2, open only in the handler: $D100, background palette
; for each map tile, $D200, attributes on the way to video memory, and $D300, the same as $D100 for the status panel,
; which the game draws before it copies the panel's graphics.
DEF OBJECTS   EQU $DA80
DEF TILES     EQU $D100
DEF ROW       EQU $D200
DEF PANEL     EQU $D300
DEF PAGE      EQU $D2F0          ; high byte of TILES or PANEL, for the map being written
DEF DRAWN     EQU $D240          ; the last list of 2x2 blocks: count, palette, addresses; count 0 = not in the map any more
DEF SET_NOW   EQU $DA7F          ; background palette set
DEF SHOWN     EQU $DA7E          ; what the palette memory holds: set * 4 + BGP state + 1, 0 = nothing yet
DEF JOB       EQU $C15C          ; the graphics copy: bank, bytes, destination, source
DEF VBK_      EQU $FF4F
DEF SVBK_     EQU $FF70

MACRO wait_vram                  ; at least 20 cycles in which video and palette memory can be written
.wait\@:
    ldh a,[$FF41]
    and 2
    jr nz,.wait\@
ENDM

SECTION "color",ROMX[ADDRESS],BANK[1]
; HL = the palette table's entry for the job's source, B = tiles, DE = first tile (0-383)
color_graphics::
    ld hl,JOB+4
    ld a,[hl+]
    ld h,[hl]
    ld l,a                       ; the source
    ld a,h
    cp $80
    jr c,.rom
    ld bc,RAM_TILES-($D000>>4)
    jr .entry
.rom:
    ld a,[JOB]
    sub 4
    ret c
    cp 4
    ret nc
    add a
    add a
    add HIGH(ROM_TILES-($4000>>4))
    ld b,a
    ld c,LOW(ROM_TILES-($4000>>4))
.entry:
REPT 4
    srl h
    rr l
ENDR
    add hl,bc
    ld a,[JOB+1]
    swap a
    and $0F
    ld b,a
    ld a,[JOB+2]
    ld e,a
    ld a,[JOB+3]
    and $1F
    ld d,a
REPT 4
    srl d
    rr e
ENDR
    ld a,d
    and a
    jr nz,.background
.object:                         ; sprites are 8x16: one entry for two tiles
    ld a,e
    scf
    rra
    ld c,a
    jr c,.odd
    ld a,[hl]
    and $0F                      ; bit 3 is the video memory bank
    push hl
    ld h,HIGH(OBJECTS)
    ld l,c
    ld [hl],a
    pop hl
.odd:
    inc hl
    inc e
    dec b
    jr nz,.object
    ld a,[JOB]
    cp 5
    jr z,.mighta
    cp 7
    ret nz
    ld a,[JOB+3]
    cp $8C
    ret c
; The letters, 64 bytes a frame. The game has just cleared the map for a page of text, with the blank tile of the last stage's
; background, whose palette need not be white. Each copy gives 64 blank places the text's palette, and later blanks get it too.
; The screen is white meanwhile.
    add $98-$8C                  ; the map has as many bytes as the letters
    ld h,a
    ld a,2
    ldh [SVBK_],a
    ld a,7
    ld [TILES],a
    ld a,1
    ldh [SVBK_],a
    ld a,[JOB+2]
    ld l,a
    ld b,64
.place:
    wait_vram
    ld a,[hl]
    and a
    jr nz,.taken
    inc a
    ldh [VBK_],a
    ld a,7
    ld [hl],a
    xor a
    ldh [VBK_],a
.taken:
    inc hl
    dec b
    jr nz,.place
    ret
.mighta:                         ; a second copy, if the source is in its graphics
    ld a,[JOB+4]
    sub LOW(MIGHTA)
    ld e,a
    ld a,[JOB+5]
    sbc HIGH(MIGHTA)
    ld d,a
    ret c
    ld hl,MIGHTA_CHANGES
    add hl,de
    ld d,h
    ld e,l
    ld a,e
    sub LOW(MIGHTA_END)
    ld a,d
    sbc HIGH(MIGHTA_END)
    ret nc
    jr second_copy
.background:
    ld a,2
    ldh [SVBK_],a
    ld d,HIGH(TILES)
    ld a,[JOB]
    cp 7
    jr nz,.tile
    ld a,7                       ; blank tiles for a page of text
.text:
    ld [de],a
    inc e
    dec b
    jr nz,.text
    ld a,1
    ldh [SVBK_],a
    ret
.tile:
    ld a,[hl+]
    ld c,a
    and $0F
    ld [de],a
    inc e
    dec b
    jr nz,.tile
    xor a
    ld [DRAWN],a
    ld a,c
    swap a
    and $0F
    jr nz,.set
    inc a                        ; these graphics go with any set
    ldh [SVBK_],a
    ret
.set:
    dec a
    ld c,a
    ld b,0
    ld hl,BLANKS                 ; tile 0 is in no graphics copy of its own
    add hl,bc
    ld a,[hl]
    ld [TILES],a
    ld a,1
    ldh [SVBK_],a
    ld a,c
    ld [SET_NOW],a
    ld a,[JOB]
    cp 6
    ret nz
    ld a,[JOB+5]
    cp $48
    ret nc
; The title's logo: bb2title.py
    add HIGH(TITLE_CHANGES-$4000)
    ld d,a
    ld a,[JOB+4]
    ld e,a
; A second copy of the job's tiles in video memory bank 1, with the bits at DE changed
second_copy:
    ld a,[JOB+1]
    ld b,a                       ; bytes
    ld a,[JOB+2]
    ld l,a
    ld a,[JOB+3]
    ld h,a
.copy:
    ld a,[de]
    inc de
    ld c,a
    wait_vram
    ld a,[hl]
    xor c
    ld c,a
    ld a,1
    ldh [VBK_],a
    ld a,c
    ld [hl+],a
    xor a
    ldh [VBK_],a
    dec b
    jr nz,.copy
    ret

; DE = a list of map writes: address (high, low), count - 1 and kind in bits 6 and 7, tiles; a zero ends it
color_map::
    ld a,2
    ldh [SVBK_],a
    ld a,1
    ldh [VBK_],a
.next:
    ld a,[de]
    and a
    jp z,.end
    inc de
    ld h,a
    ld a,[de]
    ld l,a
    inc de
    ld a,[de]
    inc de
    ld c,a
    and $3F
    inc a
    ld b,a
    ld a,h                       ; only video memory has palettes: anything else goes to closed SRAM
    sub $80
    cp $20
    jr c,.vram
    ld h,$A0
.vram:
    ld a,h
    cp $9C                       ; the status panel's map
    ld a,HIGH(PANEL)
    jr nc,.panel
    xor a
    ld [DRAWN],a
    ld a,HIGH(TILES)
.panel:
    ld [PAGE],a
    bit 7,c
    jp nz,.column
    bit 6,c
    jp nz,.fill
    ldh a,[$FF44]                ; with enough of VBlank left, up to 32 tiles need no waiting
    sub 144
    cp 6
    jp nc,.waiting
    ld a,b
    cp 33
    jp nc,.waiting
    add a
    add a
    add b
    cpl
    inc a
    add LOW(.fast_end)
    ld c,a
    ld a,HIGH(.fast_end)-1
    adc 0
    ld b,a
    push bc
    ld a,[PAGE]
    ld b,a
    ret                          ; into the last B copies of the loop
REPT 32
    ld a,[de]
    inc de
    ld c,a
    ld a,[bc]
    ld [hl+],a
ENDR
.fast_end:
    jp .next
.waiting:
    ld a,b
    cp 16
    jp nc,.long
    push bc
    ld a,[PAGE]
    ld b,a
.tile:
    ld a,[de]
    inc de
    ld c,a
    wait_vram
    ld a,[bc]
    ld [hl+],a
    pop bc
    dec b
    jp z,.next
    push bc
    ld a,[PAGE]
    ld b,a
    jr .tile
.fill:
    call .palette
.fill1:
    wait_vram
    ld a,c
    ld [hl+],a
    dec b
    jr nz,.fill1
    jp .next
.column:
    bit 6,c
    jr nz,.column_fill
.down:
    call .palette
    call .put_down
    jr nz,.down
    jp .next
.column_fill:
    call .palette
.down_fill:
    call .put_down
    jr nz,.down_fill
    jp .next
.end:
    xor a
    ldh [VBK_],a
    inc a
    ldh [SVBK_],a
    ret
.palette:                        ; C = palette of the tile at DE
    push hl
    ld a,[PAGE]
    ld h,a
    ld a,[de]
    inc de
    ld l,a
    ld c,[hl]
    pop hl
    ret
.put_down:
    wait_vram
    ld [hl],c
    ld a,l
    add 32
    ld l,a
    jr nc,.same_page
    inc h
.same_page:
    dec b
    ret
.long:                           ; into ROW first, then 16 bytes at a time
    push hl
    push bc
    ld hl,ROW
    ld c,b
.look_up:
    ld a,[de]
    inc de
    push de
    ld e,a
    ld a,[PAGE]
    ld d,a
    ld a,[de]
    pop de
    ld [hl+],a
    dec c
    jr nz,.look_up
    pop bc
    pop hl
    push de
    ld de,ROW
    ld a,l
    and $0F
    jr nz,.single
    ld a,h
    ldh [$FF53],a
    ld a,l
    ldh [$FF54],a
    ld a,d
    ldh [$FF51],a
    ld a,e
    ldh [$FF52],a
.block:
    ld a,b
    cp 16
    jr c,.rest
.drawing:                        ; the start of a horizontal blank, or VBlank
    ldh a,[$FF44]
    cp 144
    jr nc,.go
.busy:
    ldh a,[$FF41]
    and 3
    jr z,.busy
.blank:
    ldh a,[$FF41]
    and 3
    jr nz,.blank
.go:
    xor a
    ldh [$FF55],a
    ld a,l
    add 16
    ld l,a
    jr nc,.same
    inc h
.same:
    ld a,e
    add 16
    ld e,a
    ld a,b
    sub 16
    ld b,a
    jr .block
.rest:
    and a
    jr z,.long_done
.single:
    wait_vram
    ld a,[de]
    ld [hl+],a
    inc e
    dec b
    jr nz,.single
.long_done:
    pop de
    jp .next

; The game's list at [$CE86]: a count, four tiles, then the address of each block of 2x2
color_blocks::
    ld hl,$CE86
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld a,[hl+]
    and a
    ret z
    ld b,a
    ld a,2
    ldh [SVBK_],a
    ld d,HIGH(TILES)
    ld e,[hl]
    ld a,[de]                    ; the four tiles of a block share a palette
    ld c,a
    ld de,4
    add hl,de
    push hl
    push bc
    ld de,DRAWN                  ; animated blocks stay where they are, and their palettes with them
    ld a,[de]
    cp b
    jr nz,.changed
    inc e
    ld a,[de]
    cp c
    jr nz,.changed
    inc e
.same:
REPT 2
    ld a,[de]
    cp [hl]
    jr nz,.changed
    inc e
    inc hl
ENDR
    dec b
    jr nz,.same
    pop bc
    pop hl
    jr .closed
.changed:
    pop bc
    pop hl
    xor a
    ld [DRAWN],a
    ld a,b
    cp 81
    jr nc,.draw
    push hl
    push bc
    ld de,DRAWN
    ld [de],a
    inc e
    ld a,c
    ld [de],a
    inc e
.keep:
REPT 2
    ld a,[hl+]
    ld [de],a
    inc e
ENDR
    dec b
    jr nz,.keep
    pop bc
    pop hl
.draw:
    ld a,1
    ldh [VBK_],a
.block:
    ld a,[hl+]
    ld e,a
    ld a,[hl+]
    push hl
    ld h,a
    ld l,e
    wait_vram
    ld a,c
    ld [hl+],a
    ld [hl],a
    ld de,31
    add hl,de
    wait_vram
    ld a,c
    ld [hl+],a
    ld [hl],a
    pop hl
    dec b
    jr nz,.block
    xor a
    ldh [VBK_],a
.closed:
    ld a,1
    ldh [SVBK_],a
    ret

color_frame::
    ldh a,[$FF40]                ; with bit 0 off a Game Boy shows white
    rrca
    ld b,1
    jr nc,.state
    inc b
    ldh a,[$FF47]
    cp $1B
    jr nz,.state
    inc b
.state:                          ; B = 1 white, 2 normal, 3 inverted
    ld a,[SET_NOW]
    ld c,a
    add a
    add a
    add b
    ld hl,SHOWN
    cp [hl]
    ret z
    ld e,[hl]
    ld [hl],a
    ld a,e
    and a
    call z,.first
    ld a,$80
    ldh [$FF68],a
    dec b
    jr z,.white
    ld l,c                       ; 64 bytes for each set
    ld h,0
REPT 6
    add hl,hl
ENDR
    ld de,PALETTES
    add hl,de
    dec b
    jr nz,.inverted
    ld bc,$1069
    jr copy_colors
.white:
    ld b,32
.white1:
    wait_vram
    ld a,$FF
    ldh [$FF69],a
    ldh [$FF69],a
    dec b
    jr nz,.white1
    ret
.inverted:
    ld c,8
.inverted1:
    ld de,6
    add hl,de
    ld b,4
.inverted2:
    wait_vram
    ld a,[hl+]
    ldh [$FF69],a
    ld a,[hl-]
    ldh [$FF69],a
    dec hl
    dec hl
    dec b
    jr nz,.inverted2
    ld de,10
    add hl,de
    dec c
    jr nz,.inverted1
    ret
.first:                          ; before the game's first graphics copy
    push bc
    di
    ld a,2
    ldh [SVBK_],a
    xor a
    ld [DRAWN],a
    ld hl,TILES
    ld a,7
.default:
    ld [hl],a
    inc h
    inc h
    ld [hl],a                    ; PANEL
    dec h
    dec h
    inc l
    jr nz,.default
    ld hl,RAM_TILES
    ld de,PANEL+$60
    ld b,$20
.panel:
    ld a,[hl+]
    ld [de],a
    inc e
    dec b
    jr nz,.panel
    ld a,1
    ldh [SVBK_],a
    ei
    ld a,$80
    ldh [$FF6A],a
    ld hl,OBJECT_PALETTES
    ld bc,$106B
    call copy_colors
    pop bc
    ret

copy_colors:                     ; B * 4 bytes from HL to the palette memory at C
    wait_vram
REPT 4
    ld a,[hl+]
    ldh [c],a
ENDR
    dec b
    jr nz,copy_colors
    ret

INCLUDE "bb2color.inc"
