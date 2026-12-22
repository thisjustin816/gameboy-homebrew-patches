; The first game's colors and its sprite table, in their own ROM bank. Used by the color patch (bb1colorhome.asm) and by the
; collection (part1.py). They call it with the stack at $CCF0, WRAM bank 2 at $D000 and interrupts off. HL, DE and B are
; arguments, C is the function.
;
; With GRAY defined, this is only the sprite table for a Game Boy, which has no palettes and no other WRAM banks. The game never
; uses $CC00-$CCFF, apart from clearing it first. ADDRESS is where the code goes.
;
; A sprite's palette goes with its graphics: color_tiles looks it up by where they are in the ROM when the game copies them. A
; background tile's palette depends on its number and the scene. The tables are from bb1color.py.
;
; WRAM bank 2. $D100-$D3FF belong to order.
DEF OBJECTS   EQU $D400          ; palette for each sprite tile; $D500, the same for sprites on the second object palette
IF DEF(GRAY)
DEF STARTS    EQU $CC10          ; sprites that start on each line, for lines that may be full. Line -15 must exist and be 0.
DEF BANDS     EQU $CCC2          ; sprites that start in each band of 8 lines. Bands -2 and -1 too.
ELSE
DEF STARTS    EQU $D600
DEF BANDS     EQU $D700
ENDC
DEF ROWS      EQU $D800          ; attributes for one map, on their way to video memory
; Bank 0, after the sorted sprite table. SCENE, the background's tables, is at $CCF1 (bb1color.py).
DEF DRAWN     EQU $CCF0          ; where the sprites at $C000 end
DEF NEXT      EQU $CCF2          ; the scene for the next time the screen goes on
DEF COLORED   EQU $CCF3          ; the round the block colors are for
DEF SPECIAL   EQU $CCF4          ; what is in object palette 7: 0 the green enemy, or the number of a boss
DEF BGP       EQU $CCF5          ; the last $FF47-$FF49
DEF OBP0      EQU $CCF6
DEF OBP1      EQU $CCF7
DEF FIRST     EQU $CCF8          ; the bubble that has the first claim on a place
DEF SKIPPED   EQU $CCF9          ; the first bubble left out of this frame, or 0
DEF COUNTED   EQU $CCFA          ; sprites in STARTS, * 4; $FF = STARTS is empty
DEF TRIES     EQU $CCFB          ; line counts left in this frame
DEF BUBBLE    EQU $CCFC          ; the first bubble in the game's list
DEF CROWDED   EQU $CCFD          ; not 0: a line may have more than 10 characters

DEF GAME_ROUND EQU $C200
DEF LINES     EQU 160
DEF SPRITES   EQU $C100          ; the game's own list: 18 for the characters, then 22 bubbles of two
DEF BUBBLES   EQU 4*18
DEF END       EQU 4*62
DEF BOSS_BUBBLES EQU 4*20         ; in boss rounds, 20 characters and 20 bubbles
DEF PER_LINE  EQU 10

MACRO wait_vram                  ; at least 20 cycles in which video and palette memory can be written
.wait\@:
    ldh a,[$FF41]
    and 2
    jr nz,.wait\@
ENDM

MACRO add_low                    ; A + the low byte of \1
    IF LOW(\1)
    add LOW(\1)
    ENDC
ENDM

SECTION "color",ROMX[ADDRESS],BANK[1]
color::
    ld a,c
    and a
    jp z,build
IF DEF(GRAY)
    cp 5
    jp z,build_boss
    ret
ELSE
    dec a
    jp z,color_tiles
    dec a
    jp z,color_map
    dec a
    jp z,color_registers
    dec a
    jp z,screen_on
    dec a
    jp z,build_boss
    dec a
    jp z,order
; Once, when the game starts
    ld a,$FF
    ld [COLORED],a
    ld [BGP],a
    ld [OBP0],a
    ld [OBP1],a
    xor a
    ld [SCENE],a
    ld [NEXT],a
    ld [SPECIAL],a
    ld [SKIPPED],a
    ld hl,OBJECTS
    ld b,4                       ; and STARTS and BANDS
