"""Full color on a Game Boy Color for the Part 2 ROM that patch.py makes.

The colors (bb2color.asm) go in an unused ROM bank. bb2colorhome.asm calls them, orders the sprites and keeps the game's speed."""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "common")]

import bb2color                                                 # noqa: E402
from rgbds import assemble                                      # noqa: E402

BANK = 0x4000
COLOR_BANK = 9
CODE = 0x4300                       # bb2color.asm, after the code in bb2colorhome.asm
CGB_FLAG = 0x143

# (address, original instruction, label) in bank 0. Each becomes a call to the label.
CALL = 0xCD
HOOKS = (
    (0x015C, "cd963f", "boot"), (0x0211, "ea72ce", "logic_done"), (0x023F, "cdc200", "vblank"), (0x02BB, "cda53f", "graphics"),
    (0x02CF, "cdb83f", "map"), (0x02F5, "cdb83f", "map"), (0x0314, "cdb83f", "map"), (0x031A, "cdb83f", "map"),
)
# What bb2colorhome.asm replaces: the jobs of the VBlank handler, and two pieces that the game never runs. Start, end, first bytes
REPLACED = ((0x0242, 0x0275, "fa02c1e601c49c02"), (0x1A0B, 0x1A46, "3e01ea81c4"), (0x3F17, 0x3F76, "f08dd610cb"))


def colorize(rom, vblank_scroll):
    """Return the ROM in color. vblank_scroll is the address of that routine of bb2scroll.asm in it."""
    out = bytearray(rom)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        (work / "bb2color.inc").write_text(bb2color.data())
        color, names = assemble(work, "color", (HERE / "bb2color.asm").read_text(), defines={"ADDRESS": CODE})
        home, home_names = assemble(work, "home", (HERE / "bb2colorhome.asm").read_text(), defines={
            "COLOR_BANK": COLOR_BANK, "VBLANK_SCROLL": vblank_scroll, "COLOR": CODE,
            **{name.upper(): names[name] for name in ("color_graphics", "color_map", "color_blocks", "color_frame")}})
    start = COLOR_BANK * BANK
    if set(rom[start:start + BANK]) != {0xFF}:
        raise SystemExit(f"bank {COLOR_BANK} is in use")
    entry = home[start:start + CODE - BANK].ljust(CODE - BANK, b"\xff")
    out[start:start + BANK] = (entry + color[CODE:]).ljust(BANK, b"\xff")
    for start, end, first in REPLACED:
        if not rom.startswith(bytes.fromhex(first), start):
            raise SystemExit(f"{start:#06x}: not the code expected there")
        out[start:end] = home[start:end]
    for address, original, label in HOOKS:
        original = bytes.fromhex(original)
        if rom[address:address + 3] != original:
            raise SystemExit(f"{address:#06x}: expected {original.hex()}")
        target = home_names[label]
        out[address:address + 3] = bytes((CALL, target & 255, target >> 8))
    out[CGB_FLAG] = 0x80
    return bytes(out)
