; What the color patch adds to the game itself: calls to the color bank (bb1color.asm) from bank 0, the scene marks in bank 2, and
; the pieces of the game's transfers that need palettes. Assembled with the game's own addresses and laid over it by patch.py.
;
; On a Game Boy, only the sprite table is different, and GRAY_BANK draws it.

DEF ROM_BANK  EQU $2100
DEF H_BANK    EQU $FFD6          ; the bank the game had selected, for color_tiles. The game never uses this byte.
DEF H_SPEED   EQU $FF4D          ; $FF on a Game Boy
DEF STACK     EQU $CCF0          ; bb1color.asm puts other memory where the game's stack is
DEF OLD_SP    EQU $CCFE
DEF NEXT_SCENE EQU $CCF2
DEF QUEUE     EQU $DD00          ; tiles for VBlank: a count, the address, that many tiles, up to a count of 0
DEF WRITER_END EQU $031A         ; the end of the game's queue writer, which empties the queue
DEF ID_1      EQU $404A          ; the low three bits of these two bytes, XORed, are the number of the game's bank
DEF ID_2      EQU $4B14
DEF DMA_PAGE  EQU $FF81          ; in the sprite DMA routine: the table's address

; Functions of the color bank. The ones before F_QUEUE are in bb1color.asm.
DEF F_BUILD   EQU 0
DEF F_TILES   EQU 1
DEF F_REGISTERS EQU 3
DEF F_SCREEN  EQU 4
DEF F_BUILD_BOSS EQU 5
DEF F_ORDER   EQU 6
DEF F_QUEUE   EQU 8
DEF F_BLOCKS  EQU 9
DEF F_ONE     EQU 10
DEF F_PAIR    EQU 11
DEF F_TWO     EQU 12
DEF F_FIRST   EQU 13           ; clears the color bank's variables, and sets double speed

SECTION "rst order",ROM0[$0010]
    jp order_sprites
screen_on:                       ; $01E2
    push bc
    ld c,F_SCREEN
    call color_only
    pop bc
    ldh a,[$FF40]
    or $80
    ret
ASSERT @ <= $0020
SECTION "rst bgp",ROM0[$0020]
    ldh [$FF47],a
    jr palettes
SECTION "rst obp0",ROM0[$0028]
    ldh [$FF48],a
    jr palettes
SECTION "rst obp1",ROM0[$0030]
    ldh [$FF49],a
    jr palettes

SECTION "small",ROM0[$0095]
palettes:                        ; keeps all registers and flags
    push af
    push bc
    ld c,F_REGISTERS
    call color_only
    pop bc
    pop af
    ret
; Function C, if this is a Game Boy Color. Keeps DE and HL.
color_only:
    ldh a,[H_SPEED]
    inc a
    ret z
    push de
    push hl
    call far
    pop hl
    pop de
    ret
; $0177: before the game starts
start:
    ld c,F_FIRST
    call color_only
    jp $01F2
ASSERT @ <= DRAW_TILES

SECTION "home",ROM0[$0260]
; This takes the place of the game's two sprite table builders.
build_table:
    ld c,F_BUILD
    jr far
; Function C of the bank for this console, with a stack of its own. The game runs all its code with interrupts off. Clobbers all.
far:
    ld [OLD_SP],sp
    ld sp,STACK
    push hl
    ld a,[ID_1]
    ld hl,ID_2
    xor [hl]
    and 7
    pop hl
    ldh [H_BANK],a
    push af
    ldh a,[H_SPEED]
    cp $FF
    ld a,GRAY_BANK
    sbc 0
    ld [ROM_BANK],a
    call $4000
    pop af
    ld [ROM_BANK],a
    ld hl,OLD_SP
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld sp,hl
    ret
; $0C78: the tile queue and the sprite DMA
frame:
    ldh a,[H_SPEED]
    inc a
    jp z,DRAW_TILES
    pop hl
    ld c,F_QUEUE
    call far
    jp $0C7E
; End of the VBlank handler: put the sprites in order, if that is not done yet and the next frame is not due
order_sprites:
    ldh a,[DMA_PAGE]
    cp $CC
    ret z
    ldh a,[$FF0F]
    rrca
    ret c
    ld c,F_ORDER
    jp color_only
ASSERT @ <= $02B8
SECTION "boss table",ROM0[$02B8]
    ld c,F_BUILD_BOSS
    jp far
