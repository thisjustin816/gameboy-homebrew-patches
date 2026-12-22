; Sprite order for a Game Boy game that runs as a Game Boy Color game. A Game Boy draws the sprite further left in front. A Game Boy
; Color draws the first one in the table in front.

; Put the sprites of the table at $C000 in left-to-right order at $CC00, without the ones off the screen. DE = the end of the new
; table. High bytes of two pages of memory: \1, the first sprite of each 8 columns, and \1 + 1, the sprite after each one. $FF is
; none.
MACRO sort_sprites
    ld hl,\1 << 8
    ld a,$FF
REPT 24
    ld [hl+],a
ENDR
    ld e,$9C
.sprite:
    ld d,$C0
    ld a,[de]
    dec a
    cp 160-1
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
    ld h,\1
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
    ld h,\1 + 1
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
    ld h,\1 + 1
    ld [hl],c
.next:
    ld a,e
    sub 4
    ld e,a
    jr nc,.sprite
    ld de,$CC00
    ld c,0
.column:
    ld h,\1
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
    ld h,\1 + 1
    ld l,b
    ld a,[hl]
    inc a
    jr nz,.node
.column_done:
    inc c
    ld a,c
    cp 24
    jr c,.column
ENDM

; Return with carry if a line has more than 10 of the sprites in the table at $C000. \1: the high byte of a page of memory, for how
; the number of sprites changes at each line.
MACRO carry_if_crowded
    ld hl,\1 << 8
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
    cp 160-1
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
    ld b,160/8
    ld c,10+1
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
ENDM