.clear:
    ld [hl+],a
    inc l
    dec l
    jr nz,.clear
    dec b
    jr nz,.clear
    ret

; HL = graphics in the ROM or RAM, DE = where they go, B = blocks of 32 bytes. $FFD6 = the game's ROM bank
color_tiles::
    ld a,d
    and $F0
    cp $80                       ; sprites only
    ret nz
    ld a,h
    cp $80
    ret nc
    swap d                       ; E = tile
    swap e
    ld a,e
    and $0E
    ld e,a
    ld a,d
    and $F0
    or e
    ld e,a
    ld c,0
    bit 6,h
    jr z,.fixed
    ldh a,[$FFD6]
    and 7
    add a
    ld c,a
.fixed:                          ; HL = GRAPHICS + bank * 512 + (address / 32 & 511)
    ld a,l
    swap a
    rrca
    and 7
    ld l,a
    ld a,h
    add a
    add a
    add a
    or l
    ld l,a
    ld a,h
    ld h,HIGH(GRAPHICS)
    and $20
    jr z,.half
    inc h
.half:
    ld a,c
    add h
    ld h,a
.block:
    ld a,[hl+]
    push hl
    ld c,a
    swap a
    and $0F
    call .number
    ld d,HIGH(OBJECTS)+1
    ld [de],a
    inc e
    ld [de],a
    dec e
    ld a,c
    and $0F
    call .number
    ld d,HIGH(OBJECTS)
    ld [de],a
    inc e
    ld [de],a
    inc e
    pop hl
    dec b
    jr nz,.block
    ret
.number:                         ; kinds 7 and up share palette 7
    cp 7
    ret c
    sub 7
    ld hl,SPECIAL
    cp [hl]
    ld [hl],a
    ld a,7
    ret z
    push bc
    push de
    call special_palette
    ld a,$FF                     ; a boss has a background palette too
    ld [COLORED],a
    pop de
    pop bc
    ld a,7
    ret

; Palettes for the tile queue at $DD00: length, address, tiles, up to a 0
color_map::
    ld de,$DD00
    ld a,[SCENE]
    add HIGH(TILES)
    ld b,a
    ld a,1
    ldh [$FF4F],a
.run:
    ld a,1
    ldh [$FF70],a
    ld a,[de]
    and a
    jr z,.done
    push af
    inc e
    ld a,[de]
    inc e
    ld l,a
    ld a,[de]
    inc e
    ld h,a
    cp $98                       ; tiles, not a map
    jr c,.over
    pop af
.tile:
    push af
    ld a,[de]
    inc e
    ld c,a
    wait_vram
    ld a,[bc]
    ld [hl+],a
    pop af
    dec a
    jr nz,.tile
    jr .run
.over:
    pop af
    add e
    ld e,a
    jr .run
.done:
    xor a
    ldh [$FF4F],a
    ret

; Before the screen goes on: palettes for both maps
screen_on:
    ldh a,[$FF40]
    rlca
    ret c
    ld hl,NEXT
    ld a,[hl]
    ld [hl],0
    ld hl,SCENE
    cp [hl]
    ld [hl],a
    jr z,.same_scene
    ld a,$FF                     ; reload the palettes
    ld [COLORED],a
.same_scene:
    xor a                        ; a boss comes after its round's screen
    ld [SPECIAL],a
    call special_palette
    ld a,[SCENE]
    and a
    call nz,scene_sprites
    call scene_colors
    ld de,$9800
    call .map
    ld de,$9C00
.map:
    push de
    ld a,[SCENE]
    add HIGH(TILES)
    ld b,a
    ld hl,ROWS
.tile:
REPT 8
    ld a,[de]
    ld c,a
    ld a,[bc]
    ld [hl+],a
    inc e
ENDR
    jr nz,.tile
    inc d
    ld a,d
    and 3
    jr nz,.tile
    ld a,1
    ldh [$FF4F],a
    ld a,HIGH(ROWS)
    ldh [$FF51],a
    xor a
    ldh [$FF52],a
    ldh [$FF54],a
    pop de
    ld a,d
    ldh [$FF53],a
    ld a,1024/16-1
    ldh [$FF55],a
    xor a
    ldh [$FF4F],a
    ret

