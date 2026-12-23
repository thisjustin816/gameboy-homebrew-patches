#!/usr/bin/env python3
"""Put Classic Bubble Bobble, Bubble Bobble and Bubble Bobble Part 2 in one Game Boy Color ROM with a menu.

    python3 build.py CLASSIC PART1 PART2 -o "Bubble Bobble DX.gbc"

The three inputs are the patched ROMs from this repository's classicbubblebobble, bubblebobble and bubblebobble2 folders."""
import argparse
import hashlib
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), *(str(HERE.parent / folder) for folder in ("common", "bubblebobble", "bubblebobble2"))]

import menu_art                                                 # noqa: E402
import part1                                                    # noqa: E402
import part2                                                    # noqa: E402
from checksum import OFF_GLOBAL_SUM, OFF_HDR_SUM, global_checksum, header_checksum    # noqa: E402
from rgbds import assemble                                      # noqa: E402
from tools import BANK                                # noqa: E402

CLASSIC_MD5 = "2c4c0b9cc0c106051fb195e4ed3365d9"
SIZE = 0x200000
MENU_BANK, TITLE_BANK = 0x6A, 0x6D
OFF_TITLE, OFF_COLOR, OFF_ROM_SIZE, OFF_RAM_SIZE = 0x134, 0x143, 0x148, 0x149
TITLE = b"BUBBOBDX"


def combine(classic, bubble1, bubble2, work):
    """Return the 2 MiB image and Part 2's symbols. Classic is in banks $00-$3F, Part 1 in $40-$47, $58 and $6C,
    Part 2 in $60-$69 and $6B, the menu in $6A and $6D."""
    rom = bytearray(classic.ljust(SIZE, b"\xff"))
    if set(rom[:0x40]) | set(rom[0x68:0x100]) | set(rom[part1.HOST_ORG:part2.LIMIT]) != {0}:
        raise ValueError("Classic uses space this needs")

    first, names1 = part1.build(classic, bubble1, work)
    for bank in (*range(part1.BASE, part1.BASE + 8), part1.FIXED_DATA_PHYS, part1.COLOR_BANK):
        rom[bank * BANK:(bank + 1) * BANK] = first[bank * BANK:(bank + 1) * BANK]
    if names1["host_end"] > part2.ORIGIN:
        raise ValueError(f"Part 1's code ends at ${names1['host_end']:04X}, past ${part2.ORIGIN:04X}")
    for start, end in ((0, 0x40), (part1.HOST_ORG, names1["host_end"])):
        rom[start:end] = first[start:end]

    code, banks, extra, names2 = part2.build(bubble2, work)
    rom[part2.ORIGIN:part2.ORIGIN + len(code)] = code
    rom[part2.FIRST_BANK * BANK:part2.FIRST_BANK * BANK + len(banks)] = banks
    for bank, image in extra.items():
        rom[bank * BANK:(bank + 1) * BANK] = image

    (work / "menu_data.inc").write_text(menu_art.assembly(classic, bubble1, bubble2))
    entries = {"MENUBANK": MENU_BANK, "TITLEBANK": TITLE_BANK, "BB1_ENTRY": names1["host_launcher"], "BB1_VBLANK": part1.VBLANK,
               "BB2_ENTRY": names2["R_0150"], "BB2_VBLANK": names2["R_0220"]}
    menu, names = assemble(work, "menu", (HERE / "menu.asm").read_text(), defines=entries)
    for start, end in ((0x40, 0x43), (0x68, names["boot_end"]), (0x100, 0x104)):
        rom[start:end] = menu[start:end]
    for number, bank in enumerate((MENU_BANK, TITLE_BANK), 1):
        rom[bank * BANK:(bank + 1) * BANK] = menu[number * BANK:(number + 1) * BANK].ljust(BANK, b"\xff")

    rom[OFF_TITLE:OFF_TITLE + len(TITLE)] = TITLE
    rom[OFF_COLOR] = 0xC0                               # Game Boy Color only
    rom[OFF_ROM_SIZE], rom[OFF_RAM_SIZE] = 6, 3         # 2 MiB, 32 KiB
    rom[OFF_HDR_SUM] = header_checksum(rom)
    rom[OFF_GLOBAL_SUM:OFF_GLOBAL_SUM + 2] = global_checksum(rom).to_bytes(2, "big")
    return bytes(rom), names2


def read(path, md5):
    data = Path(path).read_bytes()
    found = hashlib.md5(data).hexdigest()
    if found != md5:
        sys.exit(f"{path}: md5 is {found}, expected {md5}")
    return data


def load(paths):
    """The three input ROMs, checked."""
    return [read(path, md5) for path, md5 in zip(paths, (CLASSIC_MD5, part1.MD5, part2.MD5))]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("roms", nargs=3, metavar="ROM", help="patched Classic Bubble Bobble, Bubble Bobble and Part 2, in that order")
    parser.add_argument("-o", "--output", required=True)
    args = parser.parse_args()
    roms = load(args.roms)
    with tempfile.TemporaryDirectory() as work:
        rom, _ = combine(*roms, Path(work))
    Path(args.output).write_bytes(rom)
    print(f"{args.output}: {len(rom)} bytes, md5 {hashlib.md5(rom).hexdigest()}")


if __name__ == "__main__":
    main()
