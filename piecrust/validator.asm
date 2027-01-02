SECTION "Clue check", ROMX[$7900], BANK[1]
Check:
    push bc
    ld hl,$489d
    ld de,100
    ld a,[$c161]
    and a
    jr z,.ready
.seek
    add hl,de
    dec a
    jr nz,.seek
.ready
    ld de,$c0f8
    push hl
    push de
    ld b,10
.row
    push bc
    ld bc,1
    call Pair
    pop bc
    jr nz,.rowfail
    ld a,10
    call Advance
    dec b
    jr nz,.row
    pop de
    pop hl
    ld b,10
.col
    push bc
    ld bc,10
    call Pair
    pop bc
    jr nz,.fail
    inc hl
    inc de
    dec b
    jr nz,.col
    ld e,1
    pop bc
    ret
.rowfail
    pop de
    pop hl
.fail
    ld e,0
    pop bc
    ret
Advance:
    add l
    ld l,a
    jr nc,.noCarry
    inc h
.noCarry
    ld a,10
    add e
    ld e,a
    ret nc
    inc d
    ret
; Use the ten blank bits to index a collision-free class of ordered runs.
; The picture stores 0/1. On the board blank and X both compare below 2.
MACRO SIGNATURE
    ld de,0
    REPT 10
        ld a,[hl]
        cp \1
        rl e
        rl d
        add hl,bc
    ENDR
    ld hl,$7c00
    add hl,de
    ld a,[hl]
ENDM
Pair:
    push hl
    push de
    SIGNATURE 1
    pop hl
    push hl
    push af
    SIGNATURE 2
    ld b,a
    pop af
    pop de
    pop hl
    cp b
    ret
ValidatorEnd:
