"""Bubble Bobble (Part 1) for the collection: the game's own code, moved to other ROM banks.

The game was written for an MBC1 cartridge with its fixed bank at $0000. Here that bank belongs to Classic, so a copy of it
runs at $4000 and a small host in the free part of $0000-$3FFF switches banks for it."""

from collections import deque

from tools import BANK, HERE, LENGTH, assemble

BASE = 0x40  # the game's banks 0-7 are ROM banks $40-$47
FIXED_DATA_PHYS = 0x58  # its fixed bank again, unchanged, for code that is read as graphics
VBLANK = 0x4C6F  # its VBlank handler, in the copy of its fixed bank
HOST_ORG = 0x1665
HOST_LIMIT = 0x3E00
SHADOW_6FD1 = 0x7E00
MD5 = "b093fd9aa903453c1b30703738159a49"

CALLS = {0xCD, 0xC4, 0xCC, 0xD4, 0xDC}
JPS = {0xC3, 0xC2, 0xCA, 0xD2, 0xDA}
JRS = {0x18, 0x20, 0x28, 0x30, 0x38}
RETS = {0xC0, 0xC8, 0xC9, 0xD0, 0xD8, 0xD9}
UNCOND_RET = {0xC9, 0xD9}
UNDEF = {0xD3, 0xDB, 0xDD, 0xE3, 0xE4, 0xEB, 0xEC, 0xED, 0xF4, 0xFC, 0xFD}

# Fixed-bank code reached through JP HL or a stored address. No call or jump names it, so the search for code starts here too.
OBSERVED_INDIRECT_LOW_TARGETS = {
    # $0260 is reached through RST $00 during boot. $170D/$1743/$174C/$17CF are VBlank
    # dispatch leaves reached through the HRAM pointer at $FFAB.
    0x0260,
    0x02B8,
    0x170D,
    0x1743,
    0x174C,
    0x17CF,
    # Fixed-bank entries from the object-state dispatcher table at $2C7F.
    0x2DFA,
    0x2D86,
    0x2C45,
    0x2BD4,
    0x2BA0,
    0x2E57,
    0x2E72,
    0x2BBB,
    0x2D78,
    0x2CF6,
    0x2D0D,
    0x2D20,
    0x2D61,
    0x2C9D,
    # Item effects from the table at $3F70, and code no static reference reaches.
    0x3FBC,
    0x3FBD,
    0x3FC5,
    0x3FF7,
    0x3961,
}

# Cooperative task entry PCs initialized by fixed-bank scheduler setup. These
# are resumed from saved stacks rather than reached by a normal CALL/JP, so
# seed them explicitly to discover their fixed->upper edges.
TASK_FIXED_ENTRY_SEEDS = {0x054A, 0x0D27, 0x1C92, 0x298A, 0x21A1, 0x3BBE, 0x3C16}


# Computed banked calls need explicit roots for recursive discovery. These
# supported-ROM entries cover title/menu, save helpers, cooperative tasks,
# enemies, and bonus rooms. Their fixed-bank calls use host trampolines.
OBSERVED_BANKED_ENTRY_POINTS = {
    # Direct fixed->upper calls whose preceding mapper selection is statically
    # immediate on the patched ROM. These seed recursive upper-bank CFG.
    (7, 0x43C2),
    (1, 0x63B7),
    (6, 0x7B40),
    (1, 0x6235),
    (1, 0x6210),
    (1, 0x6377),
    (2, 0x4242),
    (2, 0x41E4),
    (7, 0x441B),
    (7, 0x4000),
    (1, 0x4093),
    (1, 0x4079),
    (1, 0x4498),
    (6, 0x5043),
    (6, 0x50C5),
    (6, 0x511C),
    (6, 0x4540),
    (2, 0x5201),
    (2, 0x5229),
    (2, 0x6444),
    (2, 0x6425),
    (1, 0x609A),
    (6, 0x4554),
    (6, 0x4D80),
    (6, 0x4858),
    (1, 0x5961),
    (6, 0x4BEE),
    (3, 0x6FD1),
    (3, 0x7129),
    (3, 0x7650),
    (2, 0x6788),
    (2, 0x6757),
    (2, 0x75D5),
    (2, 0x753D),
    (6, 0x5249),
    (6, 0x52E6),
    (6, 0x532B),
    (6, 0x581F),
    (6, 0x5835),
    (6, 0x5387),
    (6, 0x537C),
    (1, 0x63F9),
    (1, 0x640A),
    (1, 0x6422),
    (6, 0x56D4),
    (6, 0x56FA),
    # Password-save patch code lives in bank 3 and calls fixed-bank SRAM helpers.
    (3, 0x7800),
    # Cooperative task initialized at bank-1 $4669.
    (1, 0x4669),
    # Bonus-room task entries from fixed-ROM table $3CD6, selected in bank 6.
    (6, 0x45B8),
    (6, 0x493F),
    (6, 0x4C1D),
    (6, 0x494C),
    # Bank-1 special-object and projectile dispatchers used in later rounds.
    (1, 0x5CCF),
    (1, 0x55A0),
    (1, 0x5868),
    # Game-over continuation used after a failed final bonus-room retry.
    (1, 0x6077),
    # Bank-1 enemy-state handlers from the fixed-ROM table at $29E3.
    (1, 0x5278),
    (1, 0x54D7),
    (1, 0x5473),
    (1, 0x48DD),
    (1, 0x5356),
    (1, 0x4FD0),
    (1, 0x4D2E),
    (1, 0x4983),
    # Called with bank 1 already selected.
    (1, 0x6439),
    (1, 0x41BB),
    (1, 0x4440),
    # Message drawing that no static reference reaches.
    (2, 0x4336),
    (2, 0x4342),
    (2, 0x434E),
    (2, 0x4365),
    (2, 0x437C),
    (2, 0x4388),
    (2, 0x4394),
    (2, 0x43A0),
    (2, 0x43B7),
}
# Item effects: the fixed-bank table of handlers. $3FFF is an LD A,[$DC00] that runs over the end of the fixed bank into bank 1.
ITEM_TABLE = range(0x3F70, 0x3FBC, 2)
ITEM_STRADDLE = 0x7E40


def decode0(b, pc):
    if pc >= 0x4000:
        return None
    op = b[pc]
    l = LENGTH[op]
    if pc + l > 0x4000:
        return None
    arg = None
    if l == 3:
        arg = b[pc + 1] | b[pc + 2] << 8
    elif op in JRS:
        d = b[pc + 1]
        d = d - 256 if d >= 128 else d
        arg = (pc + 2 + d) & 0xFFFF
    return op, l, arg


def discover_bank0(b, extra_seeds=()):
    mapper = {i for i in range(0x3FFE) if b[i : i + 3] == b"\xea\x00\x21"}
    seeds = {
        0x100,
        0x150,
        0x40,
        0x48,
        0x50,
        0x58,
        0x60,
        0x61,
        *mapper,
        *OBSERVED_INDIRECT_LOW_TARGETS,
        *TASK_FIXED_ENTRY_SEEDS,
        *extra_seeds,
    }
    q = deque(seeds)
    seen = set()
    branches = []
    upper = []
    jphl = []
    rsts = []
    while q:
        pc = q.popleft()
        if not 0 <= pc < 0x4000:
            continue
        while 0 <= pc < 0x4000 and pc not in seen:
            d = decode0(b, pc)
            if not d:
                break
            op, l, arg = d
            if op in UNDEF:
                break
            seen.add(pc)
            nxt = pc + l
            if op in CALLS:
                branches.append((pc, op, arg))
                if arg < 0x4000:
                    q.append(arg)
                elif arg < 0x8000:
                    upper.append((pc, op, arg))
            elif op in JPS:
                branches.append((pc, op, arg))
                if arg < 0x4000:
                    q.append(arg)
                elif arg < 0x8000:
                    upper.append((pc, op, arg))
                if op == 0xC3:
                    break
            elif op in JRS:
                if arg < 0x4000:
                    q.append(arg)
                if op == 0x18:
                    break
            elif op == 0xE9:
                jphl.append(pc)
                break
            elif op in RETS:
                if op in UNCOND_RET:
                    break
            elif op == 0x76:
                q.append(nxt)
                break
            elif op == 0x10:
                break
            elif op in (0xC7, 0xCF, 0xD7, 0xDF, 0xE7, 0xEF, 0xF7, 0xFF):
                rsts.append((pc, op))
            pc = nxt
    return mapper, seen, branches, upper, jphl, rsts


def prev_bank_value(b, i):
    if i >= 2 and b[i - 2] == 0x3E:
        return b[i - 1]
    if i >= 5 and b[i - 5] == 0x3E and b[i - 3 : i] == b"\xea\x73\xce":
        return b[i - 4]
    return None


def decode_bank(b, bank, addr):
    off = bank * BANK + (addr - 0x4000)
    op = b[off]
    l = LENGTH[op]
    arg = None
    if l == 3:
        arg = b[off + 1] | b[off + 2] << 8
    elif op in JRS:
        d = b[off + 1]
        d = d - 256 if d >= 128 else d
        arg = (addr + 2 + d) & 0xFFFF
    return op, l, arg