; $021E: copy BC bytes from HL to DE
copy:
    push bc
    ld a,b                       ; B = blocks of 32 bytes. No copy has 8 KB.
    ld b,c
REPT 3
    sla b
    rla
ENDR
    ld b,a
    ld c,F_TILES
    call color_only
    pop bc
.loop:
    ld a,[hl+]
    ld [de],a
    inc de
    dec bc
    ld a,b
    or c
    jr nz,.loop
    ret
; The game's waits for the first line of VBlank before it copies graphics. Return with no carry.
wait_blocks:                     ; $171F: B blocks from DE to HL
    ld c,F_BLOCKS
    jr wait
wait_two:                        ; $17BB: two blocks from DE to HL
    ld c,F_TWO
    jr wait
wait_one:                        ; $1763: from HL to DE, and from [$FFAF] to the next tiles
    ld c,F_ONE
    jr wait
wait_pair:                       ; $17E7: from HL to DE, and from [$FFA1]
    ld c,F_PAIR
wait:
    push bc
    call color_only
    pop bc
.line:
    ldh a,[$FF44]
    cp $91
    jr c,.line
    ret
ASSERT @ <= $02F3

; The scene marks
SECTION "scenes",ROMX[$7AA9],BANK[2]
MACRO scene                      ; \1 number, \2 routine
scene_\2:
    ld a,\1
    ld [NEXT_SCENE],a
    jp $\2
ENDM
scenes::
    scene 1,4242
    scene 2,5201
    scene 3,6444
    scene 4,6788
    scene 4,75D5
scenes_end::

; The color bank's entry and the functions that need the game's own addresses. WRAM bank 2 is at $D000 for all of them.
SECTION "color entry",ROMX[$4000],BANK[COLOR_BANK]
entry:
    ld a,2
    ldh [$FF70],a
    call .function
    ld a,1
    ldh [$FF70],a
    ret
.function:
    ld a,c
    cp F_QUEUE
    jp c,COLOR                   ; bb1color.asm
    jr z,queue
    cp F_ONE
    jr c,.blocks
    jr z,.one
    cp F_PAIR
    jr z,.pair
    cp F_TWO
    jr z,.two
; F_FIRST
    call COLOR
; Double speed makes up for the colors and the sprite ordering. The game takes its time from the LCD.
    ldh a,[H_SPEED]
    rlca
    ret c
    ldh a,[$FFFF]
    ld b,a
    xor a
    ldh [$FFFF],a
    ld a,$30
    ldh [$FF00],a
    ld a,1
    ldh [H_SPEED],a
    stop
    ld a,b
    ldh [$FFFF],a
    ret
.two:
    ld b,2
; Palettes for B blocks of 32 bytes that go from DE to HL. Then the sprite order, because the copy takes VBlank's start.
.blocks:
    ld a,d
    ld d,h
    ld h,a
    ld a,e
    ld e,l
    ld l,a
    jr .last
.one:
    ld bc,$FFAF
    jr .both
.pair:
    ld bc,$FFA1
.both:                           ; one block from HL to DE, and one from the address at BC to the next two tiles
    push de
    push bc
    ld b,1
    call COLOR_TILES
    pop hl
    pop de
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld a,e
    add 32
    ld e,a
    ld b,1
.last:
    call COLOR_TILES
    ldh a,[$FF44]
    cp 144
    ret nc
    ldh a,[DMA_PAGE]
    cp $CC
    ret z
    ldh a,[$FF0F]                ; the next frame is already due
    rrca
    ret c
    jp COLOR_ORDER

; The tile queue and the sprite DMA. The tiles go first when VBlank has just started. After that the picture is about to begin,
; and they wait for the LCD.
queue:
    ld a,1
    ldh [$FF70],a
    ldh a,[$FF44]
    sub 144
    cp 4
    push af
    call nc,.dma
    ld de,QUEUE
.run:
    ld a,[de]
    and a
    jr z,.drawn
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
    jr .run
.drawn:
    pop af
    call c,.dma
    ld a,[QUEUE]
    and a
    call nz,COLOR_MAP
    xor a
    jp WRITER_END
.dma:
    call $FF80
    ld a,$C0                     ; the next table starts out in the game's own order
    ldh [DMA_PAGE],a
    ret