; A = scene. The scenes unpack their sprites, so their palettes are listed by tile: first, count, palette, up to a count of 0
scene_sprites:
    add a
    ld l,a
    ld h,0
    ld de,SCENE_SPRITES-2
    add hl,de
    ld a,[hl+]
    ld h,[hl]
    ld l,a
.range:
    ld a,[hl+]
    ld e,a
    ld a,[hl+]
    ld b,a
    and a
    ret z
    ld a,[hl+]
    ld c,a
.tile:
    ld a,c
    ld d,HIGH(OBJECTS)
    ld [de],a
    inc d
    ld [de],a
    inc e
    dec b
    jr nz,.tile
    jr .range

; The game wrote to $FF47-$FF49: apply the change of shades to the colors
color_registers:
    ld hl,BGP
    ldh a,[$FF47]
    cp [hl]
    jr z,.objects
    ld [hl],a
    call background_palettes
.objects:
    ld hl,OBP0
    ldh a,[$FF48]
    cp [hl]
    jr z,.second
    ld [hl],a
    ld b,a
    ld c,$6A
    ld a,$80
    ldh [c],a
    inc c
    ld d,7
    ld hl,OBJECT_PALETTES
    call shaded
.second:
    ld hl,OBP1
    ldh a,[$FF49]
    cp [hl]
    ret z
    ld [hl],a
    ld b,a
    ld a,[SPECIAL]
    and a
    jr nz,special_palette
    ld c,$6A                     ; the password screen's marker blinks
    ld a,$80+48
    ldh [c],a
    inc c
    ld d,1
    ld hl,OBJECT_PALETTES+48
    jp shaded
special_palette:
    ld a,[SPECIAL]
    ld b,$E4
    and a
    jr z,.plain
    push af
    ldh a,[$FF49]
    ld b,a
    pop af
.plain:
    add a
    add a
    add a
    add LOW(OBJECT_PALETTES+56)
    ld l,a
    ld h,HIGH(OBJECT_PALETTES+56)
    ld c,$6A
    ld a,$80+56
    ldh [c],a
    inc c
    ld d,1
    jr shaded

scene_colors:                    ; if the scene or the round is new
    ld a,[GAME_ROUND]
    ld hl,COLORED
    cp [hl]
    ret z
    ld [hl],a
background_palettes:
    ld a,[BGP]
    ld b,a
    ld c,$68
    ld a,$80
    ldh [c],a
    inc c
    ld a,[SCENE]
    ld l,a
    ld h,0
REPT 6
    add hl,hl
ENDR
    ld de,PALETTES
    add hl,de
    ld d,1
    call shaded
    push hl
    ld a,[GAME_ROUND]            ; palette 1: the blocks
    cp 100
    jr c,.round
    ld a,99
.round:
    rrca
    rrca
    rrca
    and $1F
    ld hl,BLOCK_COLORS
    add l
    ld l,a
    ld l,[hl]
    ld h,HIGH(BLOCK_COLORS)
    ld d,1
    call shaded
    pop hl
    ld de,8
    add hl,de
    ld d,4
    call shaded
    push hl
    ld a,[SPECIAL]
    and a
    jr z,.last
    ld hl,STATUE
.last:
    ld d,1
    call shaded
    pop hl
    ld de,8
    add hl,de
    ld d,1
; D palettes of four colors from HL to the palette memory at C. B says which shade each color has, as in $FF47.
shaded:
    ld a,b
    cp $E4
    jr nz,.change
.plain:
REPT 4
    wait_vram
    ld a,[hl+]
    ldh [c],a
    ld a,[hl+]
    ldh [c],a
ENDR
    dec d
    jr nz,.plain
    ret
.change:
    ld e,b
REPT 4
    call .color
ENDR
    ld a,l
    add 8
    ld l,a
    jr nc,.same_page
    inc h
.same_page:
    dec d
    jr nz,.change
    ret
.color:
    ld a,e
    rrc e
    rrc e
    and 3
    jr z,.white
    push hl
    add a
    add l
    ld l,a
    jr nc,.found
    inc h
