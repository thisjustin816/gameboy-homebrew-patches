; Part 2's sprite table builder ($519C-$52E5 in the game's bank 6), rewritten to run in ROM0 with bank 6 mapped. It fills the
; same slots with the same bytes and leaves the same $C16D-$C170, and in the time saved it links the sprites by X for
; bb2_logic_done.
; WRAM $DB00: 32 list heads by X/8, right to left within a list, later slots first; $DBFF: a zero that ends them; $DC00: next
; links. A link names slot*4+1; $FF ends a list. $DBF0 = links complete, $DBF3 = heads clean.
DEF BY_   EQU $FFF3
DEF ATTR_ EQU $FFF1
DEF END_  EQU $FFF2
DEF LINK  EQU $FFEC
DEF LINKTIME EQU 154-40
; A = tile, HL = its attributes in the list: write them with the tile's palette (part2_color.asm)
MACRO object_palette
    push hl
    scf
    rra
    ld l,a
    ld h,$DA
    ldh a,[ATTR_]            ; part2.py clears the low bits the original masks off here
    or [hl]
    pop hl
    or [hl]
    inc hl
    ld [de],a
ENDM
; \1 = up or down. Writes sprites from HL to slots from E until END_, B = place Y, C = place X.
MACRO sprites
    ld d,$C0
.sprite\1:
    ld a,[hl+]
    add b
    ld [de],a
    inc e
    ld a,[hl+]
    add c
    ld [de],a
    push hl
    rrca
    rrca
    rrca
    and $1F
    ld l,a
    ld h,$DB
    ld a,[hl]
    inc a
    jr nz,.walk\1
    ld [hl],e
    ld l,e
    inc h
    ld [hl],$FF
.linked\1:
    pop hl
    inc e
    ld a,[hl+]
    ld [de],a
    inc e
    object_palette
IF !STRCMP("\1","up")
    inc e
ELSE
    ld a,e
    sub 7
    ld e,a
ENDC
    ldh a,[END_]
    cp e
    jr nz,.sprite\1
    ret
.walk\1:
    dec a
    push bc
    ld c,a
.compare\1:
    ld b,$C0
    ld a,[bc]
    ld b,a
    ld a,[de]
    cp b
    jr c,.deeper\1
IF !STRCMP("\1","down")
    jr nz,.insert\1
    ld a,e
    cp c
    jr c,.deeper\1
ENDC
.insert\1:
    ld [hl],e
    ld l,e
    ld h,$DC
    ld [hl],c
    pop bc
    jr .linked\1
.deeper\1:
    ld h,$DC
    ld l,c
    ld c,[hl]
    ld a,c
    inc a
    jr nz,.compare\1
    jr .insert\1
ENDM

; \1 = up or down. The same without links, for frames that will leave no time to order the sprites.
MACRO plain
    ld d,$C0
.plain\1:
    ld a,[hl+]
    add b
    ld [de],a
    inc e
    ld a,[hl+]
    add c
    ld [de],a
    inc e
    ld a,[hl+]
    ld [de],a
    inc e
    object_palette
IF !STRCMP("\1","up")
    inc e
ELSE
    ld a,e
    sub 7
    ld e,a
ENDC
    ldh a,[END_]
    cp e
    jr nz,.plain\1
    ret
ENDM

bb2_build::
    ; Lines gone since VBlank, against what the last table's size says about the rest of the logic and the copy.
    ld hl,$DBF5
    ld a,[hl]                ; sprites * 4: 5/16 line each, and a fixed part
    rrca
    rrca
    ld b,a
    rrca
    rrca
    and $0F
    add b
    ld b,a
    ldh a,[$FF44]
    sub 144
    jr nc,.elapsed
    add 154
.elapsed:
    add b
    cp LINKTIME
    sbc a                    ; $FF = link
    ld b,a
    ld hl,$C16D              ; a second call in one frame adds to the first one's table, whose links are gone
    ld a,[$C16F]
    xor $9C
    or [hl]
    ld a,b
    jr z,.first
    xor a
.first:
    ld hl,$DBF0
    ldh [LINK],a
    ld [hl+],a
    and a
    jr z,.begin
    inc l
    inc l
    ld a,[hl]
    ld [hl],0
    and a
    call z,bb2_heads
.begin:
    ld a,[$C16D]
    ld e,a
    ld b,20
    ld hl,$C171
.fixed:
    bit 0,[hl]
    jr nz,.fixed_on
