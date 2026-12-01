; Two fixes for crashes in Chessmaster's search, and a repetition rule that
; compares positions the way FIDE does. The names below come from the ROM
; profile in patch.py. Each "org" line starts a block placed at that address;
; the blocks share their labels.

; ==== org TICK_ORG ====

; The thinking clock, in the VBlank handler. Every 30 frames while the computer
; thinks, the stock code adds the side (0 or 2) to the clock's address with
; "ld c,a / ld hl,CLOCK / add hl,bc" and never sets B, so the tick lands
; 256*B bytes past the clock whenever the interrupted code had B nonzero. This
; block replaces those 14 bytes, from the load of the side flag up to the add,
; with code that forms the address from A alone. It takes the same number of
; cycles on both paths as the stock code (60 and 64), and leaves B and C alone;
; the handler reads neither again before it pops them.
tick:
    ld a,(SIDE_FLAGS)
    and $08                 ; zero: the first clock; $08: the second
    jr nz,tick_even         ; 12 cycles when taken, 8 when not, as the stock jr z
tick_even:
    rrca
    rrca                    ; 0 or 2, the stock side offset
    add a,CLOCK_LO          ; no carry: CLOCK_LO + 2 < $100
    ld l,a
    ld h,CLOCK_HI           ; HL = the clock, for the stock "inc (hl)" that follows
tick_end:

; ==== org ORDER_ORG ====

; Called in place of "call ITER_LINE" at the start of each search iteration.
; ITER_LINE loads the principal variation as the first line to search, and the
; iteration files what it learns about that line under the first entry of the
; root move list, so the two must name the same move. The stock search breaks
; that when a root move fails high and its re-search does not beat the raised
; bound: the variation already starts with the new move, but the list is only
; reordered after a re-search that improves. This puts the root node whose move
; is the variation's first move at the front of the list, the way the stock
; reorder does, and then runs ITER_LINE. When they already agree it changes
; nothing. Keeps B, C, D, E, H and L; ITER_LINE sets A and the flags itself.
fix_root_order:
    push bc
    push de
    push hl
    ld a,(PV_LEN)
    or a
    jr z,order_done         ; no variation yet
    ld a,(ROOT_COUNT)
    or a
    jr z,order_done         ; no root list yet
    ld c,a                  ; entries left to look at
    ld b,0                  ; index into the list
order_find:
    ld hl,ROOT_ORDER
    ld e,b
    ld d,0
    add hl,de
    ld e,(hl)               ; E = the node at this index
    ld hl,NODE_FROM
    add hl,de
    ld a,(PV_FROM)
    cp (hl)
    jr nz,order_next
    ld hl,NODE_TO
    add hl,de
    ld a,(PV_TO)
    cp (hl)
    jr z,order_found
order_next:
    inc b
    dec c
    jr nz,order_find
    jr order_done           ; the variation's move is not a root move
order_found:
    ld a,b
    or a
    jr z,order_done         ; already first
    ld c,b
    ld b,0
order_shift:                ; move entries 0 .. index-1 up one, as the stock reorder does
    ld hl,ROOT_ORDER-1
    add hl,bc
    ld a,(hl+)
    ld (hl),a
    dec c
    jr nz,order_shift
    ld a,e
    ld (ROOT_ORDER),a
order_done:
    pop hl
    pop de
    pop bc
    jp ITER_LINE
order_end:

; ==== org SCAN_ORG ====

; The repetition scan, which the move commit calls once a move is on the board.
; PLY_COUNT counts the plies since the last capture or pawn move, and slot n
; (32 bytes at SLOTS + 32n) holds the position after ply n. A position counts as
; a repetition of slot j only when the placement matches, the same side is to
; move (n - j even), and j >= REP_BASE: REP_BASE moves past every slot whose
; castling rights or en passant capture differ from the current position's.
; Slot 0 holds the position the plies are counted from, when it is known: the
; start of a game, the position after Takeback, or the one after a pawn move.
; After a capture or castling it stays empty, since no later position can match
; one with other material or rights. REP_BASE is $FF while slot 0 is still to be
; stored; the scan of the next real move stores it.
scan:
    ld hl,PLY_COUNT
    inc (hl)
    ld a,(hl)
    cp FIFTY_PLIES
    ld a,MSG_FIFTY
    jr nc,announce
    ld hl,MOVE_TO
    ld a,(hl+)              ; HL = MOVE_FROM
    cp (hl)
    ret z                   ; a piece put back, or the promotion piece chosen: not a ply
    ld hl,REP_BASE
    ld a,(hl)
    inc a
    call z,first_move
    jp scan_rest
announce:
    ld (MESSAGE),a
    ld a,1
    ld (GAME_OVER),a
    ret
scan_end:

; ==== org RIGHTS_ORG ====

; The game sets CASTLE_LOST for a king or rook move after the scan, so a change
; shows here one ply late: rights were lost by the ply that made slot n - 1.
; That slot cannot match an earlier one anyway, because the king or rook that
; moved stood on its home square in every position before it.
scan_rest:
    ld hl,REP_RIGHTS
    ld a,(CASTLE_LOST)
    cp (hl)
    ld (hl),a
    jp z,scan_store
    inc hl                  ; REP_BASE
    ld a,(PLY_COUNT)
    dec a
    cp (hl)                 ; never lower REP_BASE: REP_RIGHTS is stale after a new
    jp c,scan_store         ; game or a takeback, and the scan sees a change then
    ld (hl),a
    jp scan_store
