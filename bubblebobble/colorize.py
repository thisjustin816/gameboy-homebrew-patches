"""Full color on a Game Boy Color, and whole bubbles on every console, for the ROM that patch.py makes.

The colors and the sprite table (bb1color.asm) go in two new ROM banks, one for each kind of console. bb1colorhome.asm calls them."""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "common")]

import bb1art                                                   # noqa: E402
import bb1color                                                 # noqa: E402
from rgbds import assemble                                      # noqa: E402

BANK = 0x4000
COLOR_BANK, GRAY_BANK = 8, 9        # GRAY_BANK must be the next one
CHANGES_BANK = 10                   # what bb1art.py changes in the graphics
SIZE = 16 * BANK
CODE = 0x4300                       # bb1color.asm, after the entry in bb1colorhome.asm
CGB_FLAG, ROM_SIZE = 0x143, 0x148

# (address, original bytes, instruction, label) in bank 0. NOPs fill the rest.
JP, CALL = 0xC3, 0xCD
HOOKS = (
    (0x0177, "cdf201", CALL, "start"), (0x01E2, "f040f680", CALL, "screen_on"), (0x021E, "2a1213", JP, "copy"),
    (0x0C78, "cdc600", CALL, "frame"), (0x171F, "f044fe91", CALL, "wait_blocks"), (0x1763, "f044fe91", CALL, "wait_one"),
    (0x17BB, "f044fe91", CALL, "wait_two"), (0x17E7, "f044fe91", CALL, "wait_pair"),
    (0x096A, "cd4242", CALL, "scene_4242"), (0x39E8, "cd0152", CALL, "scene_5201"), (0x3A30, "cd4464", CALL, "scene_6444"),
    (0x3D62, "cd8867", CALL, "scene_6788"), (0x3DA8, "cdd575", CALL, "scene_75D5"),
)
# EI / RETI at the end of the VBlank handler
HANDLER_END = 0x0CB8
# Every LDH [$FF47],A to LDH [$FF49],A becomes RST $20 to $30: {bank: addresses}
PALETTE_WRITES = {
    0: (0x0541, 0x0543, 0x0547, 0x129E, 0x12A0, 0x12A2, 0x12BE, 0x12C0, 0x12C2, 0x12DF, 0x12E1, 0x12E3, 0x3889, 0x38A3, 0x3AC2,
        0x3AC4, 0x3AC8, 0x3B0B, 0x3C37),
    1: (0x427A, 0x429C, 0x6273),
    2: (0x4275, 0x4277, 0x4283, 0x536E, 0x5370, 0x5373, 0x567E, 0x56FB, 0x6513, 0x6515, 0x651D, 0x6715, 0x6809, 0x680B, 0x680E,
        0x6A99, 0x7623, 0x7625, 0x7628),
    3: (0x738E,),
    6: (0x4625, 0x467C, 0x469F, 0x4789, 0x478F, 0x49EB, 0x4A11, 0x4A17, 0x4BEA, 0x575A, 0x5780, 0x57AD),
}
# Where the code in the game's own banks goes: unused bytes ($FF, and RET in vectors that nothing calls), and the game's two sprite
# table builders, which it replaces
UNUSED = ((0x0010, 0x0038), (0x0095, 0x00C6), (2 * BANK + 0x3AA9, 2 * BANK + 0x3F00))
BUILDERS = (0x0260, 0x02F3)


def part(image, start, end):
    return image[start:end].ljust(end - start, b"\xff")


def changes(rom):
    """The table of the places in the ROM with redrawn graphics, and the difference to those, one place after the other."""
    drawn = bb1art.redraw(rom, bb1color.SPRITES)
    difference = bytes(a ^ b for a, b in zip(rom, drawn))
    table, data, where, left = [], b"", 3 * 0x1000, 0
    for start, end in bb1art.REGIONS:
        if end - start > left:
            where, left = (where + left + 0xFFF) & ~0xFFF, 0x1000
        table.append(f"    db {start // BANK}\n    dw ${start % BANK + BANK:04X},${end - start:04X}\n"
                     f"    db {where >> 12}\n    dw ${0xD000 + (where & 0xFFF):04X}")
        data += difference[start:end]
        where, left = where + end - start, left - (end - start)
    if where > 8 * 0x1000 or data.count(0) - len(data) != difference.count(0) - len(difference):
        raise SystemExit("redrawn graphics are outside of the places listed for them")
    return "\n".join(table) + "\n", data


def colorize(rom, draw_tiles):
    """Return the 256 KB ROM. draw_tiles is the address of bb1tiles.asm in it."""
    out = bytearray(rom.ljust(SIZE, b"\xff"))
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        (work / "bb1color.inc").write_text(bb1color.data())
        source = (HERE / "bb1color.asm").read_text()
        color, names = assemble(work, "color", source, defines={"ADDRESS": CODE})
        gray, _ = assemble(work, "gray", source, defines={"ADDRESS": BANK, "GRAY": 1, "BLANK": bb1color.BLANK})
        regions, difference = changes(rom)
        (work / "regions.inc").write_text(regions)
        home, home_names = assemble(work, "home", (HERE / "bb1colorhome.asm").read_text(), defines={
            "COLOR_BANK": COLOR_BANK, "CHANGES_BANK": CHANGES_BANK, "GRAY_BANK": GRAY_BANK, "DRAW_TILES": draw_tiles, "COLOR": names["color"],
            "COLOR_TILES": names["color_tiles"], "COLOR_MAP": names["color_map"], "COLOR_ORDER": names["order"]})
    entry = part(home, COLOR_BANK * BANK, COLOR_BANK * BANK + CODE - BANK)
    out[COLOR_BANK * BANK:GRAY_BANK * BANK] = entry + part(color, BANK + CODE - BANK, 2 * BANK)
    out[GRAY_BANK * BANK:(GRAY_BANK + 1) * BANK] = part(gray, BANK, 2 * BANK)

    out[CHANGES_BANK * BANK:CHANGES_BANK * BANK + len(difference)] = difference

    for start, end in (*UNUSED, BUILDERS):
        if (start, end) != BUILDERS and set(rom[start:end]) - {0xFF, 0xC9}:
            raise SystemExit(f"{start:#07x}: the space for the color code is in use")
        out[start:end] = part(home, start, end)
    for address, original, instruction, label in HOOKS:
        original = bytes.fromhex(original)
        if rom[address:address + len(original)] != original:
            raise SystemExit(f"{address:#07x}: expected {original.hex()}")
        target = home_names[label]
        out[address:address + len(original)] = bytes((instruction, target & 255, target >> 8)).ljust(len(original), b"\0")
    if rom[HANDLER_END:HANDLER_END + 2] != b"\xfb\xd9":
        raise SystemExit("the VBlank handler does not end as expected")
    out[HANDLER_END] = 0xD7                                     # RST $10
    for bank, addresses in PALETTE_WRITES.items():
        for address in addresses:
            at = address + (bank * BANK - BANK if bank else 0)
            if rom[at] != 0xE0 or rom[at + 1] not in (0x47, 0x48, 0x49):
                raise SystemExit(f"bank {bank} ${address:04X}: no palette write")
            out[at:at + 2] = bytes((0xE7 + 8 * (rom[at + 1] - 0x47), 0))
    out[CGB_FLAG], out[ROM_SIZE] = 0x80, 3
    return bytes(out)
