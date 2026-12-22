; What the color patch adds to Part 2 itself: calls to the color bank from bank 0, and in that bank the sprite order and the game's
; original speed. Assembled with the game's own addresses and laid over it by colorize.py. Nothing here runs on a Game Boy.
;
; The processor runs at double speed, so that the colors take no time from the game. But the game often needs more than one frame for
; its logic, and that is part of how it plays. So the logic ends no earlier than it would at normal speed: twice the time it took,
; without the time for the colors. The timer measures that, in ticks of 64 cycles. The game does not use the timer.

DEF ROM_BANK  EQU $2100
DEF BANK_NOW  EQU $CE73          ; the game's bank number. A VBlank handler that comes during the logic maps this bank at its end.
DEF IN_LOGIC  EQU $CE72          ; not 0: a VBlank handler only plays sound
DEF JOBS      EQU $C102
DEF H_DIV     EQU $FF04
DEF H_TIMER   EQU $FF05
DEF H_REQUESTS EQU $FF0F
DEF TIMER_BIT EQU 4
DEF H_SPEED   EQU $FF4D          ; $FF on a Game Boy
DEF DMA_PAGE  EQU $FF81          ; in the sprite DMA routine: the table's address

; WRAM that the game clears at the start and never uses
DEF OBJECTS   EQU $DA80          ; from bb2color.asm: the palette of each pair of sprite tiles
DEF ORDER_PAGE EQU $DB           ; and $DC
DEF LINE_PAGE EQU $DD
DEF BEGAN     EQU $DBF0          ; ticks at the start of the frame, 0-3
DEF SPENT     EQU $DBF1          ; ticks that the colors took in this frame
DEF BEFORE    EQU $DBF3
DEF TABLE     EQU $CC00          ; the sprite table for the DMA
DEF FLASH     EQU 7              ; object palette for a boss that is hit

; Functions of the color bank
DEF F_LOGIC   EQU 0
DEF F_START   EQU 1
DEF F_BOOT    EQU 2
DEF F_GRAPHICS EQU 3
DEF F_MAP     EQU 4
DEF F_BLOCKS  EQU 5
DEF F_FRAME   EQU 6

INCLUDE "sprite_order.asm"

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
; $023F: the start of the VBlank handler
vblank:
    ldh a,[H_SPEED]
    inc a
    ld c,F_START
    call nz,far
    jp VBLANK_SCROLL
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
ASSERT @ <= $1A46

SECTION "color entry",ROMX[$4000],BANK[COLOR_BANK]
entry:
    ld a,c
    and a
    jp z,logic
    dec a
    jr z,.start
    dec a
    jr z,.boot
    call ticks
    ld a,l
    ld [BEFORE],a
    ld a,h
    ld [BEFORE+1],a
    call .color
    call ticks
    ld a,[BEFORE]
    ld e,a
    ld a,[BEFORE+1]
    ld d,a
    call subtract
    inc hl                       ; for the way here and back
    ld a,[SPENT]
    add l
    ld [SPENT],a
    ld a,[SPENT+1]
    adc h
    ld [SPENT+1],a
    ret
.color:
    ld a,c
    cp F_MAP
    jp c,COLOR_GRAPHICS
    jp z,COLOR_MAP
    cp F_FRAME
    jp c,COLOR_BLOCKS
    jp COLOR_FRAME

.start:
    ldh a,[H_REQUESTS]
    and ~TIMER_BIT
    ldh [H_REQUESTS],a
    ldh a,[H_DIV]
    and 3
    ld [BEGAN],a
    xor a
    ldh [H_TIMER],a
    ld [SPENT+1],a
    ld a,4                       ; the calls to this bank
    ld [SPENT],a
    ret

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
    ld a,4                       ; the timer counts every 256 cycles
    ldh [$FF07],a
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

; HL = ticks, 0-1023. Keeps BC and DE.
ticks:
    ldh a,[H_TIMER]
    ld h,a
    ldh a,[H_DIV]
    ld l,a
    ldh a,[H_TIMER]
    cp h
    jr nz,ticks
    ld a,l
    and 3
    ld l,a
    ld a,h
    rlca
    rlca
    ld h,a
    and $FC
    or l
    ld l,a
    ld a,h
    and 3
    ld h,a
    ret

; HL = ticks from DE to HL
subtract:
    ld a,l
    sub e
    ld l,a
    ld a,h
    sbc d
    and 3
    ld h,a
    ret

; The logic is done. The sprites go in left-to-right order, with their palettes, and then the time is made up.
logic:
    call ticks
    push hl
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
    jr nc,wait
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
wait:
    di
    call COLOR_FRAME             ; the logic may have turned the background or its palette off or on
    ei
    pop hl
    ldh a,[H_REQUESTS]
    and TIMER_BIT
    ret nz                       ; more than three frames at normal speed: a new screen
    ld a,[BEGAN]
    ld e,a
    ld d,0
    call subtract
    ld a,[SPENT]
    ld c,a
    ld a,[SPENT+1]
    ld b,a
    ld a,l
    sub c
    ld l,a
    ld a,h
    sbc b
    ld h,a
    ret c
    add hl,hl                    ; when it would end at normal speed
    push hl
    call ticks
    call subtract
    ldh a,[H_REQUESTS]
    and TIMER_BIT
    add h
    ld d,a
    ld e,l
    pop hl
    ld a,l
    sub e
    ld l,a
    ld a,h
    sbc d
    ld h,a
    ret c
.wait:
    ld a,h
    or l
    ret z
    dec hl
    ldh a,[H_DIV]
    ld b,a
.tick:
    ldh a,[H_DIV]
    cp b
    jr z,.tick
    jr .wait

crowded:
    carry_if_crowded LINE_PAGE
sort:
    sort_sprites ORDER_PAGE
    ret
ASSERT @ <= COLOR
