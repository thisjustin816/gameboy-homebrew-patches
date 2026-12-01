#!/usr/bin/env python3
"""Fix two bugs that crash The Chessmaster (Game Boy) while it thinks, and its repetition rule.

  1. The thinking clock in the VBlank handler adds an uninitialized register to
     the clock's address, so a tick can increment a byte of the search's data
     instead of the clock. cmfix.asm's tick block replaces the 14 bytes that
     form the address, in place, with code that takes the same cycles.
  2. After a root move fails high and its re-search does not improve, the root
     move list no longer starts with the principal variation's move, and the
     next iteration files a line under the wrong move. A routine in the unused
     bytes before the header puts the right node first at the start of each
     iteration.
  3. The repetition scan compares only where the pieces stand, so it announces
     draws FIDE does not allow. A new scan, in place of the old one, also
     compares the side to move, castling rights and en passant, and counts the
     start position and the position after a pawn move.
  4. Repairs the global checksum. The header checksum is unchanged.

It refuses any ROM it has no profile for and checks every byte it replaces
before replacing it.
"""
import argparse
import hashlib
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "common"))
import asm
from checksum import OFF_GLOBAL_SUM, OFF_HDR_SUM, global_checksum, header_checksum
from ips import make_ips

HERE = os.path.dirname(os.path.abspath(__file__))

IPS_NAME = "Chessmaster-fixes.ips"
BANK_SIZE = 0x4000
OP_CALL = 0xCD
SECTION = re.compile(r"^; ==== org (\w+) ====[ \t]*$", re.M)
LOAD_OPS = (0x01, 0x11, 0x21, 0x31, 0xFA, 0xEA)       # the instructions that name a 16-bit address

ROM_PROFILES = {
    "6b6d4a25d3c1e2890b22271c44e62dbf": {
        "name": "Chessmaster, The (USA) (Rev 1)",
        # bank 0, the thinking clock: ld a,(SIDE_FLAGS) / and $08 / jr z,+2 / ld a,$02 /
        # ld c,a / ld hl,CLOCK / add hl,bc, followed by the inc (hl) the block keeps
        "tick_stock": "fa2dd0e60828023e024f2185d509",
        "tick_next": "34",
        # Where each block of cmfix.asm goes: (bank, address).
        "orgs": {
            "TICK_ORG": (0, 0x26EB),
            "ORDER_ORG": (0, 0x0070),
            "SCAN_ORG": (0, 0x1BDC),
            "RIGHTS_ORG": (0, 0x0020),
            "REP_ORG": (0, 0x246B),
            "PACK_ORG": (0, 0x00BE),
            "NIB_ORG": (0, 0x000C),
            "NEW_ORG": (0, 0x006A),
            "EP_ORG": (2, 0x7F9D),
        },
        # Runs of $00 and $FF the game never runs or reads, as (bank, start, end): the unused
        # RST vectors $08 to $30 (the dispatcher at RST $00 ends at $000B), the gap between the
        # interrupt vectors and the header, and the end of the search's bank after its last
        # routine. RST $38 stays $FF, so a crash that runs into $FF still ends there. The game
        # copies $7FC0-$7FFF to VRAM as tiles, from bank 1, where they are drawn.
        "padding": [(0, 0x000C, 0x0038), (0, 0x006A, 0x0100), (2, 0x7F9D, 0x8000)],
        # Stock code the new scan takes the place of, as (bank, start, end, md5 of its bytes):
        # the scan at $1BDC (its one caller is the move commit at $1687), and its two helpers
        # at $246B-$24D5, which only it calls.
        "replaced": [(0, 0x1BDC, 0x1C01, "8116e14224fdb964b68ed20e90e44216"),
                     (0, 0x246B, 0x24D6, "eb50cc1b1b89c7832e8000d3941190b7")],
        # (bank, address, stock bytes, label): each becomes a call
        "hooks": [(2, 0x41B7, "cdf741", "fix_root_order"),     # call ITER_LINE at each iteration start
                  (0, 0x1458, "cd5422", "start_reset"),        # call RESET for New Game and Takeback
                  (0, 0x1693, "cd5422", "start_reset"),        # call RESET after a pawn move
                  (0, 0x0188, "cd6522", "new_board"),          # call HIST_CLEAR at power-on
                  (0, 0x0E04, "cd6522", "new_board"),          # and after a board is set up
                  (0, 0x0FC9, "cd6522", "new_board")],         # or loaded
        # (address, stock bytes, new bytes, what): operands changed in place. RESET clears the
        # slots from SLOTS on; starting it one byte lower clears REP_BASE with them.
        "edits": [(0x225A, "014006", "014106", "RESET's length"),
                  (0x225D, "2100c9", "21ffc8", "RESET's start")],
        # Work RAM the patch keeps: the last two bytes of the 32 the stock scan used to pack a
        # position, which only the replaced code names.
        "wram": (0xC8FE, 0xC900),
        "consts": {
            "SIDE_FLAGS": 0xD02D,
            "CLOCK_LO": 0x85, "CLOCK_HI": 0xD5,         # the two 16-bit clocks at $D585 and $D587
            "ITER_LINE": 0x41F7,        # bank 2: copy the principal variation into the first line
            "PV_LEN": 0xD501,           # moves in the principal variation
            "PV_FROM": 0xD703, "PV_TO": 0xD704,         # its first move
            "ROOT_COUNT": 0xD700,       # root moves in the list
            "ROOT_ORDER": 0xDACC,       # the list: one node number per root move, best first
            "NODE_FROM": 0xD75F, "NODE_TO": 0xD7EC,     # each node's move
            "BOARD": 0xC0A0, "BOARD_LO": 0xA0, "BOARD_HI": 0xC0,    # 64 squares, a8 first
            "WHITE": 0x08,              # the colour bit of a piece code; the low three bits are its kind
            "PAWN": 6, "KNIGHT_1": 5, "KNIGHT_2": 7,    # the two knights of a side have different codes
            "MOVE_PIECE": 0xC7B6, "MOVE_TO": 0xC7BA, "MOVE_FROM": 0xC7BB,  # the move being made
            "CASTLE_LOST": 0xC7D9,      # a bit for each castling right lost
            "HIST_LEN": 0xC7D2,         # moves in the history, this one included
            "HIST_PIECE_HI": 0xC2, "HIST_FROM_HI": 0xC4,    # the history: piece, from and to pages
            "PLY_COUNT": 0xC7B3,        # plies since a capture or pawn move
            "FIFTY_PLIES": 100,
            "SLOTS": 0xC900, "SLOTS_HI": 0xC9,          # a packed position for each of those plies
            "RESET": 0x2254,            # clears PLY_COUNT and the slots
            "HIST_CLEAR": 0x2265,       # clears the move history
            "MESSAGE": 0xDF00, "GAME_OVER": 0xC7DE,
            "MSG_FIFTY": 0x3E, "MSG_REPEAT": 0x3F,      # "50 MOVE RULE", "3 REPETITION RULE"
            "REP_RIGHTS": 0xC8FE,       # CASTLE_LOST when the scan last ran
            "REP_BASE": 0xC8FF,         # the first slot a position can repeat; $FF: slot 0 to store
            "MBC_BANK": 0x2100, "BANK_SHADOW": 0xC7CF,  # the ROM bank at $4000, and the game's copy
            "EP_BANK": 2,
        },
    },
}


