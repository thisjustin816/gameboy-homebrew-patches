; The game's check for one object touching another ($2653), which it makes for all 20 of them in two frames of every eight. The
; original works through six conditions for each pair and can take a quarter of a frame. This one compares the columns first, which
; rules out nearly every pair. Used by the color patch (bb2colorhome.asm) and by Bubble Bobble DX (part2.py).
;
; HL = an object at $C185, kept. It is compared with the ones after it. If one is within 7 pixels both ways, $C61E = which side it is
; on, and $C5F3 = 3. The original leaves its work at $C61F-$C621 too, which nothing reads.
; An object has a byte in each table: kind, 0 = none, bit 7 = in a bubble ($C185), state ($C24D), column ($C2C5), line ($C2ED).
MACRO touching
    ld a,l
    cp $85+19
    ret nc
    push hl
    ld h,$C2
    add $4D-$85
    ld l,a
    ld a,[hl]
    cp $78
    jr z,.none
    ld a,l
    add $C5-$4D
    ld l,a
    ld a,[hl+]
    ld [$CBBD],a
    sub 7
    ld d,a
    ld a,$C5+20
    sub l
    ld e,a                       ; how many objects come after it
    ld b,l
    ld a,l
    add $ED-$C5-1
    ld l,a
    ld a,[hl]
    ld [$CBBE],a
    ld l,b
.scan:
    ld a,[hl+]
    sub d
    cp 2*7+1
    jr c,.close
.next:
    dec e
    jr nz,.scan
.none:
    pop hl
    ret

.close:                          ; perhaps within 7 columns
    push hl
    ld a,l
    sub $C5-$4D+1
    ld l,a
    ld a,[hl]
    cp $78
    jr z,.no
    ld a,l
    add $85-$4D
    ld l,a
    dec h
    ld a,[hl]
    dec a
    cp $80-1
    jr nc,.no
    ld a,l
    add $C5-$85
    ld l,a
    inc h
    ld c,0                       ; bit 0: it is to the right, bit 7: it is below
    ld a,[$CBBD]
    sub [hl]
    jr nc,.columns
    cpl
    inc a
    inc c
.columns:
    cp 8
    jr nc,.no
    ld b,a
    ld a,l
    add $ED-$C5
    ld l,a
    jr nc,.same_page
    inc h
.same_page:
    ld a,[$CBBE]
    sub [hl]
    jr z,.level
    jr nc,.lines
    cpl
    inc a
    jr .below
.level:
    ld a,[hl]
    cp $E3
    ld a,0
    jr c,.lines
    inc a
.below:
    set 7,c
.lines:
    cp 8
    jr nc,.no
    cp b
    jr z,.beside
    jr c,.beside
    bit 0,c
    ld a,1
    jr .which
.beside:
    bit 7,c
    ld a,3
.which:
    jr nz,.found
    inc a
.found:
    ld [$C61E],a
    ld a,3
    ld [$C5F3],a
    pop hl
    jr .none
.no:
    pop hl
    jr .next
ENDM