.found:
    wait_vram
    ld a,[hl+]
    ldh [c],a
    ld a,[hl]
    ldh [c],a
    pop hl
    ret
.white:
    wait_vram
    ld a,$FF
    ldh [c],a
    ldh [c],a
    ret

ENDC
; The sprite table at $C000 from the game's list: every character, then as many whole bubbles as fit. The bubbles that do not
; fit get the first places in the next frame.
MACRO band                       ; \1 sprites at Y = A: count them where they start. Clobbers A and BC
    and $F8
    rrca
    rrca
    rrca
    add_low BANDS
    ld c,a
    ld b,HIGH(BANDS)
    ld a,[bc]
    add \1
    ld [bc],a
ENDM

MACRO finish                     ; the rest of a sprite, from X at DE
    ld a,[de]
    ld [hl+],a
    inc e
    ld a,[de]
    ld [hl+],a
IF DEF(GRAY)
    inc e
    ld a,[de]
    ld [hl+],a
ELSE
    ld c,a
    inc e
    ld a,[de]
    ld b,HIGH(OBJECTS)
    bit 4,a
    jr z,.first\@
    inc b
.first\@:
    and $F0
    ld [hl],a
    ld a,[bc]
    or [hl]
    ld [hl+],a
ENDC
ENDM

MACRO character                  ; at DE
    ld a,[de]
    dec a
    cp LINES-1
    jr nc,.hidden\@
    inc a
    ld [hl+],a
    band 1
    inc e
    finish
.hidden\@:
ENDM

build_boss:                      ; the same for boss rounds
    call start
    ld a,BOSS_BUBBLES
    ld [BUBBLE],a
    ldh a,[$FF93]
    rrca
    ld e,BOSS_BUBBLES-2
    jr nc,.backward
    ld e,2
.forward:
    ld a,[de]
    cp BLANK
    jr z,.next
    dec e
    dec e
    character
.next:
    ld a,e
    and $FC
    add 4+2
    ld e,a
    cp BOSS_BUBBLES
    jr c,.forward
    jp build.bubbles
.backward:
    ld a,[de]
    cp BLANK
    jr z,.next_back
    dec e
    dec e
    character
.next_back:
    ld a,e
    and $FC
    sub 2
    ld e,a
    jr nc,.backward
    jp build.bubbles

start:
IF !DEF(GRAY)
    ld a,[GAME_ROUND]
    ld hl,COLORED
    cp [hl]
    call nz,scene_colors
ENDC
    ld hl,BANDS
    xor a
REPT 24
    ld [hl+],a
ENDR
    ld [SKIPPED],a
    ld a,$FF
    ld [COUNTED],a
    ld a,11
    ld [TRIES],a
    ld hl,$C000
    ld d,HIGH(SPRITES)
    ret

build:
    call start
    ld a,BUBBLES
    ld [BUBBLE],a
    ldh a,[$FF93]                ; a line can have more than 10 characters, so the order alternates as in the game
    rrca
    jp nc,.backward
FOR N,18
    ld e,4*N
    character
ENDR
    jp .bubbles
.backward:
FOR N,18
    ld e,4*(17-N)
    character
ENDR
; Bands with more than 10 characters may have a line that does
.bubbles:
    ld a,l
    cp 4*PER_LINE+1
    ld a,0
    jp c,.few
    push hl
    ld hl,BANDS
    ld c,PER_LINE+1
    ld b,[hl]                    ; B, D and A: sprites that start in the last three
    inc l
    ld d,[hl]
    inc l
FOR N,LINES/8-2
    ld a,b
    add d
    add [hl]
    cp c
    jp nc,.crowded
    IF N % 2
    ld d,[hl]
    ELSE
    ld b,[hl]
    ENDC
    inc l
ENDR
    xor a
.crowded:
    pop hl
.few:
    ld [CROWDED],a
    ld d,HIGH(SPRITES)
    ld a,[BUBBLE]                ; FIRST is from the frame before, which may have had the other list
    ld e,a
    ld a,[FIRST]
    cp e
    jr c,.lowest
    ld e,a
.lowest:
    ld a,e
    ld [FIRST],a