def load_profile(rom):
    md5 = hashlib.md5(rom).hexdigest()
    if md5 not in ROM_PROFILES:
        raise SystemExit(
            f"unrecognized ROM (md5 {md5}); this patch only knows "
            + ", ".join(p["name"] for p in ROM_PROFILES.values()))
    return ROM_PROFILES[md5]


def check_bytes(rom, offset, expected, what):
    got = bytes(rom[offset:offset + len(expected)])
    if got != expected:
        raise SystemExit(f"{what} at {offset:#07x}: expected {expected.hex()}, found {got.hex()}")


def file_offset(bank, address):
    return bank * BANK_SIZE + address - BANK_SIZE if bank else address


class _Sizer(asm.Assembler):
    """Sizes a block and places its labels without knowing the other blocks' labels."""

    def expr(self, s, pc=None):
        try:
            return super().expr(s, pc)
        except asm.AsmError:
            return 0

    def encode(self, mnem, arg, pc, final):
        return super().encode(mnem, arg, pc, False)


def assemble(profile, source=None):
    """({block name: (org, bytes)}, labels), from cmfix.asm or the given source."""
    text = source if source is not None else open(os.path.join(HERE, "cmfix.asm")).read()
    parts = SECTION.split(text)
    blocks = list(zip(parts[1::2], parts[2::2]))
    names = [n for n, _ in blocks]
    if sorted(names) != sorted(profile["orgs"]):
        raise SystemExit(f"cmfix.asm's blocks {names} do not match the profile's {sorted(profile['orgs'])}")
    consts = "\n".join(f"{k:<14} = ${v:04X}" for k, v in profile["consts"].items()) + "\n"
    head = f"; ==== generated from the ROM profile: {profile['name']} ====\n" + consts
    own = {}
    for name, body in blocks:
        sizer = _Sizer()
        sizer.assemble(head + body, profile["orgs"][name][1])
        own[name] = sizer.labels
    every = {}
    for labels in own.values():
        clash = set(labels) & set(every)
        if clash:
            raise SystemExit(f"labels defined in two blocks: {sorted(clash)}")
        every.update(labels)
    out = {}
    for name, body in blocks:
        a = asm.Assembler()
        a.consts.update({k: v for k, v in every.items() if k not in own[name]})
        bank, org = profile["orgs"][name]
        code = a.assemble(head + body, org)
        if a.labels != own[name]:
            raise SystemExit(f"block {name} assembled differently from its sizing")
        out[name] = (bank, org, code)
    return out, every