def inline_dispatch_targets(b, bank, pc):
    # Adjacent word tables follow LD HL,table / ADD A,L / LD L,A / carry /
    # LD A,[HL+] / LD H,[HL] / LD L,A / JP HL. The first handler starts after
    # the table, giving its checked extent without decoding its data as code.
    off = bank * BANK + pc - 0x4000
    if b[off : off + 1] != b"\x21" or b[off + 3 : off + 12] != bytes.fromhex("856f3001242a666fe9"):
        return ()
    table = int.from_bytes(b[off + 1 : off + 3], "little")
    if table != pc + 12:
        return ()
    start = off + 12
    end = int.from_bytes(b[start : start + 2], "little")
    if not table + 2 <= end <= min(table + 0x100, 0x8000) or (end - table) % 2:
        raise ValueError(f"invalid inline dispatch table at {bank}:${table:04X}")
    targets = tuple(int.from_bytes(b[i : i + 2], "little") for i in range(start, start + end - table, 2))
    if not all(end <= target < 0x8000 for target in targets):
        raise ValueError(f"invalid inline dispatch target at {bank}:${table:04X}")
    return targets


def banked_edges(b):
    seeds = set(OBSERVED_BANKED_ENTRY_POINTS) | {(1, 0x4002)} | {(1, t) for o in ITEM_TABLE if (t := b[o] | b[o + 1] << 8) >= 0x4000}
    # Add upper entry points that occur soon after an immediate mapper selection.
    sites = [i for i in range(0x3FFE) if b[i : i + 3] == b"\xea\x00\x21"]
    for idx, i in enumerate(sites):
        bank = prev_bank_value(b, i)
        if bank is None:
            continue
        bank &= 0x07
        if bank == 0:
            bank = 1
        end = sites[idx + 1] if idx + 1 < len(sites) else 0x4000
        pc = i + 3
        while pc < end and pc < i + 120:
            d = decode0(b, pc)
            if not d:
                break
            op, l, arg = d
            if op in CALLS | JPS and arg is not None and 0x4000 <= arg < 0x8000:
                seeds.add((bank, arg))
            if op in UNDEF:
                break
            pc += l
    edges = []
    rsts = []
    seen_by = {}
    for bank in sorted({x[0] for x in seeds}):
        if bank * BANK >= len(b):
            continue
        q = deque(a for k, a in seeds if k == bank)
        seen = set()
        while q:
            pc = q.popleft()
            if not 0x4000 <= pc < 0x8000:
                continue
            while 0x4000 <= pc < 0x8000 and pc not in seen:
                op, l, arg = decode_bank(b, bank, pc)
                seen.add(pc)
                nxt = pc + l
                if op == 0x21:
                    q.extend(inline_dispatch_targets(b, bank, pc))
                if op in UNDEF:
                    break
                if op in CALLS:
                    if arg < 0x4000:
                        edges.append((bank, pc, op, arg))
                    elif arg < 0x8000:
                        q.append(arg)
                elif op in JPS:
                    if arg < 0x4000:
                        edges.append((bank, pc, op, arg))
                    elif arg < 0x8000:
                        q.append(arg)
                    if op == 0xC3:
                        break
                elif op in JRS:
                    if 0x4000 <= arg < 0x8000:
                        q.append(arg)
                    if op == 0x18:
                        break
                elif op in (0xC7, 0xCF, 0xD7, 0xDF, 0xE7, 0xEF, 0xF7, 0xFF):
                    rsts.append((bank, pc, op))
                elif op in RETS and op in UNCOND_RET:
                    break
                elif op in (0xE9, 0x76, 0x10):
                    break
                pc = nxt
        seen_by[bank] = seen
    return seeds, seen_by, edges, rsts


HOT_UPPER = {0x4000, 0x452B, 0x55A0}
# Collision helpers that bank 1 calls for every enemy and bubble. They touch only RAM, so bank 1 gets its own copy.
LOCAL_RANGES = [(0x14E9, 0x1516), (0x2B79, 0x2BA0), (0x155E, 0x168F)]
LOCAL_COPY = 0x7CAF
LOCAL_COPIES = {}


def local_copies(b):
    out = bytearray()
    at = LOCAL_COPY
    for s, e in LOCAL_RANGES:
        for a in range(s, e):
            LOCAL_COPIES[a] = at + a - s
        out += b[s:e]
        at += e - s
    for x in (0x15C6, 0x15F4):
        k = LOCAL_COPIES[x] - LOCAL_COPY
        assert out[k : k + 3] == bytes.fromhex("cd1a16")
        n = LOCAL_COPIES[0x161A]
        out[k + 1] = n & 255
        out[k + 2] = n >> 8
    return bytes(out)


def oam_code():
    # $0260: 40 sprites from $C100 to $C000, in two alternating orders, chosen by the frame counter
    copy4 = bytes.fromhex("1a221c1a221c1a221c1a22")
    a = (
        bytes.fromhex("1100c1")
        + bytes.fromhex("1a221c") * 72
        + b"".join(copy4 + (bytes([0x1E, 0x48 + 8 * (k + 1)]) if k < 21 else b"\xc9") for k in range(22))
    )
    starts = [0xF4 - 8 * k for k in range(22)] + [0x44 - 4 * k for k in range(18)]
    z = bytes([0x11, starts[0], 0xC1]) + b"".join(copy4 + (bytes([0x1E, starts[k + 1]]) if k < 39 else b"\xc9") for k in range(40))
    head = bytes.fromhex("2100c0f0930f30") + b"\x00"  # LD HL,$C000 / LDH A,[$93] / RRCA / JR NC
    far = 0x7AA9 + len(head) + 3 + len(a)  # the even list is too far for JR
    head = bytes.fromhex("2100c0f0930f") + bytes([0xD2])  # JP NC
    far = 0x7AA9 + len(head) + 2 + len(a)
    return head + bytes([far & 255, far >> 8]) + a + z


def attr_patches(v, out, sym):
    call = lambda n: bytes([0xCD, sym[n] & 255, sym[n] >> 8])

    def put(m, o, old, new):
        assert bytes(m[o : o + len(old)]) == old and len(old) == len(new), hex(o)
        m[o : o + len(old)] = new

    for pc in (0x2275, 0x2283):
        put(v, pc, bytes.fromhex("e6f002"), call("host_attr"))
    for pc in (0x228D, 0x229D):
        put(v, pc, bytes.fromhex("e6f0ee2002"), call("host_attr_flip") + bytes([0x18, 0]))
    u = lambda bank, pc: (BASE + bank) * BANK + pc - 0x4000
    put(v, 0x0C7B, bytes.fromhex("cd80ff"), call("host_dma"))
    for pc in (0x171F,):
        put(v, pc, bytes.fromhex("f044fe91"), call("host_wait") + bytes(1))
    put(out, u(6, 0x4E18), bytes.fromhex("4f110ac1"), call("host_big_attr") + bytes(1))
    put(out, u(6, 0x4E2A), bytes.fromhex("ee204f"), call("host_big_attr_flip"))
    put(out, u(3, 0x70D2), bytes.fromhex("3e90"), bytes.fromhex("3e91"))