.fixed_next:
    inc hl
    dec b
    jr nz,.fixed
    ld b,20
    ld a,[$C109]
    and 1
    ld [$CE75],a
    jr nz,.down
.up:
    ld a,[hl+]
    or a
    jr nz,.up_on
.up_next:
    dec b
    jr nz,.up
    ld a,e
    ld [$C16D],a
    jr .clear
.fixed_on:
    push hl
    push bc
    call .object
    ld a,[hl+]
    add [hl]
    call .run_up
    pop bc
    pop hl
    jr .fixed_next
.up_on:
    push hl
    push bc
    dec hl
    call .object
    ld a,[hl+]
    add a
    call .run_up
    pop bc
    pop hl
    jr .up_next
.down:
    ld a,e
    ld [$C16D],a
    ld a,[$C16F]
    ld e,a
.down1:
    ld a,[hl+]
    or a
    jr nz,.down_on
.down_next:
    dec b
    jr nz,.down1
    ld a,e
    ld [$C16F],a
    cp $FC
    jr nz,.clear
    ld a,$BF
    ld [$C170],a
.clear:                      ; the slots in between, as $520C does
    ld hl,$C16F
    ld a,[hl-]
    dec l
    cpl
    add $9D
    add [hl]
    ld [$DBF5],a
    ld b,a
    ldh a,[LINK]
    and a
    jr nz,.timed
    ld a,b                   ; unlinked: take the time the original takes, which is less of a lead for each sprite
    rrca
    ld c,a
    rrca
    rrca
    and $1F
    add c
    cpl
    add BURN
.burn:
    dec a
    jr nz,.burn
.timed:
    ld a,[hl+]
    ld d,[hl]
    ld e,a
    inc hl
    ld a,[hl]
    cp $FC
    jr z,.crossed
    cp e
    jr z,.crossed
    jr c,.crossed
    sub e
    rrca
    rrca
    inc a
    ld b,a
    ld h,d
    ld l,e
    xor a
.clear1:
    ld [hl+],a
    ld [hl+],a
    ld [hl+],a
    ld [hl+],a
    dec b
    jr nz,.clear1
    ret
.crossed:
    xor a
    ld [$DBF0],a
    ret
.down_on:
    push hl
    push bc
    dec hl
    call .object
    inc hl
    ld a,[hl]
    add a
    call .run_down
    pop bc
    pop hl
    jr .down_next

; HL = object's active flag. HL = its sprite list, B and C = its place.
.object:
    push de
    ld bc,$28
    add hl,bc
    ld e,[hl]
    add hl,bc
    ld d,[hl]
    add hl,bc
    ld a,[hl]
    ldh [BY_],a
    ld bc,$118
    add hl,bc
    ld a,[hl]
    bit 4,a                  ; the second object palette: a boss that was hit
    jr z,.first_palette
    or 7
.first_palette:
    ldh [ATTR_],a
    ld bc,-$F0
    add hl,bc
    ld c,[hl]
    ldh a,[BY_]
    ld b,a
    ld hl,$53C6
    add hl,de
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    pop de
    ret

; A = sprites, HL = the list's second count byte, E = slot.
.run_up:
    inc hl
    add a
    jr z,.all
    add a
    add e
    jr c,.all
    cp $A1
    jr c,.end_up
.all:
    ld a,$A0
.end_up:
    ldh [END_],a
    cp e
    ret z
    ldh a,[LINK]
    and a
    jp z,.plain_up
    sprites up
.plain_up:
    plain up
.run_down:
    inc hl
    ld d,a
    ld a,e
    cp $FC
    ret z
    ld a,d
    add a
    add a
    cpl
    inc a
    jr z,.none
    add e                    ; carry when it stays at or above slot 0
    jr c,.end_ok
.none:
    ld a,$FC
.end_ok:
    ldh [END_],a
    ldh a,[LINK]
    and a
    jp z,.plain_down
    ldh a,[END_]
    add 4
    ld d,a
    ld a,[$C16D]
    dec a
    cp d
    jr c,.clear_of_up
    inc a
    jr z,.clear_of_up
    xor a                    ; reaches into the slots filled from below
    ld [$DBF0],a
    push hl
    push bc
    call bb2_heads
    pop bc
    pop hl
.clear_of_up:
    sprites down
.plain_down:
    plain down

bb2_heads:
    ld hl,$DB00
    ld a,$FF
    ld c,4
.head:
REPT 8
    ld [hl+],a
ENDR
    dec c
    jr nz,.head
    ld l,$FF
    ld [hl],c
    ret