rights_end:

; ==== org REP_ORG ====

scan_store:
    ld a,(PLY_COUNT)
    call pack_store
    push hl                 ; slot n, compared with itself and every second slot back
    ld a,(REP_BASE)
    ld b,a
    ld a,(PLY_COUNT)
    sub b
    srl a
    inc a
    ld b,a                  ; slots to compare
    ld c,0                  ; matches
count_slot:
    pop de
    push de
count_byte:
    ld a,(de)
    cp (hl)
    inc hl
    jr nz,count_next
    inc de
    ld a,e
    and $1F                 ; slots are 32-byte aligned
    jr nz,count_byte
    inc c
count_next:
    dec hl                  ; still inside the slot just compared
    ld a,l
    and $E0
    ld l,a
    ld de,-64
    add hl,de
    dec b
    jr nz,count_slot
    pop de
    ld a,c
    cp 3
    ret c
    ld a,MSG_REPEAT
    jp announce

; Stores slot 0: the position before this move, which is the position after it
; with the moving piece put back. The move is not a capture, since a capture
; resets the count first. HL = REP_BASE and A = 0 on entry.
first_move:
    ld (hl),a
    call pack_store
    ld a,(MOVE_TO)
    call nib_ptr
    and (hl)
    ld b,a                  ; the piece, in its nibble
    xor (hl)
    ld (hl),a               ; and its square emptied
    ld a,b
    swap a
    or b
    ld b,a                  ; the piece in both nibbles
    ld a,(MOVE_FROM)
    call nib_ptr
    and b
    or (hl)
    ld (hl),a
    ld a,(HIST_LEN)
    sub 2                   ; the move that made slot 0
    ld e,a
    jp ep_far
rep_end:

; ==== org PACK_ORG ====

; Packs the board into slot A, two squares a byte with the second square in the
; high nibble, as the game's own records are packed. The two knights of a side
; have different codes on the board, so the second is stored as the first:
; knights that have changed places leave the position the same. Returns HL = the
; slot.
pack_store:
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ld de,SLOTS+31
    add hl,de
    ld de,BOARD+63
pack_byte:
    call pack_square
    swap a
    ld b,a
    call pack_square
    or b
    ld (hl-),a
    ld a,e
    cp BOARD_LO-1
    jr nz,pack_byte
    inc hl
    ret
pack_square:
    ld a,(de)
    dec de
    ld c,a
    and 7
    cp KNIGHT_2
    ld a,c
    ret nz
    sub KNIGHT_2-KNIGHT_1
    ret

; Runs ep_check, which is in the search's bank, and maps back the bank the game
; had, from its copy in BANK_SHADOW.
ep_far:
    ld a,EP_BANK
    ld (MBC_BANK),a
    call ep_check
    ld a,(BANK_SHADOW)
    ld (MBC_BANK),a
    ret
pack_end:

; ==== org NIB_ORG ====

; A = a square -> HL = its byte in slot 0, A = the mask of its nibble.
nib_ptr:
    srl a
    ld l,a
    ld h,SLOTS_HI
    ld a,$0F
    ret nc
    cpl
    ret

; Called in place of "call RESET" after New Game or Takeback and after a pawn
; move: the position on the board then is what slot 0 should hold, but a
; Takeback or a promotion can still change it, so the next move stores it.
start_reset:
    call RESET
    ld hl,REP_BASE
    dec (hl)                ; RESET cleared it
    ret
nib_end:

; ==== org NEW_ORG ====

; Called in place of "call HIST_CLEAR" where a game starts from a new board: at
; power-on, and after the board is set up or loaded. The count starts again there.
new_board:
    call HIST_CLEAR
    jp start_reset
new_end:

; ==== org EP_ORG ====

; E = the history index of the move that made slot 0. Slot 0 is left out when that
; move was a two-square pawn step with an enemy pawn beside it, which can capture
; en passant there and never later. The game hands the same history entry to
; its search.
ep_check:
    ld d,HIST_PIECE_HI
    ld a,(de)
    ld b,a
    and 7
    cp PAWN
    ret nz
    ld d,HIST_FROM_HI
    ld a,(de)
    inc d                   ; HIST_TO
    ld c,a
    ld a,(de)
    sub c
    and $1F
    cp 16                   ; two ranks, either way
    ret nz
    ld a,(de)
    add a,BOARD_LO
    ld l,a
    ld h,BOARD_HI
    ld a,b
    xor WHITE
    ld b,a                  ; the other side's pawn
    ld a,l
    and 7                   ; the file, as BOARD is 8-byte aligned
    ld c,a
    jr z,ep_right
    dec l
    ld a,(hl)
    inc l
    cp b
    jr z,ep_yes
ep_right:
    ld a,c
    cp 7
    ret z
    inc l
    ld a,(hl)
    cp b
    ret nz
ep_yes:
    ld hl,REP_BASE
    inc (hl)
    ret
ep_end:
