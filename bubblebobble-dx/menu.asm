; Three-game cartridge: start-up, the title screen and the game menu.
; HRAM $FFD2-$FFD4 holds the running game's VBlank jump; none of the three games uses those bytes.
DEF VJUMP   EQU $FFD2
DEF CHOICE  EQU $C000            ; line of the menu: Part 1, Part 2, Classic
DEF LOADER  EQU $C100            ; the code for the title screen's bank runs from here, since it switches banks
DEF STACK   EQU $C002            ; the stack while title_frame reads colors with it
DEF HELD    EQU $C001
DEF DMA     EQU $FF80            ; sprite copy routine while the menu runs

SECTION "vblank",ROM0[$0040]
    jp VJUMP
SECTION "boot",ROM0[$0068]
boot::                       ; A = $11 on a Game Boy Color
    ld hl,VJUMP              ; Classic's own handler, until another game is chosen
    ld [hl],$C3
    inc l
    ld [hl],$E0
    inc l
    ld [hl],$02
    cp $11
    ld a,MENUBANK
    ld [$2000],a
    jp z,menu
    jp needs_color
start_game::                 ; A = ROM bank, HL = entry
    ld [$2000],a
    ld a,$11
    jp hl
boot_end::
SECTION "entry",ROM0[$0100]
    nop
    jp boot

SECTION "menu",ROMX[$4000],BANK[1]
; A Game Boy only gets a message. The writes to registers that it lacks do nothing.
needs_color:
    di
    ld sp,$FFFE
    call lcd_off
    call clear_video
    ld hl,message_tiles
    ld de,$8010              ; tile 0 stays blank
    ld b,LOW(message_map-message_tiles)     ; 0 for 256
ASSERT message_map-message_tiles<=256
.tiles:
    ld a,[hl+]
    ld [de],a
    inc de
    dec b
    jr nz,.tiles
    ld de,$9800+32*7
    ld b,96
.map:
    ld a,[hl+]
    ld [de],a
    inc de
    dec b
    jr nz,.map
    xor a
    ldh [$FF42],a
    ldh [$FF43],a
    ld a,%11100100
    ldh [$FF47],a
    ld a,%10010001
    ldh [$FF40],a
.stay:
    jr .stay

menu::
    di
    ld sp,$FFFE
    xor a
    ld [CHOICE],a
    ld [HELD],a
    call lcd_off
    call clear_video
    ld hl,dma_code
    ld bc,(dma_end-dma_code)<<8|LOW(DMA)
.dma:
    ld a,[hl+]
    ldh [c],a
    inc c
    dec b
    jr nz,.dma

    ld hl,load_title
    ld de,LOADER
    ld b,load_end-load_title
.loader:
    ld a,[hl+]
    ld [de],a
    inc de
    dec b
    jr nz,.loader
    ld hl,title_blocks
    call LOADER
    call change_speed        ; title_frame needs double speed
    ld a,%11000001
    ldh [$FF40],a
.title:
    call frame
    call LOADER+title_frame-load_title
    call keys
    ld a,b
    and $09
    jr z,.title
    call lcd_off
    call change_speed
    xor a                    ; the switch can leave the sound clock half a step off, which turning the sound off and on puts right
    ldh [$FF26],a
    ld a,$80
    ldh [$FF26],a
    ldh [$FF11],a            ; as the boot ROM leaves the registers. Classic reads one of them
    ld a,$F3
    ldh [$FF12],a
    ldh [$FF25],a
    ld a,$77
    ldh [$FF24],a
    ld hl,menu_blocks
    call load_blocks
    ld [CHOICE],a
    ld a,96                  ; the box is the window
    ldh [$FF4A],a
    ld a,7
    ldh [$FF4B],a
    call show
.loop:
    call frame
    call keys                ; B = newly pressed
    ld a,[CHOICE]
    ld c,a
    bit 7,b
    jr z,.no_down
    inc c
.no_down:
    bit 6,b
    jr z,.no_up
    dec c
.no_up:
    ld a,c
    cp 3
    jr c,.moved
    ld a,2                   ; past either end, the hand comes back at the other
    bit 7,c
    jr nz,.moved
    xor a
