; Runs from its own bank when the logic is done: put the sprites in left-to-right order.
; The originals run in Game Boy mode, where the sprite further left is in front; in Game Boy Color mode the first one in OAM is.
; build6 linked them; copy them in that order to $CC00, which the game doesn't use, and point the DMA routine there.
; Lines with more than 10 sprites need the game's own order, which decides which ones are dropped.
; $DBF1 = low byte of the end of the last copy, $DBF2 = last verdict on crowded lines (0 = none), $DBF4 = sprites * 4.
DEF OUT EQU $CC00
SECTION "order",ROMX[$4000],BANK[1]
order::
    call .lines_left         ; the copy takes up to 14 lines
    cp 15
    ret c
    ld hl,$C16D              ; sprites * 4 = first free slot from below + slots used from above
    ld a,[hl+]
    inc l
    sub [hl]
    add $9C
    ld [$DBF4],a
    ld c,a
    ld b,HIGH(OUT)
    ld de,$DB1F
.bucket:
REPT 4
    ld a,[de]
    dec e
    inc a
    jr nz,.found
ENDR
    jr .bucket
.found:
    dec a
    jr z,.copied             ; the zero at $DBFF
    ld l,a
    inc e
    ld a,$FF
    ld [de],a
    dec e
.sprite:
    ld h,$C0
    inc l
    inc l
REPT 3
    dec c
    ld a,[hl-]
    ld [bc],a
ENDR
    dec c
    ld a,[hl+]
    ld [bc],a
    ld h,$DC
    ld l,[hl]
    ld a,l
    inc a
    jr nz,.sprite
    jr .bucket
.copied:
    ld a,1
    ld [$DBF3],a             ; heads clean again
    ld a,[$DBF4]
    ld c,a
    ld hl,$DBF1
    ld a,[hl]
    ld [hl],c
    sub c
    jr c,.tail_done
    jr z,.tail_done
    rrca
    rrca
    ld b,a
    ld h,HIGH(OUT)
    ld l,c
    xor a
.tail:
    ld [hl],a
    inc l
    inc l
    inc l
    inc l
    dec b
    jr nz,.tail
.tail_done:
    ld a,c
    cp 44
    jr c,.fits               ; 10 or fewer
    call .lines_left
    cp 12
    jp c,.verdict            ; no time to count: as in the last frame
    ld hl,$DB80
    ld e,3
    ld a,$F5                 ; 11 steps from zero
.bands:
REPT 8
    ld [hl+],a
ENDR
    dec e
    jr nz,.bands
    xor a                    ; lines off the top and the bottom
    ld l,$94
    ld [hl+],a
    ld [hl+],a
    ld [hl+],a
    ld l,$80
    ld [hl+],a
    ld [hl],a
    ld de,OUT
.count:
    ld a,[de]
    rrca
    rrca
    rrca
    and $1F
    cp 20
    jr nc,.counted
    or $80
    ld l,a
    inc [hl]
    jr z,.crowded
    inc l
    inc [hl]
    jr z,.crowded
    ld a,[de]
    and 7
    jr z,.counted
    inc l
    inc [hl]
    jr z,.crowded
.counted:
    ld a,e
    add 4
    ld e,a
    cp c
    jr c,.count
.fits:
    xor a
    jr .judge
.crowded:                    ; a band of 8 lines is crowded: count single lines if there is time
    call .lines_left
    cp 26
    ld a,1
    jr c,.judge
    ld h,$DD
    ld l,0
    xor a
    ld b,22
.zero:
REPT 8
    ld [hl+],a
ENDR
    dec b
    jr nz,.zero
    ld de,OUT
.ends:
    ld a,[de]
    ld l,a
    cp 160
    jr nc,.hidden
    inc [hl]
    add 16
    ld l,a
    dec [hl]
.hidden:
    ld a,e
    add 4
    ld e,a
    cp c
    jr c,.ends
    ld l,0
    xor a
REPT 16
    add [hl]
    inc l
ENDR
.line:
REPT 2
    add [hl]
    cp 11
    jr nc,.over
    inc l
ENDR
    ld b,a
    ld a,l
    cp 160
    ld a,b
    jr c,.line
    xor a
    jr .judge
.over:
    ld a,1
.judge:
    ld [$DBF2],a
.verdict:
    ld a,[$DBF2]
    and a
    ret nz
    ld a,HIGH(OUT)
    ldh [$FF81],a
    ret
.lines_left:                 ; A = lines until the next VBlank
    ldh a,[$FF44]
    cpl
    add 145                  ; 144 - LY
    ret c
    add 154                  ; in VBlank
    ret
