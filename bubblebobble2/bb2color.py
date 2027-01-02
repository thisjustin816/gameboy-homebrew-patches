"""Part 2's palettes, and which of them each of its tiles uses.

A tile's palette goes with its graphics, so it is listed by where the graphics are in the ROM. The scenery adapts Classic
Bubble Bobble's colors so adjacent tiles can share a shade where they meet."""

import bb2title
from palettes import BLACK, WHITE, color, tiles

# Object palettes. Color 0 is clear. A boss that is hit flashes in FLASH.
OBJECTS = {
    "bub": ((255, 231, 140), (0, 165, 82), (0, 41, 0)),
    "blue": (WHITE, (123, 156, 255), (0, 16, 123)),           # bubbles, and enemies that are a little paler in Classic
    "robot": ((123, 165, 255), (0, 41, 214), (0, 0, 41)),
    "orange": (WHITE, (206, 123, 0), (41, 0, 0)),
    "yellow": (WHITE, (198, 198, 0), BLACK),
    "purple": (WHITE, (165, 66, 189), (41, 0, 82)),
    "green": (WHITE, (0, 206, 82), (0, 41, 0)),
    "pink": (WHITE, (255, 41, 165), (41, 0, 8)),
}
NUMBER = {name: number for number, name in enumerate(OBJECTS)}
FLASH = NUMBER["pink"]

# Background palettes: five for each set, then HEART, BUBBLE, and LIFE or TEXT. The title has seven of its own, then TEXT.
HEART = (WHITE, (255, 90, 107), (214, 0, 49), BLACK)
BUBBLE = (WHITE, (123, 206, 255), (0, 107, 231), (0, 0, 41))
TEXT = (WHITE, (255, 189, 0), (206, 123, 0), BLACK)
LIFE = (WHITE, (0, 165, 82), (0, 165, 82), BLACK)        # text in the stages, and the dragon beside the lives left
LEAF, NIGHT, CAVE = (33, 99, 49), (82, 82, 107), (25, 82, 90)
POOL = (41, 148, 173)                                    # the shade of the water and of the stones beside it
STONE, WALL, DARK = (222, 206, 189), (90, 90, 90), (49, 49, 49)
BLUE_WALL = (66, 107, 132)
SETS = {
    "forest": (((222, 156, 255), (255, 0, 181), (123, 8, 239), (82, 0, 0)),
               ((255, 255, 0), (41, 214, 255), (255, 123, 0), (82, 0, 0)),
               ((247, 173, 140), (206, 140, 115), LEAF, (82, 0, 0)),
               ((156, 231, 255), (206, 140, 115), LEAF, (82, 0, 0)),
               ((156, 231, 255), (41, 214, 255), LEAF, (82, 0, 0))),
    "castle": (((255, 189, 214), (206, 107, 132), (165, 66, 82), (148, 16, 41)),
               ((198, 255, 198), (107, 247, 82), (24, 165, 123), (0, 82, 41)),
               ((255, 247, 140), (115, 115, 165), NIGHT, (41, 0, 41)),
               ((255, 239, 189), (189, 165, 206), NIGHT, BLACK),
               ((255, 239, 189), (132, 132, 132), NIGHT, BLACK)),
    "cave": (((222, 156, 255), (255, 41, 198), (123, 8, 239), (82, 0, 0)),
             ((165, 132, 239), (123, 90, 198), (82, 49, 156), (41, 8, 115)),
             ((148, 206, 214), POOL, CAVE, (24, 57, 82)),
             ((255, 206, 41), (148, 74, 24), CAVE, (0, 41, 66)),
             ((41, 214, 255), POOL, CAVE, (0, 41, 66))),
    "dungeon": ((STONE, (255, 206, 255), (165, 82, 206), (82, 0, 123)),
                ((255, 189, 214), (206, 107, 132), (165, 66, 82), (99, 16, 57)),
                (STONE, (181, 165, 148), WALL, DARK),
                ((255, 206, 41), (231, 156, 49), WALL, DARK),
                (STONE, (206, 107, 132), WALL, DARK)),
    "title": bb2title.PALETTES,
    "bonus": (((222, 156, 255), (255, 0, 181), (123, 8, 239), (82, 0, 0)),
              (WHITE, (107, 247, 82), (24, 165, 123), (0, 82, 41)),
              (WHITE, (255, 90, 107), (214, 0, 49), BLACK),
              (WHITE, (255, 189, 0), (206, 123, 0), BLACK),
              (WHITE, (107, 148, 173), BLUE_WALL, (24, 57, 82))),
    "maker": ((WHITE, (123, 165, 255), (0, 41, 214), (0, 0, 41)),) * 5,
    "story": ((WHITE, (206, 140, 115), (140, 99, 57), (41, 0, 0)),
              *((WHITE, (107, 148, 173), BLUE_WALL, (24, 57, 82)),) * 4),
}
STAGES = ("forest", "castle", "cave", "dungeon")
SET_NUMBER = {name: number for number, name in enumerate(SETS)}

