; What the color patch adds to Part 2 itself: calls to the color bank from bank 0, and in that bank the sprite order and a quicker
; check for objects that touch. Assembled with the game's own addresses and laid over it by colorize.py. Nothing here runs on a
; Game Boy.
;
; The processor runs at double speed. That pays for the colors, and it removes the slowdowns: the original often needs more than one
; frame for its logic, and at double speed that fits in one. The game takes its pace from VBlank, so nothing else gets faster.

DEF ROM_BANK  EQU $2100
DEF BANK_NOW  EQU $CE73          ; the game's bank number. A VBlank handler that comes during the logic maps this bank at its end.
DEF IN_LOGIC  EQU $CE72          ; not 0: a VBlank handler only plays sound
DEF JOBS      EQU $C102
DEF H_SPEED   EQU $FF4D          ; $FF on a Game Boy
DEF DMA_PAGE  EQU $FF81          ; in the sprite DMA routine: the table's address

; WRAM that the game clears at the start and never uses
DEF OBJECTS   EQU $DA80          ; from bb2color.asm: the palette of each pair of sprite tiles
DEF ORDER_PAGE EQU $DB           ; and $DC
DEF LINE_PAGE EQU $DD
DEF TOUCHING  EQU $DB18          ; the code of bb2touch.asm, which runs from there to save the bank switch
DEF TABLE     EQU $CC00          ; the sprite table for the DMA
DEF FLASH     EQU 7              ; object palette for a boss that is hit

; Functions of the color bank
DEF F_LOGIC   EQU 0
DEF F_BOOT    EQU 1
DEF F_GRAPHICS EQU 2
DEF F_MAP     EQU 3
DEF F_BLOCKS  EQU 4
DEF F_FRAME   EQU 5

INCLUDE "sprite_order.asm"
INCLUDE "bb2touch.asm"

; The jobs of the VBlank handler, one for each bit of JOBS, lowest first. This is shorter than the original code there, which makes
; up for the calls that a Game Boy goes through for nothing.
SECTION "jobs",ROM0[$0242]
jobs:
    ld a,[JOBS]
    and $3F
    jr z,.done
    ld hl,jobs
    push hl
    rrca
    jp c,$029C                   ; a graphics copy
    rrca
    jp c,$02BF                   ; map writes
    rrca
    jp c,$02E7
    rrca
    jp c,$0309
    rrca
    jp c,blocks
    jp $035D
.done:
    ldh a,[H_SPEED]
    inc a
    jr z,.joypad
    ld c,F_FRAME
    call far
.joypad:
    call $3EC7
    jr $0275
ASSERT @ <= $0275

SECTION "home",ROM0[$3F17]
; Function C, if this is a Game Boy Color
check:
    ldh a,[H_SPEED]
    inc a
    ret z
; Function C
far:
    ld a,COLOR_BANK
    ld [ROM_BANK],a
    call $4000
    ld a,[BANK_NOW]
    ld [ROM_BANK],a
    ret
; $02BB: a graphics copy
graphics:
    call $3FA5
    ld c,F_GRAPHICS
    jr check
; $02CF, $02F5, $0314, $031A: a list of map writes at DE
map:
    push de
    call $3FB8
    pop de
    ld c,F_MAP
    jr check
; 2x2 blocks in the map
blocks:
    call $031E
    ld c,F_BLOCKS
    jr check
ASSERT @ <= $3F76

SECTION "home 2",ROM0[$1A0B]
; $015C, with the LCD off
boot:
    call $3F96
    ld c,F_BOOT
    jp check
; $0211: the logic is done
logic_done:
    ldh a,[H_SPEED]
    inc a
    jr z,.end
    ld hl,BANK_NOW
    ld a,[hl]
    push af
    ld [hl],COLOR_BANK
    ld c,F_LOGIC
    call far
    pop af
    ld [BANK_NOW],a
    xor a
.end:
    ld [IN_LOGIC],a
    ret
; 1:$6D22: does an object touch another one?
touch:
    ldh a,[H_SPEED]
    inc a
    jp nz,TOUCHING
    jp $2653
ASSERT @ <= $1A46

SECTION "color entry",ROMX[$4000],BANK[COLOR_BANK]
entry:
    ld a,c
    and a
    jr z,logic
    cp F_MAP
    jp z,COLOR_MAP
    jr nc,.late
    dec a
    jr z,.boot
    jp COLOR_GRAPHICS
.late:
    cp F_FRAME
    jp c,COLOR_BLOCKS
    jp COLOR_FRAME

.boot:
    ld a,HIGH(TABLE)
    ldh [DMA_PAGE],a
    ld a,1                       ; palette 0 for both maps
    ldh [$FF4F],a
    ld hl,$9800
    ld b,8
    xor a
.clear:
    ld [hl+],a
    inc l
    dec l
    jr nz,.clear
    dec b
    jr nz,.clear
    ldh [$FF4F],a
    ld hl,touch_code
    ld de,TOUCHING
    ld b,touch_end-touch_code
.copy:
    ld a,[hl+]
    ld [de],a
    inc e
    dec b
    jr nz,.copy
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

; The logic is done. The sprites go in left-to-right order, with their palettes.
logic:
    ld hl,$C000
    ld b,40
.sprite:
    inc l
    inc l
    ld a,[hl+]
    scf                          ; an entry for each two tiles
    rra
    ld e,a
    ld d,HIGH(OBJECTS)
    ld a,[hl]
    and $F0
    bit 4,a
    jr z,.palette
    or FLASH
    jr .next
.palette:
    ld c,a
    ld a,[de]
    or c
.next:
    ld [hl+],a
    dec b
    jr nz,.sprite
    call crowded
    jr c,.as_listed              ; then the game's order decides which sprites the LCD drops
    call sort
.hide:
    ld a,e
    cp 160
    jr nc,.frame
    xor a
    ld [de],a
    ld a,e
    add 4
    ld e,a
    jr .hide
.as_listed:
    ld hl,$C000
    ld de,TABLE
    ld b,160
.copy:
    ld a,[hl+]
    ld [de],a
    inc e
    dec b
    jr nz,.copy
.frame:
    di
    call COLOR_FRAME             ; the logic may have turned the background or its palette off or on
    ei
    ret

crowded:                         ; carry if a line has more than 10 sprites
    carry_if_crowded LINE_PAGE
sort:
    sort_sprites ORDER_PAGE
    ret
touch_code:
    touching
touch_end:
ASSERT TOUCHING+touch_end-touch_code <= (ORDER_PAGE+1)<<8
ASSERT @ <= COLOR