.moved:
    ld hl,CHOICE
    cp [hl]
    ld [hl],a
    call nz,show_soon
    ld a,b
    and $09
    jr z,.loop
.release:                    ; the game should not see this press
    call frame
    call keys
    ld a,[HELD]
    and a
    jr nz,.release

; Leave the machine as the boot ROM does, apart from the logo, then start the game.
    ld a,[CHOICE]            ; Part 1 is game 1, Part 2 is 2 and Classic is 0
    inc a
    cp 3
    jr c,.game
    xor a
.game:
    push af
    call lcd_off
    call clear_video
    ld a,1                   ; Part 2 leaves some of its maps blank: those tiles get the palette of its text
    ldh [$FF4F],a
    ld hl,$9800
.attributes:
    ld a,[CHOICE]
    dec a
    ld a,7
    jr z,.text
    xor a
.text:
    ld [hl+],a
    bit 5,h
    jr z,.attributes
    xor a
    ldh [$FF4F],a
    ldh [$FF42],a
    ldh [$FF4A],a
    ldh [$FF4B],a
    ld bc,(dma_end-dma_code)<<8|LOW(DMA)
.hram:
    ldh [c],a
    inc c
    dec b
    jr nz,.hram
    ld a,$91
    ldh [$FF40],a
    pop af
    ld b,a
    xor a
    ldh [$FF0F],a
    ld hl,$C000              ; WRAM
.ram:
    xor a
REPT 32
    ld [hl+],a
ENDR
    ld a,h
    cp $E0
    jr nz,.ram
    ld a,b                   ; each game has the SRAM bank with its number
    ld [$4000],a
    ld hl,VJUMP+1
    and a
    jr z,.classic
; Double speed for the two Game Boy games: it pays for the colors and the sprite ordering, and Part 2's logic fits in one frame.
; Both games take their pace from VBlank.
    call change_speed
    dec b
    jr z,.first
    ld a,LOW(BB2_VBLANK)
    ld [hl+],a
    ld [hl],HIGH(BB2_VBLANK)
    ld a,$C3                 ; Part 2's host state
    ldh [$FFAB],a
    xor a
    ldh [$FFAE],a
    inc a
    ldh [$FFAF],a
    ldh [$FFB0],a
    ldh [$FFB1],a
    ld a,$61
    ld hl,BB2_ENTRY
    jp start_game
.first:
    ld a,LOW(BB1_VBLANK)
    ld [hl+],a
    ld [hl],HIGH(BB1_VBLANK)
    ld a,$40
    ld hl,BB1_ENTRY
    jp start_game
.classic:
    ld a,1
    ld hl,$0150
    jp start_game

load_title:                  ; load_blocks for the title screen's bank. It can run from any address
    ld a,TITLEBANK
    ld [$2000],a
    call LOADER+load_blocks-load_title
    ld a,MENUBANK
    ld [$2000],a
    ret
; Show the title screen's colors during a frame, from the start of VBlank (hicolor.py). At double speed, a line leaves 142 cycles
; between two times that the LCD reads the palettes, and four of them take 112. They have to stay in step with the lines, so
; interrupts stay off, and halt waits for each HBlank.
title_frame:
    ld a,TITLEBANK
    ld [$2000],a
    ld [STACK],sp
    ld sp,title_colors
    ld hl,$FF69
    ld a,$80                 ; all eight palettes for the first line
    ldh [$FF68],a
    ld b,32
.first:
    pop de
    ld [hl],e
    ld [hl],d
    dec b
    jr nz,.first
    ld a,$80|32              ; from here on, the address goes round: 4-7, 0-3, and so on
    ldh [$FF68],a
    ld a,%00001000           ; HBlank
    ldh [$FF41],a
    ld a,%00000010
    ldh [$FFFF],a
    ld b,143
    xor a
    ldh [$FF0F],a
.line:
    halt
    nop
    ldh [$FF0F],a
REPT 16
    pop de
    ld [hl],e
    ld [hl],d
ENDR
    dec b
    jr nz,.line
    ldh [$FFFF],a
    ldh [$FF41],a
    ldh [$FF0F],a
    ld a,[STACK]
    ld l,a
    ld a,[STACK+1]
    ld h,a
    ld sp,hl
    ld a,MENUBANK
    ld [$2000],a
    ret
