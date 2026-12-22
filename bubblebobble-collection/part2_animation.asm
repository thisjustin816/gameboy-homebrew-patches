; Part 2's animation steppers, $52E6 (objects 0-19) and $5356 (objects 20-39) in the game's bank 6: the same work with the
; loop counter in a register, in the space of the old sprite table builder. The time saved pays for sprite ordering.
SECTION "anim6",ROMX[$519C],BANK[1]
anim_low::
    ld hl,$C171
    ld de,$C289
    ld c,20
.next:
    bit 0,[hl]
    jr z,.idle
    ld a,[de]
    or a
    jr z,.step
    dec a
    ld [de],a
.idle:
    inc l
    inc e
    dec c
    jr nz,.next
    xor a
    ld [$C169],a
    ret
.step:
    call step
    jr .idle

anim_high::
    ld hl,$C185
    ld de,$C29D
    ld c,20
.next:
    ld a,[hl]
    or a
    jr z,.idle
    ld a,[de]
    or a
    jr z,.step
    dec a
    ld [de],a
.idle:
    inc l
    inc e
    dec c
    jr nz,.next
    xor a
    ld [$C169],a
    ret
.step:
    call step
    jr .idle

; HL = $C171 + i, DE = $C289 + i: take animation $C239[i] to its next step $C261[i].
step:
    push bc
    push hl
    push de
    ld bc,$C8
    add hl,bc
    push hl
    ld l,[hl]
    ld h,0
    add hl,hl
    ld bc,$70B6
    add hl,bc
    ld a,[hl+]
    ld b,[hl]
    ld c,a                   ; BC = list of tile, page, time
    pop hl
    ld de,$28
    add hl,de
    ld d,h
    ld e,l                   ; DE = step
.again:
    ld a,[de]
    ld l,a
    add a
    add l
    ld l,a
    ld h,0
    add hl,bc
    ld a,[hl+]
    cp $FF
    jr nz,.found
    xor a
    ld [de],a
    jr .again
.found:
    ld c,a
    ld a,[de]
    inc a
    ld [de],a
    ld a,[hl+]
    ld b,a
    ld a,[hl]
    pop de
    ld [de],a
    pop hl
    push hl
    ld de,$28
    add hl,de
    ld [hl],c                ; $C199[i]
    add hl,de
    ld [hl],b                ; $C1C1[i]
    ld de,$C8                ; back to $C289 + i
    add hl,de
    ld d,h
    ld e,l
    pop hl
    pop bc
    ret
ASSERT @<=$522C