def make_asm(upper_targets, low_targets):
    lines = [r"""
DEF MBC5_ROM EQU $2100
DEF MBC5_HI  EQU $3000
DEF MBC5_RAM EQU $4000
DEF H_A      EQU $FFEB
DEF H_LOG    EQU $FFD6
DEF H_L      EQU $FFF5
DEF H_H      EQU $FFF6
DEF V0       EQU $40
DEF OAM_CODE EQU $7AA9
DEF D0       EQU @FIXED_DATA_BANK@

; All game code runs with interrupts off, inside the VBlank handler or before the first EI, so H_A, H_L and H_H need no saving.
; Neither macro changes a flag.
MACRO map_v0                 ; clobbers A
    ld a,V0
    ld [MBC5_ROM],a
ENDM
MACRO map_game               ; clobbers A: the bank the game last selected
    ldh a,[H_LOG]
    set 6,a
    ld [MBC5_ROM],a
ENDM
MACRO map_v0_af
    ldh [H_A],a
    map_v0
    ldh a,[H_A]
ENDM
MACRO map_game_af
    ldh [H_A],a
    map_game
    ldh a,[H_A]
ENDM

SECTION "rst00", ROM0[$0000]
    ldh a,[$FFA9]
    ld l,a
    ldh a,[$FFAA]
    jr host_rst00_tail
SECTION "rst08", ROM0[$0008]
host_rst08:
    jp host_indirect_jp
host_rst00_tail:
    ld h,a
    set 6,h
    jp hl
SECTION "rst10", ROM0[$0010]
    jp obj_sort
SECTION "rst18", ROM0[$0018]
    rst $38
SECTION "rst20", ROM0[$0020]
    jp host_palette_bgp
SECTION "rst28", ROM0[$0028]
    jp host_palette_obp0
SECTION "rst30", ROM0[$0030]
    jp host_palette_obp1
SECTION "rst38", ROM0[$0038]
    jp host_rst38
SECTION "vblank", ROM0[$0040]
    jp $FFD2
SECTION "lcdirq", ROM0[$0048]
    reti
SECTION "timerirq", ROM0[$0050]
    reti
SECTION "serialirq", ROM0[$0058]
    reti
SECTION "joyirq", ROM0[$0060]
    reti
SECTION "entry", ROM0[$0100]
    nop
    jp host_launcher

SECTION "host", ROM0[$1665]
host_launcher::
    xor a
    ld [MBC5_HI],a
    ; SRAM banks: Classic 0, this game 1, Part 2 2.
    ; BB1's save patch only toggles SRAM enable at $0000 and never writes
    ; the MBC1 RAM-bank range, so selecting MBC5 RAM bank 1 here isolates all
    ; of its $A000 accesses without changing the save code.
    ld a,$01
    ld [MBC5_RAM],a
    xor a
    inc a
    ldh [H_LOG],a
    ld a,V0
    ld [MBC5_ROM],a
    jp $4150

host_after_hram_clear::
    ; Startup clears $FF8A-$FFFC, so set the logical bank again. A is dead here.
    ld hl,$FFD2              ; the VBlank vector's jump, also cleared
    ld a,$C3
    ld [hl+],a
    ld a,$6F
    ld [hl+],a
    ld [hl],$4C
    ld a,$01
    ldh [H_LOG],a
    jp $41F2


host_rst38::
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ; RST $38 owns a real continuation; RST $08 contributes the discardable
    ; dispatch frame consumed by host_indirect_jp.
    rst $08

; RST $00 replacement for JP HL in relocated bank 0. Logical fixed-bank
; targets (<$4000) can be jumped to directly at +$4000 while V0 remains mapped.
; Logical upper-bank targets need a trampoline: map H_LOG, CALL the target, then
; restore V0 before returning through the JP-HL caller's existing stack frame.
; Preserve the flags that the original JP HL would have left untouched.
host_indirect_jp::
    inc sp                   ; drop the RST's own return address
    inc sp
    bit 6,h
    jr nz,host_indirect_upper
    set 6,h
    jp hl
; The enemy dispatcher at $29DF: LD A,[HL+] / LD H,[HL] / LD L,A / JP HL through a fixed-bank table of bank-1 handlers.
host_enemy_dispatch::
    ld a,[hl+]
    ld h,[hl]
    ld l,a
host_indirect_upper:
    map_game_af
    call host_jp_hl
    map_v0_af
    ret
; Any other call into the game's upper bank, or from there into the fixed bank: CALL host_far_up (or _low) / DW target.
host_far_up::
    ldh [H_A],a
    ld a,l
    ldh [H_L],a
    ld a,h
    ldh [H_H],a
    pop hl
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    call .go
    map_v0_af
    ret
.go:
    push hl
    map_game
    jr host_far_regs
host_far_low::
    ldh [H_A],a
    ld a,l
    ldh [H_L],a
    ld a,h
    ldh [H_H],a
    pop hl
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    call .go
    map_game_af
    ret
.go:
    push hl
    map_v0
host_far_regs:
    ldh a,[H_L]
    ld l,a
    ldh a,[H_H]
    ld h,a
    ldh a,[H_A]
    ret                      ; to the target
; The originals run in Game Boy mode, where the sprite further left is in front. In Game Boy Color mode the first one in
; OAM is in front. Put the finished sprite table at $C000 in left-to-right order when this frame has time to spare.
; Frames with more than 10 sprites on a line keep the game's own order, which decides which ones are dropped.
; The ordered copy goes to $CC00, which neither game uses, and the DMA routine's source page at $FF81 selects it.
; Works in WRAM bank 2: page $D0 sprite copies, $D1 list heads by X/8 and line counts, $D2 next links. No stack use while
; that bank is mapped. Clobbers all registers.
obj_sort::
    ldh a,[$FF81]
    cp $CC                   ; done already
    ret z
    ldh a,[$FF0F]            ; the next frame is already due
    rrca
    ret c
    ldh a,[$FF44]
    cp 112
    jr c,.time
    cp 144
    ret c
.time:
    ld a,2
    ldh [$FF70],a
    ld hl,$D100
    ld a,$FF
    ld c,6
.heads:
REPT 4
    ld [hl+],a
ENDR
    dec c
    jr nz,.heads
    ld l,$20
    xor a
    ld c,6
.counts:
REPT 4
    ld [hl+],a
ENDR
    dec c
    jr nz,.counts
    ld e,$9C
.sprite:
    ld d,$C0
    ld a,[de]
    dec a
    cp $9F
    jp nc,.next              ; off screen
    inc a
    ld h,$D0
    ld l,e
    ld [hl+],a
    ld c,a
    inc e
    ld a,[de]
    ld [hl+],a
    ld b,a
    inc e
    ld a,[de]
    ld [hl+],a
    inc e
    ld a,[de]
    bit 4,a                  ; second object palette
    jr z,.attribute
    set 0,a
.attribute:
    ld [hl],a
    ; line counts, in bands of 8 lines
    ld a,c
    rrca
    rrca
    rrca
    and $1F
    or $20
    ld l,a
    ld h,$D1
    ld a,10
    inc [hl]
    cp [hl]
    jp c,.crowded
    inc l
    inc [hl]
    cp [hl]
    jp c,.crowded
    ld a,c
    and 7
    jp z,.aligned
    inc l
    inc [hl]
    ld a,10
    cp [hl]
    jp c,.crowded
.counted:
.aligned:
    ld a,b
    rrca
    rrca
    rrca
    and $1F
    cp 24
    jp nc,.offscreen
    ld l,a
.walk:                       ; HL = link to look at
    ld a,[hl]
    inc a
    jr z,.insert
    ld d,h
    ld c,l                   ; DC = that link
    ld l,a                   ; node + 1 = its X
    ld h,$D0
    ld a,[hl]
    cp b
    jr nc,.before
    ld h,$D2
    dec l
    jr .walk
.before:
    ld h,d
    ld l,c
.insert:                     ; new node E-3 goes in at link HL
    ld a,e
    sub 3
    ld e,a
    ld b,[hl]
    ld [hl],e
    ld l,e
    ld h,$D2
    ld [hl],b
    jr .next2
.offscreen:
    dec e
    dec e
    dec e
    ; right of the screen: still counted for its lines, never drawn, and dropped here
.next:
.next2:
    ld a,e
    sub 4
    ld e,a
    jp nc,.sprite
    ldh a,[$FF44]
    cp 128
    jr c,.emit
    cp 144
    jp c,.done
.emit:
    ld de,$CC00
    ld c,0                   ; bucket
.bucket:
    ld h,$D1
    ld l,c
.node:
    ld a,[hl]
    cp $FF
    jr z,.bucket_done
    ld l,a
    ld b,a
    ld h,$D0
REPT 3
    ld a,[hl+]
    ld [de],a
    inc e
ENDR
    ld a,[hl]
    ld [de],a
    inc e
    ld h,$D2
    ld l,b
    jr .node
.bucket_done:
    inc c
    ld a,c
    cp 24
    jr c,.bucket
    ld h,d
    ld l,e
    xor a
.clear:                      ; the rest off screen
    ld b,a
    ld a,l
    cp $A0
    jr nc,.sorted
    ld a,b
    ld [hl+],a
    inc l
    inc l
    inc l
    jr .clear
.sorted:
    ld a,$CC
    ldh [$FF81],a
    jp .done
; More than 10 sprites touch a band of 8 lines. Count each line; a real overflow keeps the game's own order.
.crowded:
    ld l,$F0
    ld [hl],e
    inc l
    ld [hl],b
    ldh a,[$FF44]
    cp 104
    jr c,.crowded_time
    cp 144
    jp c,.done
.crowded_time:
    ld hl,$D300
    xor a
    ld c,22
.lines:
REPT 8
    ld [hl+],a
ENDR
    dec c
    jr nz,.lines
    ld de,$C09C
.ends:
    ld a,[de]
    ld l,a
    dec a
    cp $9F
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
    jr nc,.ends
    ld l,0
    xor a
    ld b,11
REPT 16
    add [hl]
    inc l
ENDR
.line:
REPT 2
    add [hl]
    cp b
    jp nc,.done
    inc l
ENDR
    ld c,a
    ld a,l
    cp 160
    ld a,c
    jr c,.line
    ld hl,$D120
    xor a
    ld c,6
.recount:
REPT 4
    ld [hl+],a
ENDR
    dec c
    jr nz,.recount
    ld l,$F0
    ld e,[hl]
    inc l
    ld b,[hl]
    ld d,$C0
    jp .counted
.done:
    ld a,1
    ldh [$FF70],a
    ret

; After the sprite DMA: the next table starts out in the game's own order.
host_dma::
    call $FF80
    ld a,$C0
    ldh [$FF81],a
    ret
; The game's waits for line $91, LDH A,[$44] / CP $91: order the sprites here when there is time.
host_wait::
    ldh a,[$FF81]
    cp $CC
    jr z,.wait
    ldh a,[$FF44]
    cp 96
    jr nc,.wait
    push bc
    push de
    push hl
    call obj_sort
    pop hl
    pop de
    pop bc
.wait:
    ldh a,[$FF44]
    cp $91
    ret
; Sprites on the second object palette (attribute bit 4) also need Game Boy Color palette 1 (bit 0).
host_attr::                  ; AND $F0 / LD [BC],A
    and $F0
host_attr_store:
    bit 4,a
    jr z,.store
    inc a
.store:
    ld [bc],a
    ret
host_attr_flip::             ; AND $F0 / XOR $20 / LD [BC],A
    and $F0
    xor $20
    jr host_attr_store
host_big_attr::              ; LD C,A / LD DE,$C10A
    ld de,$C10A
    jr host_big_attr_c
host_big_attr_flip::         ; XOR $20 / LD C,A
    xor $20
host_big_attr_c:
    ld c,a
    bit 4,a
    ret z
    inc c
    ret
; Sprite table build $0260, unrolled in spare bank-2 space.
host_oam_build::
    ld a,V0|2
    ld [MBC5_ROM],a
    call OAM_CODE
    map_v0
    ret
host_jp_hl:
    jp hl
host_vblank_tail::
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    set 6,h
    jp hl

; Palette hooks used by RST $20/$28/$30. Each preserves the behavior of the
; replaced two-byte `ldh [$FF47/$FF48/$FF49],a`, then mirrors the DMG 2-bit
; shade mapping into native CGB palette RAM. All caller registers and flags are
; restored exactly; only CGB palette RAM is additional state.
host_palette_bgp::
    ldh [$FF47],a
    push af
    push bc
    push hl
    ld b,a
    ld a,$80
    ld c,$68
    jr host_palette_write
host_palette_obp0::
    ldh [$FF48],a
    push af
    push bc
    push hl
    ld b,a
    ld a,$80
    jr host_palette_obj
host_palette_obp1::
    ldh [$FF49],a
    push af
    push bc
    push hl
    ld b,a
    ld a,$88
host_palette_obj:
    ld c,$6A
host_palette_write:
    ldh [c],a
    inc c
    ld h,4
.color:
    ld a,b
    and 3
    add a
    add LOW(host_gray_colors)
    ld l,a
    push hl
    ld h,HIGH(host_gray_colors)
.wait:                       ; palette memory is closed while a line is drawn
    ldh a,[$FF41]
    and 2
    jr nz,.wait
    ld a,[hl+]
    ldh [c],a
    ld a,[hl]
    ldh [c],a
    pop hl
    srl b
    srl b
    dec h
    jr nz,.color
    pop hl
    pop bc
    pop af
    ret

    ASSERT HIGH(host_gray_colors) == HIGH(host_gray_colors+7)
host_gray_colors::
    ; 5-bit RGB levels 31, 19, 11, 0.
    dw $7FFF,$4E73,$2D6B,$0000

; BB1 fixed routine $021E copies BC bytes [HL+] -> [DE+] while the
; currently selected MBC1 upper bank supplies the source. Relocated fixed-bank
; code cannot see that bank, so execute the identical loop from real ROM0.
host_bb1_copy_bc::
    map_game
.loop:
    ld a,[hl+]
    ld [de],a
    inc de
    dec bc
    ld a,b
    or c
    jr nz,.loop
    map_v0_af
    ret

; BB1 fixed routine $16D7 parses a transfer command stream through DE. The
; stream itself lives in the selected upper ROM bank (title transition uses
; bank 1 $6498: 08 1F 6F), while relocated fixed code normally keeps V0
; physically mapped. Entry replaces logical $16E3-$16E5 with a JP here.
; Reproduce $16E3-$16F1 from real ROM0 so DE sees H_LOG, then restore V0
; and continue at relocated logical $16F2 (or $1705 for the zero terminator).
host_bb1_transfer_stream_entry::
    ; Transfer streams may live either in the selected upper bank (title path)
    ; or in fixed BB1 ROM below $4000 (round-start path). Host ROM0 occupies
    ; low CPU addresses, so fixed-source streams must be read through the
    ; relocated V0 window at DE+$4000 and then have DE restored to logical form.
    bit 6,d
    jr z,.fixed_source
    map_game
.upper_read:
    ld a,[de]
    or a
    jr z,.upper_done
    inc l
    ld b,a
    ld [hl+],a
    inc l
    inc de
    ld a,[de]
    ld [hl+],a
    inc de
    ld a,[de]
    ld [hl],a
    inc de
    map_v0_af
    jp $56F2
.upper_done:
    map_v0_af
    jp $5705
.fixed_source:
    set 6,d
    ld a,[de]
    or a
    jr z,.fixed_done
    inc l
    ld b,a
    ld [hl+],a
    inc l
    inc de
    ld a,[de]
    ld [hl+],a
    inc de
    ld a,[de]
    ld [hl],a
    inc de
    res 6,d
    jp $56F2
.fixed_done:
    res 6,d
    jp $5705

; BB1 fixed routine $170E performs a VBlank-timed transfer from the currently
; selected logical ROM bank through DE into VRAM through HL, 32 bytes per B
; block. Relocated fixed code keeps V0 physically mapped, so execute each
; 32-byte inner block from real ROM0 while exposing H_LOG, then restore V0.
; The fixed-source branch also supports logical DE<$4000 by reading the same
; bytes from the relocated V0 window at DE+$4000.
host_bb1_copy_vram32::
    ld c,$20
    bit 6,d
    jr z,.fixed_source
    map_game
.copy_upper:
    ld a,[de]
    inc de
    ld [hl+],a
    dec c
    jr nz,.copy_upper
    map_v0_af
    ret
.fixed_source:
    set 6,d
.copy_fixed:
    ld a,[de]
    inc de
    ld [hl+],a
    dec c
    jr nz,.copy_fixed
    res 6,d
    ret


; BB1 fixed routine $1B5D copies eight 2-byte records from the currently
; selected upper bank at $5F67 into a sparse WRAM table at $C112. Relocated
; fixed code sees V0 in the switchable window, so perform the source reads from
; real host ROM0 while H_LOG is physically mapped. The following XOR A at
; logical $1B90 overwrites A/F, so only C/DE/HL postconditions matter here.
host_bb1_copy_c112_table::
    ld de,$C112
    ld hl,$5F67
    ld c,$08
    map_game
.loop:
    ld a,[hl+]
    ld [de],a
    inc e
    ld a,[hl+]
    ld [de],a
    inc e
    inc e
    inc e
    dec c
    jr nz,.loop
    map_v0
    ret

"""]
    for t in sorted(upper_targets):
        if t == 0x609A:
            # Game-over entry is reached by JP and exits through the main loop.
            lines.append("""
host_upper_609a::
    map_game_af
    jp $609A
""")
            continue
        dest = SHADOW_6FD1 if t == 0x6FD1 else t
        if t in HOT_UPPER:
            lines.append(f"""\nhost_upper_{t:04x}::\n    map_game_af\n    call ${dest:04X}\n    map_v0_af\n    ret\n""")
        else:
            lines.append(f"""\nhost_upper_{t:04x}::\n    call host_far_up\n    dw ${dest:04X}\n""")
    # $021E is special: upper-bank callers rely on their current ROM bank as the
    # copy source. Because this wrapper executes from real ROM0, leave the upper
    # mapping untouched and reproduce $021E directly, then RET to that same bank.
    if 0x021E in low_targets:
        lines.append("""
host_low_021e::
.loop:
    ld a,[hl+]
    ld [de],a
    inc de
    dec bc
    ld a,b
    or c
    jr nz,.loop
    ret
""")
    if 0x0465 in low_targets:
        lines.append("""
host_low_0465::
    map_v0_af
    call $4465
host_low_0465_resume::
    map_game_af
    ret
""")
    if 0x0324 in low_targets:
        lines.append(r"""
; Banked queue callers need their selected ROM window to remain visible.
host_low_0324::
    ldh a,[$FF8F]
    or a
    ret z
    ldh a,[$FF8E]
    ld l,a
    ld a,h
    ld h,$DD
    ld [hl+],a
    ld [hl],c
    inc l
    ld [hl],b
    inc l
    ld b,a
    ldh a,[$FF8F]
    ld c,a
.copy:
    ld a,[de]
    ld [hl+],a
    inc de
    dec c
    jr z,.done
    dec b
    jr nz,.copy
.done:
    ld [hl],$00
    ld a,l
    ld hl,$FF8E
    ld [hl+],a
    ld a,c
    ld [hl],a
    ret
""")
    for t in sorted(low_targets):
        if t in (0x05BA, 0x05CB):
            # These main-loop exits never return to the banked game-over caller.
            lines.append(f"""
host_low_{t:04x}::
    map_v0_af
    jp ${t+0x4000:04X}
""")
            continue
        if t in (0x021E, 0x0324, 0x034A, 0x0465):
            continue
        if t in LOCAL_COPIES:
            continue
        lines.append(f"""
host_low_{t:04x}::
    call host_far_low
    dw ${t+0x4000:04X}
""")
    lines.append(r"""
; Read a bank-1 round-intro transfer pointer with the native HL/AF result.
host_bb1_intro_pointer::
    push af
    map_game
    ld e,[hl]
    inc hl
    ld d,[hl]
    map_v0
    pop af
    ret

; Original logical $1870-$1889 indexes a word table in H_LOG and copies the
; selected eight-byte round payload to HRAM $FFB5-$FFBC. Execute that block
; from real ROM0 while the logical upper bank is physically visible, then
; restore V0 without changing the original final AF/register state.
host_bb1_round_payload::
    map_game
    ld hl,$4000
    add hl,de
    ld a,[hl+]
    ld [$C22B],a
    ld a,[hl-]
    ld [$C22C],a
    ld l,[hl]
    ld h,a
    ld de,$FFB5
    ld b,$08
.copy:
    ld a,[hl+]
    ld [de],a
    inc e
    dec b
    jr nz,.copy
    ld a,b
    map_v0_af
    ret
""")
    lines.append(r"""
; Each VBlank tile-pair source can address fixed or selected-upper ROM.
host_bb1_tile_pair::
    ld hl,$FFAB
    ld [hl],$CF
    inc l
    ld [hl],$17
    inc l
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld b,$20
    push af
    call host_bb1_tile_source_hl
    pop af
.wait:
    call host_wait
    jr c,.wait
.first:
    ld a,[hl+]
    ld [de],a
    inc e
    dec b
    jr nz,.first
    ld hl,$FFAF
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld b,$20
    push af
    call host_bb1_tile_source_hl
    pop af
.second:
    ld a,[hl+]
    ld [de],a
    inc e
    dec b
    jr nz,.second
    push af
    ldh a,[$FFB0]
    bit 6,a
    jr nz,.keep_high
    res 6,h
.keep_high:
    map_v0
    pop af
    jp $4CB8
host_bb1_tile_source_hl::
    bit 6,h
    jr nz,.game
    set 6,h
    map_v0
    ret
.game:
    map_game
    ret
""")
    lines.append(r"""
; Copy the fixed-ROM layout header while preserving its logical continuation.
host_bb1_layout_header::
    set 6,h
.loop:
    ld a,[hl+]
    ld [de],a
    inc e
    dec b
    jr nz,.loop
    res 6,h
    ret
""")
    lines.append(r"""
; Sprite tile streams use logical bank 3 for both 32-byte blocks.
host_bb1_sprite_pair::
    ld hl,$FF9E
    ld a,[hl]
    or a
    jp z,$4CB8
    ld a,$03
    ldh [H_LOG],a
    set 6,a
    ld [MBC5_ROM],a
    ld de,$8000
    ld [hl],$00
    inc l
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld b,$20
.wait:
    call host_wait
    jr c,.wait
.first:
    ld a,[hl+]
    ld [de],a
    inc e
    dec b
    jr nz,.first
    ld hl,$FFA1
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    ld b,$20
.second:
    ld a,[hl+]
    ld [de],a
    inc e
    dec b
    jr nz,.second
    ld a,$01
    ldh [H_LOG],a
    map_v0_af
    jp $4CB8
""")
    lines.append(r"""
; The 64-byte transfers use bank-3 graphics and fixed or banked descriptors.
host_bb1_graphics64::
    ld a,$03
    ldh [H_LOG],a
    set 6,a
    ld [MBC5_ROM],a
    ld hl,$FFAB
    ld [hl],$CF
    inc l
    ld [hl],$17
    inc l
    ld e,[hl]
    inc l
    ld d,[hl]
    inc l
    ld a,[hl+]
    ld h,[hl]
    ld l,a
    jr host_bb1_graphics64_copy
host_bb1_graphics64_stream::
    ld a,$03
    ldh [H_LOG],a
    set 6,a
    ld [MBC5_ROM],a
    ld hl,$FFAD
    ld c,[hl]
    inc l
    ld b,[hl]
    call host_bb1_graphics_descriptor_bc
    ld [hl],b
    dec l
    ld [hl],c
    inc l
    inc l
    ld a,[hl]
    ld c,a
    add $40
    ld [hl+],a
    ld a,[hl]
    ld b,a
    adc $00
    ld [hl],a
    ld l,c
    ld h,b
host_bb1_graphics64_copy::
    bit 7,d
    jr nz,.direct
    bit 6,d
    jr nz,.direct
    set 6,d
    ld a,D0
    ld [MBC5_ROM],a
    call .block
    res 6,d
    jr .done
.direct:
    call .block
.done:
    ld a,$01
    ldh [H_LOG],a
    map_v0_af
    jp $4CB8
.block:
    ld b,$40
.wait:
    call host_wait
    jr c,.wait
.copy:
    ld a,[de]
    ld [hl+],a
    inc de
    dec b
    jr nz,.copy
    ret
host_bb1_graphics_descriptor_bc::
    bit 7,b
    jr nz,.read
    bit 6,b
    jr nz,.read
    set 6,b
    ld a,D0
    ld [MBC5_ROM],a
    call .read
    res 6,b
    ld a,V0|3
    ld [MBC5_ROM],a
    ret
.read:
    ld a,[bc]
    ld e,a
    inc bc
    ld a,[bc]
    ld d,a
    inc bc
    ret
""")
    lines.append(r"""
; Read the enemy pointer table and records while bank 3 is physically visible.
host_bb1_enemy_records::
    ld a,$03
    ldh [H_LOG],a
    set 6,a
    ld [MBC5_ROM],a
    ld a,[$C200]
    add a
    ld e,a
    ld d,$00
    ld hl,$5FC0
    add hl,de
    ld e,[hl]
    inc hl
    ld d,[hl]
    ld hl,$C600
    ld c,l
    xor a
    ldh [$FFC3],a
.next:
    ld l,c
    ld a,[de]
    cp $FF
    jr z,.done
    inc de
    ld [hl],$10
    inc l
    ld b,a
    and $7F
    ld [hl+],a
    ld a,[de]
    inc de
    ld [hl+],a
    ld [hl],$00
    inc l
    ld a,[de]
    inc de
    ld [hl+],a
    ld [hl],$00
    ld a,c
    add $0C
    ld l,a
    ld a,b
    and $80
    ld b,a
    ld [hl+],a
    xor $80
    ld [hl],a
    ld a,c
    add $10
    ld l,a
    xor a
    ld [hl+],a
    ld [hl],a
    ld a,c
    add $1B
    ld l,a
    ld a,b
    or $20
    ld [hl+],a
    xor a
    ld [hl+],a
    ld [hl+],a
    ld [hl+],a
    ld [hl+],a
    inc l
    ld [hl+],a
    dec a
    ld [hl],a
    ldh a,[$FFC3]
    inc a
    ldh [$FFC3],a
    ld a,c
    add $24
    ld c,a
    cp $FC
    jr c,.next
.done:
    ld a,$01
    ldh [H_LOG],a
    map_v0_af
    jp $6F35
""")
    lines.append(r"""
; Background rows can use either fixed-ROM descriptors or bank-4 streams.
host_bb1_background_swap::
    call host_bb1_background_read_bc
    swap a
    ret
host_bb1_background_emit_low::
    call host_bb1_background_read_bc
    jp $7846
host_bb1_background_read_bc::
    bit 6,b
    jr nz,.upper
    push hl
    ld h,b
    ld l,c
    set 6,h
    ld a,[hl]
    pop hl
    ret
.upper:
    map_game
    ld a,[bc]
    map_v0_af
    ret
""")
    lines.append(r"""
; Multirow queue sources may be fixed ROM, selected-upper ROM, or RAM.
host_bb1_multirow_byte::
    push af
    bit 7,d
    jr nz,.ram
    bit 6,d
    jr z,.fixed
    map_game
    pop af
    ld a,[de]
    map_v0_af
    jr .store
.fixed:
    set 6,d
    pop af
    ld a,[de]
    res 6,d
    jr .store
.ram:
    pop af
    ld a,[de]
.store:
    ld [hl+],a
    inc de
    ret

; Fixed queue callers can also enqueue selected-upper-ROM graphics.
host_bb1_queue_copy::
    ldh a,[$FF8F]
    or a
    ret z
    bit 7,d
    jr nz,.ram
    bit 6,d
    jr z,.fixed
    map_game_af
    call host_low_0324
    map_v0_af
    ret
.fixed:
    set 6,d
.ram:
    jp $4328
""")
    lines.append(r"""
; The banked cooperative task must enter its bank-1 code, not relocated $0669.
host_task_4669::
    push af
    ld a,$01
    ldh [H_LOG],a
    set 6,a
    ld [MBC5_ROM],a
    pop af
    jp $4669
""")
    lines.append(r"""
; Death animation pointers at bank-1 $5F5F/$5F63 supply both sprite blocks.
host_bb1_death_sprite_pointers::
    map_game
    ld a,[hl+]
    add $00
    ld [de],a
    inc e
    ld a,[hl+]
    adc $40
    ld [de],a
    inc e
    ld a,[hl+]
    add $00
    ld [de],a
    inc e
    ld a,[hl+]
    adc $40
    ld [de],a
    map_v0_af
    ret
""")
    lines.append(r"""
; $14AB-$14CC: one background row, with its source (fixed bank or the game's upper bank) mapped once.
host_bb1_background_row::
    bit 6,b
    jr nz,.upper
    set 6,b
    call .row
    res 6,b
    ret
.upper:
    map_game
    call .row
    map_v0
    ret
.row:
    ld a,[bc]
    swap a
    and $0F
    ld [hl+],a
    ld a,$24
    jr nz,.high
    ld a,[$C20F]
.high:
    ld [de],a
    inc e
    ld a,[bc]
    and $0F
    ld [hl+],a
    ld a,$24
    jr nz,.low
    ld a,[$C20F]
.low:
    ld [de],a
    inc bc
    inc e
    ld a,e
    cp $FE
    jr nz,.row
    ret
; $034A for upper-bank callers, whose data is mapped already. A fixed-bank source takes the slow way.
host_low_034a::
    ld a,d
    cp $40
    jr nc,.direct
    call host_far_low
    dw $434A
.direct:
    ldh a,[$FF8F]
    or a
    ret z
    ldh a,[$FF8E]
    ld l,a
    ld a,h
    ldh [$FF90],a
    and $0F
    ld h,$DD
    ld [hl+],a
    ld [hl],c
    inc l
    ld [hl],b
    inc l
    ld b,a
    ldh a,[$FF8F]
    ld c,a
.byte:
    ld a,[de]
    ld [hl+],a
    inc de
    dec c
    jp z,host_low_0324.done
    dec b
    jr nz,.byte
    ldh a,[$FF90]
    sub $10
    ld b,a
    and $F0
    jp z,host_low_0324.done
    ld a,b
    ldh [$FF90],a
    and $0F
    ld [hl],a
    ld b,a
    push bc
    ld b,h
    ldh a,[$FF8E]
    ld c,a
    ld a,l
    ldh [$FF8E],a
    inc l
    inc c
    ld a,[bc]
    add $20
    ld [hl+],a
    inc c
    ld a,[bc]
    adc $00
    ld [hl+],a
    pop bc
    jr .byte
""")
    lines.append(r"""
; Round-object coordinates are stored after the selected bank's layout header.
host_bb1_object_coordinates::
    map_game_af
    ld a,[de]
    inc de
    ld [hl+],a
    ld a,[de]
    inc de
    ld [hl+],a
    map_v0_af
    ret
""")
    lines.append("\nhost_end::\n")
    return "".join(lines).replace("@FIXED_DATA_BANK@", f"${FIXED_DATA_PHYS:02X}")