.bubble:
    ld a,[de]
    ld b,a
    dec a
    cp LINES-1
    ld a,e
    jp nc,.first_hidden
    add 4
    ld e,a
    ld a,[de]
    cp b
    jp nz,.halves
    ld a,l
    cp 4*(PER_LINE-2)+1
    jp c,.place                  ; there is room on any line
    cp $A0-7
    jp nc,.skip
    push hl
    ld a,b
    and $F8
    rrca
    rrca
    rrca
    add_low BANDS
    ld l,a
    ld h,HIGH(BANDS)
    dec l
    dec l
REPT 3                           ; 8 lines: the sprites that start there or in the 16 lines before
    ld a,[hl]
    inc l
    add [hl]
    inc l
    add [hl]
    cp PER_LINE-1
    jp nc,.full
    dec l
ENDR
    pop hl
.place:                          ; second half first
    ld a,b
    ld [hl+],a
    push bc
    inc e
    finish
    pop bc
    ld a,b
    ld [hl+],a
    ld a,e
    sub 6
    ld e,a
    ld a,b
    band 2
    finish
    inc e                        ; to the second half's place, as for a bubble that is hidden
.next:
    ld a,e
    add 4
    cp END
    jr nz,.wrapped
    ld a,[BUBBLE]
.wrapped:
    ld e,a
    ld a,[FIRST]
    cp e
    jp nz,.bubble
    jr .end
.first_hidden:
    add 4
    ld e,a
    ld a,[de]
    dec a
    cp LINES-1
    jr nc,.next
    call single
    jr .next
.halves:                         ; halves on different lines
    dec e
    dec e
    dec e
    dec e
    call single
    inc e
    inc e
    inc e
    inc e
    ld a,[de]
    dec a
    cp LINES-1
    call c,single
    jr .next
.full:
    pop hl
    ld a,PER_LINE-2
    call lines_free
    jp nc,.place
.skip:
    ld a,[SKIPPED]
    and a
    jr nz,.next
    ld a,e
    sub 4
    ld [SKIPPED],a
    jr .next
.end:
    ld a,[SKIPPED]
    and a
    jr z,.keep_first
    ld [FIRST],a
.keep_first:
    ld a,l
    ld [DRAWN],a
    ld d,HIGH($C000)
; Hides the rest of the sprites, from L on in the page at D. Each takes 3 bytes of code.
hide:
    ld a,l
    cp $A0
    ret nc
    ld c,a
    srl a
    srl a
    ld b,a
    add a
    add b
    add LOW(.sprites)
    ld l,a
    ld a,HIGH(.sprites)
    adc 0
    ld h,a
    push hl
    ld h,d
    xor a
    ret
.sprites:
FOR N,40
    ld l,4*N
    ld [hl],a
ENDR
    ret

; One half at DE, if there is a place for it. Keeps DE.
single:
    ld a,l
    cp $A0-3
    ret nc
    push de
    ld a,[de]
    ld b,a
    ld a,PER_LINE-1
    call lines_free
    jr c,.none
    ld a,b
    ld [hl+],a
    band 1
    inc e
    finish
.none:
    pop de
    ret

; Carry if one of the lines B to B + 15 has more than A sprites. Keeps B, DE and HL. L = end of the sprites so far.
lines_free:
    ld c,a
    ld a,[TRIES]
    dec a
    scf
    ret z
    ld [TRIES],a
    push de
    push hl
    ld a,[COUNTED]
    ld e,a
    inc a
    jr nz,.count
    ld hl,STARTS
    ld e,LINES/8
.clear:
REPT 8
    ld [hl+],a
ENDR
    dec e
    jr nz,.clear
    ld e,a
.count:
    pop hl
    push hl
    ld d,HIGH($C000)
    ld h,HIGH(STARTS)
    ld a,e
    jr .counted
.sprite:
    ld a,l
    ldh [$FFEB],a
    ld a,[de]
    add_low STARTS
    ld l,a
    inc [hl]
    ldh a,[$FFEB]
    ld l,a
    ld a,e
    add 4
    ld e,a
.counted:
    cp l
    jr nz,.sprite
    ld [COUNTED],a
    ld a,b                       ; sprites on line B: those that start on B - 15 to B
    add_low STARTS
    sub 15
    ld l,a
    ld e,a
    ld d,h
    xor a