# Background graphics: bank, address, first tile there, set they go with, {palette: tiles}
BACKGROUNDS = (
    (4, 0x4000, 0x00, "maker", {0: "00-37", 7: "38-3F"}),                       # Taito's logo
    (6, 0x4000, 0x00, "title", {0: "00-7F"}),                                   # the title; recolored by bb2title.py
    (4, 0x7BB0, 0x00, "story", {0: "00-37"}),                                   # the map
    (6, 0x4800, 0x00, "story", {1: "00-1B"}),                                   # the prison
    (4, 0x77B0, 0x00, "story", {1: "00-0F"}),                                   # the treasure room
    (4, 0x7880, 0x00, "bonus", {0: "00-01", 2: "02-1F", 7: "20-43"}),           # EXTEND
    (4, 0x7F30, 0x00, "bonus", {0: "00-05", 1: "06-09"}),                       # the bonus room
    (7, 0x79FB, 0x00, None, {7: "00-3F"}),                                      # letters
    (4, 0x4380, 0x34, None, {7: "34-37"}),
    (4, 0x4450, 0x01, "forest", {0: "01-1A", 2: "1F,20,26,27", 3: "1C-1E,21-25,28-2C,2E-30", 4: "1B,2D"}),
    (4, 0x4750, 0x38, "forest", {1: "40,41,50,51", 2: "48,49,4B-4D,5A-5D", 3: "39,42-47,4A,4E,58,59,5E,5F", 4: "38,3A-3F,4F,52-57"}),
    (4, 0x49D0, 0x01, "castle", {0: "01-0C,11-14", 1: "0D-10,15-1F", 3: "20-25,27-2B", 4: "26,2C"}),
    (4, 0x4C90, 0x40, "castle", {2: "48,49,4A-4C,5A-5C", 3: "44-47,54-57", 4: "40-43,4D-53,58,59,5D-5F"}),
    (5, 0x4000, 0x01, "cave", {0: "01-07", 1: "08-0F", 2: "25,26", 3: "15,16,27,29-2B", 4: "10-14,17-24,28"}),
    (5, 0x42B0, 0x3E, "cave", {2: "3E-44,50-54", 3: "46-4F,57-5F", 4: "45,55,56"}),
    (5, 0x44D0, 0x01, "dungeon", {0: "01", 1: "02-06,08-15", 2: "07,16-2F"}),
    (5, 0x47C0, 0x38, "dungeon", {2: "40-49,58", 3: "38-3F", 4: "4A-57,59-5F"}),
)
STATUS = {7: "60-6D,70-79", 6: "6E", 5: "6F,7A-7F"}        # built in memory, for tiles $60-$7F
# Tile 0, which is blank in every set. The sets from the title on leave a blank map behind for the next stage, so
# theirs is a palette that starts with white in all sets.
BLANK = {"forest": 1, "castle": 4, "cave": 4, "dungeon": 4, "title": 7, "bonus": 7, "maker": 7, "story": 7}