def scan_names(rom, lo, hi, skip):
    """File offsets of instructions that name an address in lo..hi-1, outside the skip ranges."""
    return [i for i in range(len(rom) - 2)
            if rom[i] in LOAD_OPS and lo <= (rom[i + 1] | rom[i + 2] << 8) < hi
            and not any(a <= i < b for a, b in skip)]


def patch(rom_bytes, verbose=True, source=None):
    rom = bytearray(rom_bytes)
    profile = load_profile(rom_bytes)
    say = print if verbose else (lambda *a, **k: None)
    say(f"ROM: {profile['name']}")

    blocks, labels = assemble(profile, source)

    _, org, tick = blocks["TICK_ORG"]
    stock = bytes.fromhex(profile["tick_stock"])
    check_bytes(rom_bytes, org, stock, "thinking clock")
    check_bytes(rom_bytes, org + len(stock), bytes.fromhex(profile["tick_next"]), "the clock's inc (hl)")
    if len(tick) != len(stock):
        raise SystemExit(f"the tick block is {len(tick)} bytes; it must replace exactly {len(stock)}")
    rom[org:org + len(tick)] = tick
    say(f"bank 0 ${org:04X}: {stock.hex()} -> {tick.hex()} (thinking clock)")

    for bank, lo, hi in profile["padding"]:
        f = file_offset(bank, lo)
        if any(b not in (0x00, 0xFF) for b in rom_bytes[f:f + hi - lo]):
            raise SystemExit(f"the unused bytes in bank {bank} ${lo:04X}-${hi - 1:04X} are not all $00 or $FF")
    for bank, lo, hi, md5 in profile["replaced"]:
        f = file_offset(bank, lo)
        if hashlib.md5(rom_bytes[f:f + hi - lo]).hexdigest() != md5:
            raise SystemExit(f"the stock code in bank {bank} ${lo:04X}-${hi - 1:04X} is not what the patch replaces")
    windows = [w[:3] for w in profile["padding"] + profile["replaced"]]
    placed = []
    for name, (bank, at, code) in blocks.items():
        if name == "TICK_ORG":
            continue
        end = at + len(code)
        if not any(b == bank and lo <= at and end <= hi for b, lo, hi in windows):
            raise SystemExit(f"{name}: {len(code)} bytes at bank {bank} ${at:04X} do not fit a free or replaced range")
        if any(b == bank and at < e and s < end for b, s, e in placed):
            raise SystemExit(f"{name} overlaps another block")
        placed.append((bank, at, end))
        f = file_offset(bank, at)
        rom[f:f + len(code)] = code
        say(f"bank {bank} ${at:04X}-${end - 1:04X}: {len(code)} bytes ({name})")

    for bank, address, stock_call, label in profile["hooks"]:
        f = file_offset(bank, address)
        check_bytes(rom_bytes, f, bytes.fromhex(stock_call), f"hook for {label}")
        a = labels[label]
        rom[f:f + 3] = bytes([OP_CALL, a & 0xFF, a >> 8])
        say(f"bank {bank} ${address:04X} -> call ${a:04X} {label}")

    for address, old, new, what in profile["edits"]:
        check_bytes(rom_bytes, address, bytes.fromhex(old), what)
        rom[address:address + len(new) // 2] = bytes.fromhex(new)
        say(f"bank 0 ${address:04X}: {old} -> {new} ({what})")

    lo, hi = profile["wram"]
    named = scan_names(rom_bytes, lo, hi, [(file_offset(b, s), file_offset(b, e)) for b, s, e, _ in profile["replaced"]])
    if named:
        raise SystemExit(f"stock code names the patch's work RAM ${lo:04X}-${hi - 1:04X} at "
                         + ", ".join(f"{i:#07x}" for i in named))

    if rom[OFF_HDR_SUM] != header_checksum(rom):
        raise SystemExit("the header checksum no longer matches; the patch must not touch the header")
    g = global_checksum(rom)
    rom[OFF_GLOBAL_SUM], rom[OFF_GLOBAL_SUM + 1] = g >> 8, g & 0xFF
    say(f"header checksum {rom[OFF_HDR_SUM]:#04x} (unchanged), global checksum {g:#06x}")
    return bytes(rom)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("rom", help="stock The Chessmaster ROM")
    ap.add_argument("-o", "--output", help="patched ROM to write")
    ap.add_argument("--ips", help="IPS patch to write")
    args = ap.parse_args()
    original = open(args.rom, "rb").read()
    patched = patch(original)
    if args.output:
        open(args.output, "wb").write(patched)
        print(f"wrote {args.output}  (md5 {hashlib.md5(patched).hexdigest()})")
    if args.ips:
        ips = make_ips(original, patched)
        open(args.ips, "wb").write(ips)
        print(f"wrote {args.ips}  ({len(ips)} bytes)")


if __name__ == "__main__":
    main()
