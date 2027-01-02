; Strict custom-level password decoder. Replaces the old unchecked token
; unpacker and run expander, preserving the original final XOR/apply routine
; at $108F, the user-facing status UI, campaign decoder, and encoder grammar.
; Input: $D9DB, 64 five-bit digits terminated by bit7. First two digits
; are the template index (high 5, low 2); final digit is checksum modulo32.
; Remaining digits pack three-bit tokens MSB-first. Nonzero token is literal;
; zero token followed by token n is n+1 zeros. Exactly 88 symbols expand to
; 33 bytes, with only zero padding to the next five-bit boundary.
SECTION "strict editor password", ROM0[$0FD2]
StrictEditor:
    ld hl, $D9DB
    ld bc, $4000               ; B remaining input cells, C additive sum
.scan
    ld a, [hl+]
    bit 7, a
    jr nz, .end
    cp 32
    jr nc, .bad
    add c
    ld c, a
    dec b
    jr nz, .scan
    jr .bad
.end
    ld a, b
    cp 61                      ; minimum 4 characters: seed(2), payload, sum
    jr nc, .bad
    dec hl
    dec hl                     ; checksum digit (not part of payload)
    ld a, c
    sub [hl]
    and $1F
    cp [hl]
    jr nz, .bad
    push hl                    ; temporarily terminate at checksum digit
    push af
    ld [hl], $80
    ld hl, $D9DB
    ld a, [hl+]
    add a, a
    add a, a
    ld b, a
    ld a, [hl+]
    cp 4                       ; low 2 template bits only
    jr nc, .restore_bad
    or b
    cp 100                     ; original templates 0..99
    jr nc, .restore_bad
    ld [$CBF6], a
    ld de, $C8F7               ; validated decoded scratch, 88 symbols
    ld c, 0                    ; bit queue with sentinel marker
.token
    call ReadToken
    jr c, .restore_bad
    or a
    jr nz, .literal
    call ReadToken
    jr c, .restore_bad
    inc a
    ld b, a
    ld a, $4F                 ; exact endpoint $C94F, modular low-byte difference
    sub e
    cp b
    jr c, .restore_bad        ; run would exceed 88 symbols
    xor a
.run
    ld [de], a
    inc de
    dec b
    jr nz, .run
    jr .more
.literal
    ld [de], a
    inc de
.more
    ld a, e
    cp $4F
    jr nz, .token
    ld a, c
    dec a
    and c                     ; only marker bit may remain, padding must be zero
    jr nz, .restore_bad
    ld a, [hl]
    cp $80                    ; no additional payload digits
    jr nz, .restore_bad
    pop af
    pop hl
    ld [hl], a                ; restore original checksum for editor UI
    jr PackValidated           ; pack exact 88 validated tokens, then original apply
.restore_bad
    pop af
    pop hl
    ld [hl], a
.bad
    scf
    ret
; C holds an MSB-first bit queue with a trailing sentinel bit. When the
; sentinel itself shifts out, the byte becomes zero and a new digit loads.
ReadToken:
    ld b, 3
    xor a
.bit
    sla c
    jr nz, .take
    ld c, [hl]
    inc hl
    bit 7, c
    jr nz, .truncated
    sla c
    sla c
    sla c
    set 2, c
    sla c
.take
    rla
    dec b
    jr nz, .bit
    or a
    ret
.truncated
    scf
    ret
PackValidated:
    ld hl, $C8F7
    ld de, $C9F7
    ld c, 8
.next
    ld a, [hl+]
    rrca
    rrca
    rrca                      ; three token bits left-aligned
    push hl
    ld l, 3
.bit
    rlca
    rl b
    dec c
    jr nz, .more
    push af
    ld a, b
    ld [de], a
    inc de
    ld c, 8
    pop af
.more
    dec l
    jr nz, .bit
    pop hl
    ld a, e
    cp $18
    jr nz, .next
StrictEditorEnd:
ASSERT StrictEditorEnd <= $108F
    ds $108F - StrictEditorEnd, $00