def put16(buf, off, v):
    buf[off + 1] = v & 255
    buf[off + 2] = v >> 8


def build(classic, bb1, work):
    """Return a 2 MiB image holding Classic and this game, and the host's symbols. The menu is not in it."""
    # First pass discovers the normal fixed-bank graph. Banked routines can call
    # additional fixed routines that are not otherwise reachable from bank 0. Discover
    # those edges, then feed every low target back into fixed CFG discovery so the
    # relocated routine subtree is rewritten recursively rather than copied verbatim.
    mapper0, seen0, branches0, upper0, jphl0, rsts0 = discover_bank0(bb1)
    seeds, seen_b, back, rsts_b = banked_edges(bb1)
    low_targets = {t for *_, t in back}
    mapper, seen, branches, upper, jphl, rsts = discover_bank0(bb1, low_targets)
    assert mapper == mapper0
    palette_regs = {0x47: 0xE7, 0x48: 0xEF, 0x49: 0xF7}  # RST $20/$28/$30
    fixed_palette_sites = [
        (pc, bb1[pc + 1]) for pc in sorted(seen) if bb1[pc] == 0xE0 and pc + 1 < len(bb1) and bb1[pc + 1] in palette_regs
    ]
    banked_palette_sites = []
    for bank, pcs in seen_b.items():
        for pc in sorted(pcs):
            off = bank * BANK + (pc - 0x4000)
            if bb1[off] == 0xE0 and bb1[off + 1] in palette_regs:
                banked_palette_sites.append((bank, pc, bb1[off + 1]))
    upper_targets = {t for _, _, t in upper}
    # Nonreturning game-over tails must not acquire host return frames.
    for pc, op, target in upper:
        if target == 0x609A:
            assert op == 0xC3 and pc in (0x07AF, 0x3A6A), (hex(pc), hex(op))
    for bank, pc, target in ((1, 0x61EB, 0x05CB), (1, 0x61F1, 0x05BA)):
        off = bank * BANK + pc - 0x4000
        assert bb1[off : off + 3] == bytes([0xC3, target & 255, target >> 8])
        assert (bank, pc, 0xC3, target) in back
    assert {(bank, pc, op, target) for bank, pc, op, target in back if target in (0x05BA, 0x05CB)} == {
        (1, 0x61EB, 0xC3, 0x05CB),
        (1, 0x61F1, 0xC3, 0x05BA),
    }
    # Returning CALL/JP edges share a wrapper; nonreturning game-over tails
    # map and jump without retaining a host continuation.
    local = local_copies(bb1)
    oam = oam_code()
    asm = make_asm(upper_targets, low_targets)
    host, sym = assemble(work, "part1", asm)
    assert sym["host_end"] < HOST_LIMIT, (hex(sym["host_end"]), hex(HOST_LIMIT))

    out = bytearray([0xFF]) * 0x200000
    out[: len(classic)] = classic
    out[0x40 * BANK : 0x48 * BANK] = bb1
    for bank, addr, code in ((1, LOCAL_COPY, local), (2, 0x7AA9, oam)):
        o = (BASE + bank) * BANK + addr - 0x4000
        assert set(out[o : o + len(code)]) <= {0, 0xFF}, (bank, hex(addr), len(code))
        out[o : o + len(code)] = code
    # Graphics descriptors can consume original instruction bytes as data.
    # Keep that read-only view separate from relocated executable fixed ROM.
    data_start = FIXED_DATA_PHYS * BANK
    assert bytes(out[data_start : data_start + BANK]) == bytes([0xFF]) * BANK
    out[data_start : data_start + BANK] = bb1[:BANK]
    out[0x148] = 0x06
    out[0x149] = 0x03

    # An illegal instruction in place of Classic's code stops the game at once if it ever runs that code by mistake. The
    # finished collection has Classic's own bytes here.
    out[0x0068:0x0100] = bytes([0xD3]) * (0x100 - 0x68)
    out[0x0150:HOST_ORG] = bytes([0xD3]) * (HOST_ORG - 0x150)
    # Copy host vectors, entry and fixed host service area only.
    out[0x0000:0x0061] = host[0x0000:0x0061]
    out[0x0100:0x0104] = host[0x0100:0x0104]
    out[HOST_ORG : sym["host_end"]] = host[HOST_ORG : sym["host_end"]]

    # Rewrite BB1 virtual bank 0 in its embedded physical bank.
    voff = BASE * BANK
    v = bytearray(bb1[:BANK])
    # Every literal MBC1 ROM-bank write becomes a logical-state write in HRAM.
    # LDH [$D6],A + NOP is exactly three bytes and 16 cycles, matching the original
    # LD [$2100],A timing while preserving registers/flags. A CALL here would
    # slow down the graphics copies that must end inside VBlank.
    for i in sorted(mapper):
        assert v[i : i + 3] == b"\xea\x00\x21"
        v[i : i + 3] = bytes([0xE0, 0xD6, 0x00])
    # Relocate direct fixed-bank control flow and redirect calls into selected upper banks.
    upper_by_pc = {pc: t for pc, op, t in upper}
    for pc, op, t in branches:
        if pc in upper_by_pc:
            lab = f"host_upper_{t:04x}"
            put16(v, pc, sym[lab])
        elif t < 0x4000:
            put16(v, pc, t + 0x4000)
    # JP HL -> RST $08. BB1's original RST $08 is itself a JP HL, so the host
    # vector can route logical low targets to relocated V0 and upper targets through H_LOG.
    jphl = [pc for pc in jphl if pc not in (0x0CB7, 0x29E2, 0x2C7E)]
    for pc in jphl:
        assert v[pc] == 0xE9
        v[pc] = 0xCF
    # Mirror reachable DMG palette writes through unused physical RST vectors.
    # RST + NOP occupies the original two bytes; the host hook performs the
    # original FF47-FF49 write and updates the corresponding CGB palette.
    for pc, reg in fixed_palette_sites:
        assert bytes(v[pc : pc + 2]) == bytes([0xE0, reg]), (hex(pc), v[pc : pc + 2].hex())
        v[pc : pc + 2] = bytes([palette_regs[reg], 0x00])
    # BB1 clears most of HRAM during startup, including H_PHYS/H_LOG. Replace
    # the post-clear CALL $01F2 with a host tail-wrapper that restores host state
    # and then runs the original relocated routine.
    assert v[0x0177] == 0xCD
    w = sym["host_after_hram_clear"]
    put16(v, 0x0177, w)

    # The enemy dispatcher reads fixed-ROM pointer table $29E3 before JP HL.
    assert bytes(v[0x29DA:0x29DC]) == bytes.fromhex("3e29")
    v[0x29DB] = 0x69

    # Its JP HL always enters bank 1.
    assert bytes(v[0x29DF:0x29E3]) == bytes.fromhex("2a666fe9")
    w = sym["host_enemy_dispatch"]
    v[0x29DF:0x29E2] = bytes([0xC3, w & 255, w >> 8])
    # The object dispatcher only has fixed-bank handlers: relocate its table and keep the JP HL.
    end = min(int.from_bytes(bb1[0x2C7F:0x2C81], "little"), 0x2C9D)
    for off in range(0x2C7F, end, 2):
        ptr = int.from_bytes(bb1[off : off + 2], "little")
        assert 0x2B00 <= ptr < 0x2F00, (hex(off), hex(ptr))
        v[off + 1] |= 0x40
    # The end of the VBlank handler jumps through $FFAB, always to a fixed-bank routine: LD A,[HL+] / LD H,[HL] / LD L,A / JP HL.
    assert bytes(v[0x0CB4:0x0CB8]) == bytes.fromhex("2a666fe9")
    w = sym["host_vblank_tail"]
    v[0x0CB4:0x0CB7] = bytes([0xC3, w & 255, w >> 8])
    # Tasks start at relocated addresses, so the scheduler's RET works unchanged.
    for off in range(0x0481, 0x048D, 2):
        if off != 0x0489:
            assert v[off + 1] < 0x40
            v[off + 1] |= 0x40
    for off, hi in ((0x3AA1, 0x21), (0x3AA8, 0x29), (0x3B82, 0x3B), (0x3B89, 0x3C)):
        assert v[off : off + 2] == bytes([0x36, hi]), hex(off)
        v[off + 1] |= 0x40
    # Item effects: table, and the entry that ran from $3FFF into bank 1.
    assert bytes(v[0x3F67:0x3F69]) == bytes.fromhex("3e3f")
    v[0x3F68] = 0x7F
    straddle = (BASE + 1) * BANK + ITEM_STRADDLE - 0x4000
    code = bytes(bb1[0x3FFF:0x4002]) + bytes.fromhex("c30240")
    assert bb1[0x3FFF] == 0xFA and set(out[straddle : straddle + 6]) == {0xFF}
    out[straddle : straddle + 6] = code
    for off in ITEM_TABLE:
        t = v[off] | v[off + 1] << 8
        if t == 0x3FFF:
            v[off : off + 2] = ITEM_STRADDLE.to_bytes(2, "little")
        else:
            assert t in (0x3FBC, 0x3FBD, 0x3FC5, 0x3FF7) or 0x4000 <= t < 0x4500, hex(t)
    # Bank-1 tables that fixed code reads directly: copies in the unused bytes after the interrupt vectors.
    for at, src, n in ((0xA0, 0x5EE8, 30), (0xC0, 0x5F47, 6)):
        assert set(v[at : at + n]) == {0xFF}
        v[at : at + n] = bb1[src : src + n]
    for pc, src, new in ((0x191B, "21e85e", 0x40A0), (0x192C, "21f75e", 0x40AF), (0x1BBF, "11475f", 0x40C0)):
        assert bytes(v[pc : pc + 3]) == bytes.fromhex(src)
        put16(v, pc, new)
    # Fixed-bank tables read by code that ordinary rounds never reach.
    assert bytes(v[0x2F54:0x2F56]) == bytes.fromhex("3e1a")
    v[0x2F55] = 0x5A
    assert bytes(v[0x3FD6:0x3FD9]) == bytes.fromhex("21ea3f")
    v[0x3FD8] = 0x7F
    # Second object palette.
    attr_patches(v, out, sym)
    # Tile columns that would run past the end of VBlank.
    source = (HERE / "part1_columns.asm").read_text()
    image, at = assemble(work, "part1_columns", source, defines={"HOST_DMA": f"${sym['host_dma']:04X}"})
    code = image[at["columns"] : at["columns_end"]]
    start = at["columns"] - 0x4000
    assert set(v[start : start + len(code)]) == {0xFF}
    v[start : start + len(code)] = code
    assert bytes(v[0x0C78:0x0C7E]) == bytes.fromhex("cd0143cd") + sym["host_dma"].to_bytes(2, "little")
    put16(v, 0x0C78, at["columns"])
    # End of the VBlank handler: EI / RETI becomes RST $10 / RETI.
    assert bytes(v[0x0CB8:0x0CBA]) == bytes.fromhex("fbd9")
    v[0x0CB8] = 0xD7
    # Sprite table build, unrolled.
    assert bytes(v[0x0260:0x0263]) == bytes.fromhex("2100c0")
    w = sym["host_oam_build"]
    v[0x0260:0x0263] = bytes([0xC3, w & 255, w >> 8])

    # The object dispatcher reads fixed-ROM pointer table $2C7F through HL.
    # Its computed base must reference the relocated table while V0 is mapped.
    assert bytes(v[0x2C76:0x2C78]) == bytes.fromhex("3e2c")
    v[0x2C77] = 0x6C

    # Enemy-chain awards and bonus graphics use fixed-ROM tables.
    assert bytes(v[0x2AA4:0x2AA6]) == bytes.fromhex("3e2a")
    v[0x2AA5] = 0x6A
    assert bytes(v[0x2AB3:0x2AB6]) == bytes.fromhex("21f62f")
    v[0x2AB5] = 0x6F

    # Trapped-enemy state reads fixed lifetime and velocity tables.
    for pc, old, new in [(0x2E0B, 0x2F, 0x6F), (0x2E36, 0x2D, 0x6D)]:
        assert bytes(v[pc : pc + 2]) == bytes([0x3E, old])
        v[pc + 1] = new

    # Tile-pair transfers run outside V0 so their upper-ROM sources remain visible.
    assert bytes(v[0x1755:0x1758]) == bytes.fromhex("21abff")
    w = sym["host_bb1_tile_pair"]
    v[0x1755:0x1758] = bytes([0xC3, w & 255, w >> 8])

    assert bytes(v[0x16A6:0x16AC]) == bytes.fromhex("2a121c0520fa")
    w = sym["host_bb1_layout_header"]
    v[0x16A6:0x16AC] = bytes([0xCD, w & 255, w >> 8, 0, 0, 0])

    # Fixed-ROM animation descriptor roots stay in the relocated V0 window.
    for pc, old, new in [(0x2301, 0x24, 0x64), (0x243E, 0x24, 0x64)]:
        assert bytes(v[pc : pc + 2]) == bytes([0x3E, old])
        v[pc + 1] = new
    assert bytes(v[0x2354:0x2356]) == bytes.fromhex("ce25")
    v[0x2355] = 0x65
    for off in range(0x2498, 0x25AA, 2):
        ptr = int.from_bytes(bb1[off : off + 2], "little")
        assert 0x25AA <= ptr < 0x2990, (hex(off), hex(ptr))
        v[off : off + 2] = (ptr + 0x4000).to_bytes(2, "little")

    assert bytes(v[0x17CF:0x17D2]) == bytes.fromhex("219eff")
    w = sym["host_bb1_sprite_pair"]
    v[0x17CF:0x17D2] = bytes([0xC3, w & 255, w >> 8])

    # Background descriptor pointers refer to fixed-ROM data.
    for pc in [0x141E, 0x1461]:
        assert bytes(v[pc : pc + 2]) == bytes.fromhex("3e1b")
        v[pc + 1] = 0x5B
    assert bytes(v[0x0A04:0x0A07]) == bytes.fromhex("212c0a")
    v[0x0A06] = 0x4A

    for pc, label in [(0x1780, "host_bb1_graphics64"), (0x1797, "host_bb1_graphics64_stream")]:
        assert bytes(bb1[pc : pc + 5]) == bytes.fromhex("3e03ea0021")
        w = sym[label]
        v[pc : pc + 5] = bytes([0xC3, w & 255, w >> 8, 0, 0])

    # Both round-object coordinate pairs come from the selected layout bank.
    for pc in (0x1977, 0x198A):
        assert bytes(v[pc : pc + 6]) == bytes.fromhex("1a13221a1322")
        w = sym["host_bb1_object_coordinates"]
        v[pc : pc + 6] = bytes([0xCD, w & 255, w >> 8, 0, 0, 0])
    assert bytes(v[0x19C8:0x19CB]) == bytes.fromhex("21aa31")
    v[0x19CA] = 0x71

    # Death animation pointer tables live in the selected logical upper bank.
    assert bytes(v[0x1B49:0x1B4C]) == bytes.fromhex("2ac600")
    w = sym["host_bb1_death_sprite_pointers"]
    v[0x1B49:0x1B4C] = bytes([0xC3, w & 255, w >> 8])

    # Enemy records must be consumed with their selected upper bank mapped.
    assert bytes(bb1[0x2ECC:0x2ED1]) == bytes.fromhex("3e03ea0021")
    w = sym["host_bb1_enemy_records"]
    v[0x2ECC:0x2ED1] = bytes([0xC3, w & 255, w >> 8, 0, 0])

    for pc, label, original in [(0x383B, "host_bb1_background_swap", "0acb37")]:
        assert bytes(v[pc : pc + 3]) == bytes.fromhex(original)
        w = sym[label]
        v[pc : pc + 3] = bytes([0xCD, w & 255, w >> 8])

    assert bytes(v[0x14AB:0x14CD]) == bytes.fromhex("0acb37e60f223e242003fa0fc2121c0ae60f223e242003fa0fc212031c7bfefe20de")
    w = sym["host_bb1_background_row"]
    v[0x14AB:0x14B0] = bytes([0xCD, w & 255, w >> 8, 0x18, 0x14CD - 0x14B0])
    assert bytes(v[0x0324:0x0327]) == bytes.fromhex("f08fb7")
    w = sym["host_bb1_queue_copy"]
    v[0x0324:0x0327] = bytes([0xC3, w & 255, w >> 8])

    # A raw upper-bank task PC cannot execute while V0 is physically mapped.
    assert bytes(v[0x0489:0x048B]) == bytes.fromhex("6946")
    v[0x0489:0x048B] = sym["host_task_4669"].to_bytes(2, "little")

    # Startup $01B3 copies a 10-byte HRAM routine from fixed ROM $01C1. Because
    # relocated fixed code executes with BB1 V0 in the switchable window, point the
    # source at the relocated copy instead of accidentally reading Classic ROM0.
    assert bytes(v[0x01B7:0x01BA]) == bytes.fromhex("21c101")
    v[0x01B8] = 0xC1
    v[0x01B9] = 0x41
    # Startup routine $03F4 copies the 12-byte fixed-ROM table at $0481 to $C0A0.
    assert bytes(v[0x0402:0x0405]) == bytes.fromhex("218104")
    v[0x0403] = 0x81
    v[0x0404] = 0x44

    # BB1 fixed routine $021E copies BC bytes from selected upper ROM. These four
    # fixed-bank callers all provide upper-ROM source pointers after choosing H_LOG.
    for pc in (0x0507, 0x0513, 0x0524, 0x05B1):
        assert bytes(v[pc : pc + 3]) == bytes([0xCD, 0x1E, 0x42]), (hex(pc), v[pc : pc + 3].hex())
        w = sym["host_bb1_copy_bc"]
        put16(v, pc, w)

    # Title transfer command parser $16D7 reads its command stream through DE
    # from the currently selected upper bank. Route the three stream reads
    # ($16E3/$16EC/$16EF) through one host routine by replacing the first
    # LD A,(DE) / OR A / JR Z opcode trio with a tail JP. The host routine
    # reproduces both branches and resumes at relocated $16F2 or $1705.
    assert bytes(v[0x16E3:0x16E6]) == bytes.fromhex("1ab728"), v[0x16E3:0x16E6].hex()
    w = sym["host_bb1_transfer_stream_entry"]
    v[0x16E3:0x16E6] = bytes([0xC3, w & 255, w >> 8])

    # Transfer worker $170E consumes the parser's source pointer through DE while
    # copying 32-byte blocks into VRAM. Run the inner block in host ROM0 so the
    # selected H_LOG bank is visible, then resume at DEC B / outer-loop control.
    assert bytes(v[0x1725:0x172D]) == bytes.fromhex("0e201a13220d20fa"), v[0x1725:0x172D].hex()
    w = sym["host_bb1_copy_vram32"]
    v[0x1725:0x172D] = bytes([0xCD, w & 255, w >> 8, 0, 0, 0, 0, 0])

    # Bonus-room transition rows share the banked background reader.
    assert bytes(v[0x382E:0x3832]) == bytes.fromhex("0acd4678")
    w = sym["host_bb1_background_emit_low"]
    v[0x382E:0x3832] = bytes([0xCD, w & 255, w >> 8, 0])

    # Multirow queue source reads run with the caller's logical bank visible.
    assert bytes(v[0x0361:0x0364]) == bytes.fromhex("1a2213")
    w = sym["host_bb1_multirow_byte"]
    v[0x0361:0x0364] = bytes([0xCD, w & 255, w >> 8])

    # Bonus-room setup reads fixed-ROM transfer, task, and position tables.
    for pc, expected in [(0x3B55, "21de3c"), (0x3B94, "21d63c"), (0x3C5F, "21b63c")]:
        assert bytes(v[pc : pc + 3]) == bytes.fromhex(expected)
        v[pc + 2] = 0x7C

    # Round-intro pointer reads at $134E use the selected upper bank.
    assert bytes(v[0x134E:0x1351]) == bytes.fromhex("5e2356")
    w = sym["host_bb1_intro_pointer"]
    v[0x134E:0x1351] = bytes([0xCD, w & 255, w >> 8])

    # Round-start transfer setup $168F indexes a pointer table embedded in fixed
    # BB1 ROM at logical $1A60. Relocated V0 code cannot read that table at the
    # original low address because host/Classic ROM0 occupies $0000-$3FFF. Point
    # the literal at the relocated V0 copy instead.
    assert bytes(v[0x169A:0x169D]) == bytes.fromhex("21601a"), v[0x169A:0x169D].hex()
    v[0x169C] = 0x5A

    # Round-start setup $1B5D copies a sparse table from selected upper ROM at
    # $5F67. Route the exact $1B7D-$1B8F copy loop through host ROM0 so H_LOG is
    # visible, then resume at the original XOR A at relocated $5B90.
    assert bytes(v[0x1B7D:0x1B90]) == bytes.fromhex("1112c121675f0e082a121c2a121c1c1c0d20f5"), v[0x1B7D:0x1B90].hex()
    w = sym["host_bb1_copy_c112_table"]
    v[0x1B7D:0x1B90] = bytes([0xCD, w & 255, w >> 8]) + bytes([0x00]) * (0x1B90 - 0x1B80)

    # $1870-$1889 reads a pointer table and payload from
    # the selected upper bank. With V0 physically mapped those reads are wrong.
    original_round_payload = bytes.fromhex("210040192aea2bc23aea2cc26e6711b5ff06082a121c0520fa78")
    assert bytes(v[0x1870:0x188A]) == original_round_payload, v[0x1870:0x188A].hex()
    w = sym["host_bb1_round_payload"]
    v[0x1870:0x188A] = bytes([0xCD, w & 255, w >> 8]) + bytes([0x00]) * (0x188A - 0x1873)
    out[voff : voff + BANK] = v

    # Patch discovered banked->fixed direct control edges to host low wrappers.
    for bank, pc, op, t in back:
        phys = BASE + bank
        off = phys * BANK + (pc - 0x4000)
        orig_off = bank * BANK + (pc - 0x4000)
        assert out[off] == bb1[orig_off] == op
        if t in LOCAL_COPIES:
            assert bank == 1, (bank, hex(pc))
            w = LOCAL_COPIES[t]
        else:
            w = sym[f"host_low_{t:04x}"]
        out[off + 1] = w & 255
        out[off + 2] = w >> 8

    # Banked reachable DMG palette writes use the same physical RST hooks.
    for bank, pc, reg in banked_palette_sites:
        off = (BASE + bank) * BANK + (pc - 0x4000)
        orig = bank * BANK + (pc - 0x4000)
        assert bytes(out[off : off + 2]) == bytes(bb1[orig : orig + 2]) == bytes([0xE0, reg]), (bank, hex(pc), out[off : off + 2].hex())
        out[off : off + 2] = bytes([palette_regs[reg], 0x00])

    # Bank-3 $6FD1-$705B is both executable and copied as title graphics.
    # Keep the original bytes intact for data reads and execute a patched shadow
    # from verified $FF padding at $7E00 instead.
    dual_start, dual_end = 0x6FD1, 0x705C
    dual_len = dual_end - dual_start
    bank3_orig = 3 * BANK + (dual_start - 0x4000)
    bank3_phys = (BASE + 3) * BANK
    dual_phys = bank3_phys + (dual_start - 0x4000)
    shadow_phys = bank3_phys + (SHADOW_6FD1 - 0x4000)
    shadow_orig = 3 * BANK + (SHADOW_6FD1 - 0x4000)
    assert bytes(bb1[shadow_orig : shadow_orig + dual_len]) == bytes([0xFF]) * dual_len
    original_dual = bytes(bb1[bank3_orig : bank3_orig + dual_len])
    out[dual_phys : dual_phys + dual_len] = original_dual
    shadow = bytearray(original_dual)
    for bank, pc, op, t in back:
        if bank == 3 and dual_start <= pc < dual_end and t < 0x4000:
            rel = pc - dual_start
            assert shadow[rel] == op
            w = sym[f"host_low_{t:04x}"]
            shadow[rel + 1] = w & 255
            shadow[rel + 2] = w >> 8
    out[shadow_phys : shadow_phys + dual_len] = shadow

    return bytes(out), sym
