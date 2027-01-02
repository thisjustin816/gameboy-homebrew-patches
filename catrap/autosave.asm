; Automatic saving for Catrap (USA). Built and placed by patch.py.
;
; Every block below sits in padding, in code the game never calls, or in the
; 36 blank bytes at the top of the title picture's map. patch.py checks the
; stock bytes under each one before it writes.
;
; Save memory holds two copies, at $A000 and $A100:
;   +$00      MAGIC, or 0 while the copy is being written
;   +$01-$65  the game's own progress block, $D4F7-$D55B
;   +$66      the round the player is on, 0 to 99
;   +$67-$68  two running sums over +$01 to +$66

DEF PROGRESS   EQU $D4F7        ; one byte a round, then the number cleared
DEF PROGRESS_N EQU $65
DEF hRound     EQU $FFA3         ; HRAM, 0 to 99
DEF MAGIC      EQU $C7
DEF SUM_SEED   EQU $A5

; stock routines
DEF CountCleared  EQU $06AD
DEF LoadProgress  EQU $06D3     ; HL -> PROGRESS, PROGRESS_N bytes
DEF CopyProgress  EQU $06D6     ; HL -> DE, PROGRESS_N bytes
DEF KeepProgress  EQU $06DD     ; PROGRESS -> the game's own second copy
DEF HideSprites   EQU $02DD
DEF ResetSprites  EQU $1D69
DEF FillBlank     EQU $02CB     ; 64 blank tiles at HL when B is 1
DEF ScreenOff     EQU $02D7
DEF ClearScene    EQU $17B6

; save memory on: HL = the first copy
SECTION "on", ROM0[$0008]
SaveOn:
    ld hl, $0000
    ld [hl], $0A
    ld h, $A0
    ret

; C and D = the sums of copy H, HL = the stored sums, B = 0
SECTION "sum", ROM0[$0038]
Sum:
    ld l, $01
    ld bc, (PROGRESS_N + 1) << 8 | SUM_SEED
    jp SumLoop

; an accepted password: the stock code ended ldh [hRound],a / or a / ret
SECTION "password", ROM0[$0043]
PasswordTaken:
    ldh [hRound], a
    jp Save                     ; returns with carry clear, which means accepted

; Reject checksummed but impossible round indices before copying progress.
; B = 0 on entry (Sum consumed the length); HL = stored sums.
SECTION "start", ROM0[$0049]
CheckRound:
    ld l, $66
    ld a, 99
    cp [hl]                     ; invalid indices set carry and clear Z for .bad
    ld l, b
    ret

; Main-menu EDIT is the sole entry into the editor submenu. All of its
; internal returns remain untouched; clear only its password mode on exit.
; The caller immediately invokes routines that replace A/flags.
SECTION "editor_exit", ROM0[$0051]
EditorEntry:
    call $1D72
    xor a
    ldh [$FF9C], a
    ret

; copy H is no good: try the second, or give up
SECTION "next", ROM0[$0059]
NextCopy:
    inc h
    bit 1, h
    jr z, Boot.try
    jr NoSave

SECTION "boot", ROM0[$00C1]
NoSave:
    jp SaveOff

; Called once at power-on, after the game has cleared its memory. L is 0 here.
; The bank numbers are set because a cartridge can power up on other banks.
Boot:
    ld h, $20
    ld [hl], $01
    add hl, hl                  ; $2000 -> $4000, L is zero
    ld [hl], l
    call ResetSprites           ; the call this one replaces
    rst SaveOn
.try
    rst Sum
    ld a, [hl+]
    cp c
.bad
    jr nz, NextCopy
    ld a, [hl]
    cp d
    jr nz, .bad
    call CheckRound
    jr c, .bad
    ld a, [hl]
    cp MAGIC
    jr nz, .bad
    push hl
    inc l
    call LoadProgress
    ld a, [hl]
    ldh [hRound], a
    call KeepProgress
    pop hl
    ld a, h                     ; bring the other copy level with this one
    xor $01
    ld h, a
    call WriteCopy
    jr NoSave

SumLoop:
    ld d, c
.byte
    ld a, [hl+]
    add c
    ld c, a
    add d
    ld d, a
    dec b
    jr nz, .byte
    ret

; write copy H (L is 0), and leave HL as it was
SECTION "write", ROM0[$027E]
WriteCopy:
    ld [hl], l                  ; not valid until the last byte is in
    push hl
    inc l
    ld d, h
    ld e, l
    ld hl, PROGRESS
    call CopyProgress
    ldh a, [hRound]
    ld [de], a
    pop hl
    call Sum
    ld [hl], c
    inc l
    ld [hl], d
    ld l, $00
    ld [hl], MAGIC
    ret

; one copy after the other, so one is whole at every moment
SECTION "save", ROM0[$27EB]
Save:
    rst SaveOn
    call WriteCopy
    inc h
    call WriteCopy
SaveOff:
    xor a
    ld [$0000], a
    ret

SECTION "title", ROM0[$174A]
; The title picture's two blank rows, which the stock map spelled out here.
TitleRows:
    ld b, $01
    call FillBlank
    ld de, $176E
    ret

; A round is cleared. The game now marks it before its CLEAR scene rather than
; after, so the save is made first. The scene needs the old round number.
RoundCleared:
    call Save
    pop bc                      ; B = the round just cleared
    ld hl, hRound
    ld a, [hl]
    ld [hl], b
    push af
    call ClearScene
    pop af
    ldh [hRound], a
    call HideSprites            ; the call this one replaces
    jp $06A6
TitleEnd:


INCLUDE "editor_validation.asm"