REPT 16
    add [hl]
    inc l
ENDR
    inc c
    cp c
    jp nc,.over
    push bc
    ld b,c
    ld c,a
REPT 15                          ; the next line loses the ones at DE and gains the ones at HL
    ld a,[de]
    inc e
    cpl
    inc a
    add c
    add [hl]
    inc l
    cp b
    jp nc,.over_later
    ld c,a
ENDR
    pop bc
    pop hl
    pop de
    and a
    ret
.over_later:
    pop bc
.over:
    pop hl
    pop de
    scf
    ret

IF !DEF(GRAY)
; The original runs in Game Boy mode, where the sprite further left is in front. In Game Boy Color mode the first one in the
; table is. Put the table at $C000 in left-to-right order at $CC00, and set the DMA routine's source page at $FF81 to that.
; With more than 10 characters on a line, the game's own order decides which ones are dropped, so it stays.
; $D100: the first sprite of each 8 columns, $D200: the sprite after each one. $FF is none.
order::
    ldh a,[$FF44]                ; this takes less than a line for each sprite
    cp 144
    jr nc,.time
    ld b,a
    ld a,[DRAWN]
    srl a
    srl a
    add b
    cp 136
    ret nc
.time:
    ld a,[CROWDED]
    and a
    call nz,overflow
    ret c
    ld hl,$D100
    ld a,$FF
REPT 24
    ld [hl+],a
ENDR
    ld e,$9C
.sprite:
    ld d,$C0
    ld a,[de]
    dec a
    cp LINES-1
    jr nc,.next
    inc e
    ld a,[de]
    dec e
    ld b,a
    rrca
    rrca
    rrca
    and $1F
    cp 24
    jr nc,.next                  ; right of the screen
    ld l,a
    ld h,$D1
    ld a,[hl]
    inc a
    jr z,.insert
.walk:                           ; HL = the link to sprite A - 1
    ld d,h
    ld c,l
    ld l,a
    ld h,$C0
    ld a,[hl]
    cp b
    jr nc,.before
    ld h,$D2
    dec l
    ld a,[hl]
    inc a
    jr nz,.walk
    jr .insert
.before:
    ld h,d
    ld l,c
.insert:
    ld c,[hl]
    ld [hl],e
    ld l,e
    ld h,$D2
    ld [hl],c
.next:
    ld a,e
    sub 4
    ld e,a
    jr nc,.sprite
    ld de,$CC00
    ld c,0
.column:
    ld h,$D1
    ld l,c
    ld a,[hl]
    inc a
    jr z,.column_done
.node:
    dec a
    ld l,a
    ld b,a
    ld h,$C0
REPT 3
    ld a,[hl+]
    ld [de],a
    inc e
ENDR
    ld a,[hl]
    ld [de],a
    inc e
    ld h,$D2
    ld l,b
    ld a,[hl]
    inc a
    jr nz,.node
.column_done:
    inc c
    ld a,c
    cp 24
    jr c,.column
    ld a,d
    ldh [$FF81],a
    ld l,e
    jp hide

; Carry if a line has more than 10 sprites, or if there is no time to find out
overflow:
    ldh a,[$FF44]
    cp 104
    jr c,.time
    cp 144
    ret c
.time:
    ld hl,$D300                  ; how the number of sprites changes at each line
    xor a
    ld c,22
.clear:
REPT 8
    ld [hl+],a
ENDR
    dec c
    jr nz,.clear
    ld de,$C09C
.sprite:
    ld a,[de]
    ld l,a
    dec a
    cp LINES-1
    jr nc,.hidden
    inc [hl]
    ld a,l
    add 16
    ld l,a
    dec [hl]
.hidden:
    ld a,e
    sub 4
    ld e,a
    jr nc,.sprite
    ld l,0
    ld b,LINES/8
    ld c,PER_LINE+1
    xor a
.line:
REPT 8
    add [hl]
    cp c
    ccf
    ret c
    inc l
ENDR
    dec b
    jr nz,.line
    and a
    ret

INCLUDE "bb1color.inc"
ENDC