# Mighta is drawn as a white ghost. For Classic's colors, its tiles have a second copy in video memory bank 1.
MIGHTA, MIGHTA_TILES = 0x56A0, 0x14
FIRST_POSE = 4                      # tiles; what it throws comes before
FACE = 12                           # lines from the top of a pose with the glasses, which become a dark face with white eyes

# Sprite graphics: bank, address, tiles, palette or {16x16 block: palette, None: the others}
SPRITES = (
    (5, 0x4A40, 0x72, {None: "bub", **dict.fromkeys((12, 14, 15, 16, 17, 18), "blue")}),
    (7, 0x7DFB, 0x08, "purple"),
    (5, 0x5160, 0x10, "robot"), (5, 0x5260, 0x10, "pink"), (5, 0x5360, 0x10, "orange"), (5, 0x5460, 0x10, "purple"),
    (5, 0x5560, 0x14, "yellow"), (5, MIGHTA, MIGHTA_TILES, "blue"), (5, 0x57E0, 0x28, "orange"), (5, 0x5A60, 0x2C, "green"),
    (5, 0x5D20, 0x24, "orange"), (5, 0x5F60, 0x24, "purple"), (5, 0x61A0, 0x28, "blue"), (5, 0x6420, 0x1C, "orange"),
    (5, 0x65E0, 0x20, "purple"), (5, 0x67E0, 0x24, "green"), (5, 0x6A20, 0x30, "blue"), (5, 0x6D20, 0x38, "robot"),
    (5, 0x70A0, 0x34, "green"), (5, 0x73E0, 0x38, "orange"), (4, 0x4E90, 0x34, "robot"), (4, 0x51D0, 0x30, "orange"),
    (4, 0x54D0, 0x34, "green"), (4, 0x5810, 0x40, "purple"), (4, 0x5C10, 0x70, "blue"),
    # food, 16x16 each
    (4, 0x6310, 0x04, "yellow"), (4, 0x6350, 0x04, "orange"), (4, 0x6390, 0x04, "green"), (4, 0x63D0, 0x04, "pink"), (4, 0x6410, 0x08, "orange"),
    (4, 0x6490, 0x04, "blue"), (4, 0x64D0, 0x04, "orange"), (4, 0x6510, 0x04, "yellow"), (4, 0x6550, 0x04, "orange"), (4, 0x6590, 0x04, "yellow"),
    (4, 0x65D0, 0x08, "pink"), (4, 0x6650, 0x04, "green"), (4, 0x6690, 0x04, "orange"),
    # big food
    (4, 0x66D0, 0x40, "orange"), (4, 0x6A50, 0x14, "green"), (4, 0x6B90, 0x18, "orange"), (4, 0x6D10, 0x0C, "blue"),
    # items and treasure
    (4, 0x6DD0, 0x2E, {None: "orange", 0: "pink", 1: "blue", 3: "pink", 4: "purple", 5: "bub", 6: "green"}),
    # special bubbles and what comes out of them, then a potion
    (4, 0x70B0, 0x0C, {0: "blue", 1: "orange", 2: "pink"}), (4, 0x7170, 0x0C, {0: "blue", 1: "blue", 2: "green"}),
    (4, 0x7230, 0x0C, {0: "blue", 1: "robot", 2: "blue"}), (4, 0x72F0, 0x0C, {0: "blue", 1: "orange", 2: "purple"}),
    (4, 0x73B0, 0x08, {0: "blue", 1: "orange"}), (4, 0x7430, 0x06, {0: "blue", 1: "orange"}), (4, 0x7490, 0x24, "bub"),
    # the letters of EXTEND share halves
    (4, 0x76D0, 0x04, "pink"), (4, 0x7710, 0x0A, "orange"),
    (5, 0x7760, 0x04, "orange"), (5, 0x77A0, 0x08, "blue"),
    (5, 0x7820, 0x28, {None: "orange", 2: "blue", 3: "blue", 6: "robot", 7: "pink", 9: "green"}),
)
BANK_TILES = 0x400
COPY = 8                            # in an entry: the tile is in video memory bank 1