; Copy blocks to video memory: see menu_blocks. Returns A = 0
load_blocks:
    ld a,[hl+]
    cp $FF
    jr z,.done
    ldh [$FF4F],a
    ld a,[hl+]
    ld e,a
    ld a,[hl+]
    ld d,a
    ld a,[hl+]
    ld c,a
    ld a,[hl+]
    ld b,a
.copy:
    ld a,[hl+]
    ld [de],a
    inc de
    dec bc
    ld a,b
    or c
    jr nz,.copy
    jr load_blocks
.done:
    xor a
    ldh [$FF4F],a
    ldh [$FF43],a
    ret
load_end:
ASSERT load_end-load_title<256

; Show the chosen game's logo, colors and hand. All of it fits in one VBlank.
show_soon:
    push bc
    call frame
    call show
    pop bc
    ret
show:
    ld a,[CHOICE]
    add HIGH(menu_sprites)
    call DMA
    ld a,[CHOICE]
    ld c,a
    ld b,0
    ld hl,menu_scroll
    add hl,bc
    ld a,[hl]
    ldh [$FF42],a
    ld h,c                   ; colors: 128 bytes a game
    ld l,b
    srl h
    rr l
    ld bc,menu_colors
    add hl,bc
    ld c,$68
    call .eight
    ld c,$6A
    call .eight
    ld a,[CHOICE]            ; last, since the first time this turns the screen on, which closes the color memory
    dec a                    ; Part 2's logo shares the second map with the box
    ld a,%11100111
    jr nz,.map
    ld a,%11101111
.map:
    ldh [$FF40],a
    ret
.eight:
    ld a,$80
    ldh [c],a
    inc c
    ld b,16
.palette:
REPT 4
    ld a,[hl+]
    ldh [c],a
ENDR
    dec b
    jr nz,.palette
    ret

dma_code:
    ldh [$FF46],a
    ld a,40
.wait:
    dec a
    jr nz,.wait
    ret
dma_end:

change_speed:                ; from normal to double speed, or back
    xor a
    ldh [$FFFF],a
    ld a,$30
    ldh [$FF00],a
    ld a,1
    ldh [$FF4D],a
    stop
    ret

lcd_off:
    ldh a,[$FF40]
    rlca
    ret nc
.wait:
    ldh a,[$FF44]
    cp 145
    jr nz,.wait
    xor a
    ldh [$FF40],a
    ret

clear_video:                 ; both VRAM banks, sprites, background palettes to grays
    ld a,1
    ldh [$FF4F],a
    call .bank
    xor a
    ldh [$FF4F],a
    call .bank
    ld hl,$FE00
    ld b,160
.sprites:
    ld [hl+],a
    dec b
    jr nz,.sprites
    ld a,$80
    ldh [$FF68],a
    ld b,8
.palette:
    ld hl,grays
    ld c,8
.color:
    ld a,[hl+]
    ldh [$FF69],a
    dec c
    jr nz,.color
    dec b
    jr nz,.palette
    ret
.bank:
    ld hl,$8000
    xor a
.byte:
    ld [hl+],a
    bit 5,h
    jr z,.byte
    ret
grays:
    dw $7FFF,$56B5,$294A,$0000

frame:
    ldh a,[$FF44]
    cp 144
    jr z,frame
.wait:
    ldh a,[$FF44]
    cp 144
    jr nz,.wait
    ret

keys:                        ; HELD = down now, B = newly pressed; Down, Up, Left, Right, Start, Select, B, A
    ld a,$20
    ldh [$FF00],a
    ldh a,[$FF00]
    ldh a,[$FF00]
    cpl
    and $0F
    swap a
    ld b,a
    ld a,$10
    ldh [$FF00],a
REPT 6
    ldh a,[$FF00]
ENDR
    cpl
    and $0F
    or b
    ld b,a
    ld a,$30
    ldh [$FF00],a
    ld a,[HELD]
    ld c,a
    ld a,b
    ld [HELD],a
    xor c
    and b
    ld b,a
    ret

INCLUDE "menu_data.inc"
