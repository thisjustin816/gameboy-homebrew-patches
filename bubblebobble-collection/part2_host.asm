; Bubble Bobble Part 2 host: cross-mode calls, logical jumps, palettes.
; Mode R: code in real ROM0, the game's current upper bank mapped at $4000, exactly as on the MBC1 original.
; Mode V: rarely run fixed-bank code, executed from the relocated copy of bank 0 mapped at $4000.
DEF V0    EQU $60
DEF HB    EQU $A8
DEF TA    EQU $FF00+HB+0
DEF TL    EQU $FF00+HB+1
DEF TH    EQU $FF00+HB+2
DEF JT    EQU $FF00+HB+3
DEF MODE  EQU $FF00+HB+6
DEF SBG   EQU $FF00+HB+7
DEF SO0   EQU $FF00+HB+8
DEF SO1   EQU $FF00+HB+9
DEF BANKV EQU $CE73
DEF ROMB  EQU $2100

MACRO map_logical
    ld a,[BANKV]
    set 5,a
    set 6,a
    ld [ROMB],a
ENDM
MACRO take_target
    ldh [TA],a
    ld a,l
    ldh [TL],a
    ld a,h
    ldh [TH],a
    pop hl
    ld a,[hl+]
    ldh [JT+1],a
    ld a,[hl]
    ldh [JT+2],a
    ldh a,[TL]
    ld l,a
    ldh a,[TH]
    ld h,a
ENDM

bb2_r2v::
    take_target
bb2_r2v_go:
    ld a,V0
    ldh [MODE],a
    ld [ROMB],a
    ldh a,[TA]
    call JT
    ldh [TA],a
    ld a,0
    ldh [MODE],a
    map_logical
    ldh a,[TA]
    ret

bb2_v2r::
    take_target
    ld a,0
    ldh [MODE],a
    map_logical
    ldh a,[TA]
    call JT
    ldh [TA],a
    ld a,V0
    ldh [MODE],a
    ld [ROMB],a
    ldh a,[TA]
    ret

; JP HL where HL can be a fixed-bank address of the original.
bb2_jphl::
    bit 6,h
    jr z,.low
    jp hl
.low:
    ldh [TA],a
    ld a,h
    cp $03
    jr nz,.rare
    ld a,l
    cp $90
    ldh a,[TA]
    jp z,R_0390
.rare:
    ld a,l
    ldh [JT+1],a
    ld a,h
    set 6,a
    ldh [JT+2],a
    jr bb2_r2v_go

; LD A,[HL+] / LD H,[HL] / LD L,A where HL can be a fixed-bank address of the original.
bb2_peekw::
    bit 6,h
    jr nz,.up
    ld a,V0
    ldh [MODE],a
    ld [ROMB],a
    set 6,h
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld a,0
    ldh [MODE],a
    map_logical
    ld a,l
    ret
.up:
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ret

; LD A,[HL] and LD A,[DE] from the game's upper bank, for code running in mode V.
bb2_peek_hl::
    map_logical
    ld a,[hl]
    jr bb2_peeked
bb2_peek_de::
    map_logical
    ld a,[de]
bb2_peeked:
    ldh [TA],a
    ld a,V0
    ld [ROMB],a
    ldh a,[TA]
    ret

; The VBlank handler's graphics copy: C bytes, B = 0. Faster than the original's loop, which only just fits in VBlank.
bb2_copy_c::
    ld a,[hl+]
    ld [de],a
    inc de
    dec c
    jr nz,bb2_copy_c
    xor a
    ret

; LD [$2100],A with A the original's bank number.
bb2_setb::
    set 5,a
    set 6,a
    ld [ROMB],a
    res 5,a
    res 6,a
    ret

; Once a frame, after the VBlank handler: bring the color palettes in line with BGP, OBP0, OBP1 and the BG enable bit.
MACRO pal_poll
    ldh a,[$FF40]
    rrca
    ld a,0
    jr nc,.off
    ldh a,[$FF47]
.off:
    ld b,a
    ldh a,[SBG]
    cp b
    call nz,bb2_pal_bg
    ldh a,[$FF48]
    ld b,a
    ldh a,[SO0]
    cp b
    call nz,bb2_pal_o0
    ldh a,[$FF49]
    ld b,a
    ldh a,[SO1]
    cp b
    call nz,bb2_pal_o1
ENDM
MACRO in_blank       ; give up until the next frame unless there is time before the next line is drawn
    ldh a,[$FF44]
    cp 144
    ret c
    cp 153
    ret nc
ENDM
bb2_pal_bg:
    in_blank
    ld a,b
    ldh [SBG],a
    ld c,$68
    jr bb2_pal0
bb2_pal_o1:
    in_blank
    ld a,b
    ldh [SO1],a
    ld a,$88
    jr bb2_palo
bb2_pal_o0:
    in_blank
    ld a,b
    ldh [SO0],a
    ld c,$6A
bb2_pal0:
    ld a,$80
    jr bb2_palw
bb2_palo:
    ld c,$6A
bb2_palw:
    ldh [c],a
    inc c
    ld e,4
.color:
    ld a,b
    and 3
    add a
    add LOW(bb2_grays)
    ld l,a
    ld h,HIGH(bb2_grays)
    ld a,[hl+]
    ldh [c],a
    ld a,[hl]
    ldh [c],a
    srl b
    srl b
    dec e
    jr nz,.color
    ret

; Wait for line $91 to turn the screen off. The original tests for that line alone; with its interrupts on, a VBlank handler
; that runs a little longer here could skip over it every time.
bb2_wait_off::
    ldh a,[$FF44]
    cp $91
    ret z
    jr nc,bb2_wait_off
.line:
    ldh a,[$FF44]
    cp $91
    jr c,.line
    ret

; [HL] = [DE] - B, 39 times, from $C2DA or $C2B2: DE can only leave its page before the last one.
bb2_shift39::
    ld c,3
.loop:
FOR N,13
    ld a,[de]
    sub b
    ld [hl+],a
IF N==11
    inc de
ELSE
    inc e
ENDC
ENDR
    dec c
    jr nz,.loop
    ret

INCLUDE "part2_sprites.asm"

; Logic is done: clear the in-logic flag as the original does at $0211, then let order69.asm put the sprites in
; left-to-right order. A VBlank handler that comes in the middle goes back to that bank through MODE.
DEF ORDER EQU V0+9
bb2_logic_done::
    xor a
    ld [$CE72],a
    ld a,$C0
    ldh [$FF81],a
    ldh a,[$FF91]            ; the next frame is already due
    and a
    ret nz
    ld hl,$DBF0
    ld a,[hl]
    ld [hl],0
    and a
    ret z
    ld a,ORDER
    ldh [MODE],a
    ld [ROMB],a
    call $4000
    ld a,0
    ldh [MODE],a
    map_logical
    ret