def tables(rom):
    """(palette entry of each tile in banks 4-7, entry of each tile built in memory)

    An entry is a palette number, plus COPY, plus 16 * (set + 1) for background graphics that choose a set."""
    entries = bytearray(4 * BANK_TILES)
    memory = bytearray([7] * 0x20)
    for bank, address, count, palettes in SPRITES:
        start = (bank - 4) * BANK_TILES + (address - 0x4000 >> 4)
        for tile in range(count):
            name = palettes if isinstance(palettes, str) else palettes.get(tile // 4, palettes.get(None))
            entries[start + tile] = NUMBER[name] | (COPY if (bank, address) == (5, MIGHTA) else 0)
    for bank, address, first, name, palettes in BACKGROUNDS:
        start = (bank - 4) * BANK_TILES + (address - 0x4000 >> 4)
        for palette, ranges in palettes.items():
            for tile in tiles(ranges):
                entries[start + tile - first] = palette | (0 if name is None else 16 * (SET_NUMBER[name] + 1))
    for tile, (palette, _) in bb2title.recolor(rom).items():
        entries[2 * BANK_TILES + tile] = palette | COPY | 16 * (SET_NUMBER["title"] + 1)
    for palette, ranges in STATUS.items():
        for tile in tiles(ranges):
            memory[tile - 0x60] = palette
    return bytes(entries), bytes(memory)


def mighta_changes(rom):
    """For each byte of Mighta's tiles, the bits that differ in the second copy."""
    start = 5 * 0x4000 + MIGHTA - 0x4000
    art = rom[start:start + 16 * MIGHTA_TILES]
    changed = bytearray(len(art))
    for pose in range(FIRST_POSE, MIGHTA_TILES, 4):
        parts = [bb2title.decode(art[16 * tile:16 * tile + 16]) for tile in range(pose, pose + 4)]
        shades = [left + right for left, right in zip(parts[0] + parts[1], parts[2] + parts[3])]
        clear = {(x, y) for y in range(16) for x in range(16) if not shades[y][x]}
        outside = [cell for cell in clear if cell[0] in (0, 15) or cell[1] in (0, 15)]
        reached = set(outside)
        while outside:
            x, y = outside.pop()
            for cell in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if cell in clear and cell not in reached:
                    reached.add(cell)
                    outside.append(cell)
        upside_down = pose == MIGHTA_TILES - 4
        drawn = [[0 if (x, y) in reached else (1, 2, 3 if y < FACE or upside_down else 1, 3)[shades[y][x]] for x in range(16)] for y in range(16)]
        for tile in range(4):
            left, top = 8 * (tile // 2), 8 * (tile % 2)
            new = bb2title.encode([row[left:left + 8] for row in drawn[top:top + 8]])
            at = 16 * (pose + tile)
            changed[at:at + 16] = bytes(a ^ b for a, b in zip(art[at:at + 16], new))
    return bytes(changed)


def data(rom):
    """RGBDS source for bb2color.asm."""
    def words(palettes):
        return "\n".join("    dw " + ",".join(f"${color(rgb):04X}" for rgb in palette) for palette in palettes)

    def table(name, values):
        rows = (values[i:i + 32] for i in range(0, len(values), 32))
        return f"{name}:\n" + "\n".join("    db " + ",".join(map(str, row)) for row in rows)

    entries, memory = tables(rom)
    return "\n".join([
        "PALETTES:", *(words([*(*palettes, HEART, BUBBLE)[:7], LIFE if name in STAGES else TEXT]) for name, palettes in SETS.items()),
        "OBJECT_PALETTES:", words([(WHITE, *palette) for palette in OBJECTS.values()]),
        table("BLANKS", [BLANK[name] for name in SETS]), table("ROM_TILES", entries), table("RAM_TILES", memory),
        f"DEF MIGHTA EQU ${MIGHTA:04X}", table("MIGHTA_CHANGES", mighta_changes(rom)), "MIGHTA_END:",
        "    ds align[8]", table("TITLE_CHANGES", bb2title.changes(rom)), ""])
