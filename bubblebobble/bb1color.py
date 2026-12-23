"""Part 1's palettes, and what uses each of them.

Sprite palettes are listed by where the graphics are in the ROM, background palettes by tile number and scene. The colors are
Classic Bubble Bobble's, on the white background that the game was drawn for."""
from palettes import BLACK, WHITE, color, tiles

SCENE = 0xCCF1              # where bb1color.asm keeps the scene
BLANK = 4                   # the empty tile in a boss's rectangle

# Object palettes: a third, a main and a dark color for the graphics that bb1art.py makes. Color 0 is clear. The ones after "pink"
# share the last hardware palette, one at a time. A boss's follows the game's changes of $FF49, which make it fade in and flash.
OBJECTS = {
    "bub": ((255, 231, 140), (0, 165, 82), (0, 41, 0)),
    "blue": ((0, 41, 214), (123, 165, 255), (0, 0, 41)),
    "orange": (WHITE, (206, 123, 0), (41, 0, 0)),
    "pale": (WHITE, (148, 165, 255), (0, 0, 82)),
    "yellow": (WHITE, (198, 198, 0), BLACK),
    "purple": (WHITE, (165, 66, 189), (41, 0, 82)),
    "pink": (WHITE, (255, 41, 165), (41, 0, 8)),
    "green": (WHITE, (0, 206, 82), (0, 41, 0)),
    "boss 25": ((231, 173, 99), (206, 123, 0), (41, 0, 0)),
    "boss 50": ((189, 198, 255), (148, 165, 255), (0, 0, 82)),
    "boss 75": ((198, 173, 123), (165, 123, 41), (66, 24, 0)),
    "boss 100": ((99, 222, 148), (0, 206, 82), (0, 41, 0)),
    "clouds": ((255, 123, 198), (255, 41, 165), (41, 0, 8)),
}
NUMBER = {name: number for number, name in enumerate(OBJECTS)}

# Classic's block colors, for every eight rounds
VIOLET = ((222, 156, 255), (255, 0, 181), (123, 8, 239), (82, 0, 0))
LIME = ((198, 255, 198), (107, 247, 82), (24, 165, 123), (24, 132, 90))
ROSE = ((222, 156, 255), (255, 41, 198), (123, 8, 239), (82, 0, 0))
RED = ((255, 189, 214), (206, 0, 82), (82, 0, 206), (82, 0, 0))
DUSK = ((165, 132, 239), (123, 90, 198), (82, 49, 156), (41, 8, 115))
PLUM = ((255, 206, 255), (165, 82, 206), (99, 41, 123), (82, 0, 123))
BLOCKS = (VIOLET, VIOLET, LIME, LIME, LIME, ROSE, ROSE, RED, DUSK, DUSK, PLUM, PLUM, PLUM)

# Background palettes for each scene, and {palette: tiles}. Other tiles use palette 0.
TEXT = (WHITE, (148, 189, 214), (82, 123, 165), BLACK)
FIRE = (WHITE, (255, 189, 0), (255, 90, 0), BLACK)
WATER = (WHITE, (123, 206, 255), (0, 107, 231), (0, 0, 41))
PEOPLE = (WHITE, (255, 198, 148), (198, 132, 16), BLACK)
WOOD = (WHITE, (222, 165, 107), (148, 82, 41), BLACK)
STATUE = (WHITE, (255, 206, 90), (206, 123, 0), (41, 0, 0))          # the one a boss round has, in place of the logo
LOGO = (WHITE, (255, 0, 214), (0, 123, 247), (0, 24, 41))
PETALS = (WHITE, (255, 123, 165), (255, 0, 181), (82, 0, 0))
RED_TOYS = (WHITE, (255, 123, 165), (214, 0, 49), BLACK)
GRASS = (WHITE, (107, 247, 82), (24, 165, 66), (0, 41, 0))
CLOTHES = (WHITE, (255, 198, 148), (41, 99, 214), BLACK)
BASE = {1: "7A,7B", 2: "28-2C,30-32", 3: "2D,3F,5F,60,67,68,6E,6F", 4: "45-4A,4B-4E,50,51,53-56,58,59,5B,5C,62",
        5: "4F,52,57,5A,5D,5E,61,63-66,69-6D,70-73", 6: "80-FF", 7: "33-37"}
BLOCK = VIOLET                                  # palette 1 is always replaced by the round's
SCENES = (
    ((TEXT, BLOCK, FIRE, WATER, PEOPLE, WOOD, LOGO, PETALS), BASE),
    # EXTEND
    ((TEXT, BLOCK, STATUE, RED_TOYS, GRASS, WATER, PETALS,
      (WHITE, (222, 156, 255), (165, 66, 189), (41, 0, 82))),
     {1: "01", 2: "53-65", 3: "02,66-7F", 5: "03-30,D3,D4,DC,DD,E6,EE,EF,F6,F7", 4: "DE,DF,E7,E8,F0,F8,F9,D5",
      6: "D6-D8,E0,E1,E9,EA,F1,FA,FB", 7: "D9,DA,E2,E3,EB,EC,F2,F3,FC,FD", 0: "31-52"}),
    # the spirits
    ((TEXT, BLOCK, FIRE, WATER, PEOPLE, WOOD, STATUE, PETALS),
     {**BASE, 7: "33-37,80-D3", 6: "D4-FF"}),
    # the two endings
    ((TEXT, BLOCK, FIRE, WATER, PEOPLE, WOOD, GRASS, PETALS), {**BASE, 6: "", 7: "33-37,80-FF"}),
    ((TEXT, BLOCK, FIRE, CLOTHES, PEOPLE, WOOD, GRASS, PETALS),
     {**BASE, 3: "8E-99", 4: "A4-AF,D2-DE", 6: "B8,B9,D0,D1", 5: "BA-CF", 7: ""}),
)
# Sprites the scenes unpack: {palette: tiles}, with at most one of the palettes that share the last hardware palette
SCENE_SPRITES = (
    {"pale": "80-FF"},
    {"pink": "80-DF", "orange": "E0-FF", "boss 25": "E4-EB"},      # the blossoms
    {"clouds": "80-87", "pink": "88-DF", "orange": "E0-FF"},
    {"clouds": "80-87", "pink": "88-DF", "orange": "E0-FF"},
)

# Sprite graphics: (file offset, bytes, palette, palette when the game picks its second one)
SPRITES = (
    (0xC000, 0x400, "bub", "pink"), (0xC400, 0x60, "blue", "pink"), (0xC460, 0x20, "pink", "blue"), (0xC480, 0x40, "pale", "purple"),
    (0xC4C0, 0x40, "blue", "pink"), (0xC500, 0x20, "purple", "orange"), (0xC520, 0x20, "blue", "pink"), (0xC540, 0x20, "blue", "purple"),
    (0xC560, 0x20, "pink", "yellow"), (0xC580, 0x20, "pale", "pink"), (0xC5A0, 0x20, "pink", "blue"), (0xC5C0, 0x20, "yellow", "blue"),
    (0xC5E0, 0x40, "orange", "purple"), (0xC620, 0x20, "pink", "blue"), (0xC640, 0x40, "pink", "blue"), (0xC680, 0x80, "orange", "blue"),
    (0xC700, 0x40, "pink", "purple"), (0xC740, 0x40, "blue", "pink"), (0xC780, 0x40, "yellow", "blue"), (0xC7C0, 0x40, "blue", "pink"),
    (0xC800, 0x40, "orange", "pink"), (0xC840, 0x40, "orange", "bub"), (0xC880, 0x40, "pink", "blue"), (0xC8C0, 0x40, "pale", "yellow"),
    (0xC900, 0x40, "blue", "purple"), (0xC940, 0x80, "pale", "pink"), (0xC9C0, 0x80, "pink", "blue"), (0xCA40, 0x40, "yellow", "orange"),
    (0xCA80, 0x40, "pale", "orange"), (0xCAC0, 0x40, "blue", "pink"), (0xCB00, 0x40, "bub", "orange"), (0xCB40, 0x40, "yellow", "orange"),
    (0xCB80, 0x40, "orange", "purple"), (0xCBC0, 0x20, "pink", "bub"), (0xCBE0, 0x40, "purple", "blue"), (0xCC20, 0x40, "pink", "yellow"),
    (0xCC60, 0x40, "yellow", "pink"), (0xCCA0, 0x40, "pink", "purple"), (0xCCE0, 0x40, "yellow", "orange"), (0xCD20, 0x40, "bub", "orange"),
    (0xCD60, 0x20, "pink", "purple"), (0xCD80, 0x40, "orange", "pink"), (0xCDC0, 0x20, "pale", "orange"), (0xCDE0, 0x40, "orange", "bub"),
    (0xCE20, 0x20, "pale", "blue"), (0xCE40, 0x40, "orange", "pink"), (0xCE80, 0x20, "blue", "pink"), (0xCEA0, 0x20, "orange", "pink"),
    (0xCEC0, 0x20, "pink", "purple"), (0xCEE0, 0x20, "orange", "blue"), (0xCF00, 0x20, "blue", "pink"), (0xCF20, 0x20, "yellow", "orange"),
    (0xCF40, 0x20, "pink", "purple"), (0xCF60, 0x20, "yellow", "orange"), (0xCF80, 0x20, "pink", "orange"), (0xCFA0, 0x20, "orange", "pink"),
    (0xCFC0, 0x20, "pale", "pink"), (0xCFE0, 0x20, "blue", "pink"), (0xD000, 0x20, "pink", "blue"), (0xD020, 0x20, "blue", "pink"),
    (0xD040, 0x20, "purple", "pink"), (0xD060, 0x60, "yellow", "orange"), (0xD0C0, 0x80, "yellow", "blue"), (0xD140, 0x40, "pale", "pink"),
    (0xD180, 0x80, "orange", "pink"),
    # big food
    (0xD200, 0x100, "orange", "pink"), (0xD300, 0x100, "pink", "orange"), (0xD400, 0x100, "yellow", "orange"),
    (0xD500, 0x100, "orange", "pink"), (0xD600, 0x100, "pink", "orange"), (0xD700, 0x100, "purple", "pink"), (0xD800, 0x100, "blue", "pink"),
    (0xD900, 0x20, "purple", "orange"), (0xD920, 0x20, "yellow", "orange"), (0xD940, 0x40, "pink", "bub"), (0xD980, 0x40, "purple", "bub"),
    (0xD9C0, 0x40, "yellow", "bub"), (0xDA00, 0x40, "blue", "pink"), (0xDA40, 0x40, "pink", "blue"), (0xDA80, 0x80, "orange", "pale"),
    (0xDB00, 0x40, "pink", "orange"), (0xDB40, 0x40, "bub", "yellow"), (0xDB80, 0x40, "yellow", "bub"), (0xDBC0, 0x80, "orange", "pink"),
    (0xDC40, 0x40, "bub", "orange"), (0xDC80, 0x40, "pale", "orange"), (0xDCC0, 0x40, "blue", "pink"), (0xDD00, 0x40, "pink", "orange"),
    (0xDD40, 0x40, "yellow", "orange"), (0xDD80, 0x40, "pink", "orange"), (0xDDC0, 0x40, "orange", "purple"), (0xDE00, 0x40, "purple", "pink"),
    (0xDE40, 0xC0, "orange", "pink"), (0xDF00, 0x80, "blue", "orange"), (0xDF80, 0x40, "pink", "purple"),
    # bubbles, their contents, the letters of EXTEND, points
    (0x654F, 0xE0, "blue", "pink"), (0x662F, 0x40, "yellow", "pink"), (0x666F, 0x40, "blue", "pink"), (0x66AF, 0x40, "pink", "orange"),
    (0x66EF, 0x20, "orange", "pink"), (0x670F, 0x20, "purple", "pink"), (0x672F, 0x20, "blue", "pink"), (0x674F, 0x40, "bub", "pink"),
    (0x678F, 0x20, "purple", "pink"), (0x67AF, 0x20, "pink", "orange"), (0x67CF, 0x20, "yellow", "orange"), (0x67EF, 0x20, "orange", "pink"),
    (0x680F, 0x20, "blue", "pink"), (0x682F, 0x20, "blue", "pink"), (0x684F, 0x20, "orange", "pink"), (0x686F, 0x80, "pale", "pink"),
    (0x68EF, 0x200, "purple", "pink"), (0x730F, 0x40, "yellow", "blue"), (0x734F, 0x20, "blue", "pink"), (0x736F, 0x20, "yellow", "pink"),
    (0x738F, 0x40, "blue", "pink"), (0x73CF, 0x40, "orange", "pink"), (0x740F, 0x40, "blue", "pink"), (0x744F, 0x20, "pink", "bub"),
    (0x746F, 0x20, "purple", "pink"), (0x5F77, 0x100, "blue", "blue"),
    # enemies and what they throw. Some have separate graphics for when they are angry, or for half of that.
    (0x1AFD0, 0x80, "blue", "pink"), (0x1B050, 0x40, "pink", "pink"), (0x1B090, 0xC0, "blue", "pink"),
    (0x1B150, 0xC0, "purple", "pink"),
    (0x1B210, 0x40, "pink", "orange"), (0x1B250, 0x40, "orange", "orange"), (0x1B290, 0x80, "pink", "orange"),
    (0x1B310, 0x40, "yellow", "pink"), (0x1B350, 0x40, "pink", "pink"), (0x1B390, 0xC0, "yellow", "pink"),
    (0x1B450, 0xC0, "pale", "pink"), (0x1B510, 0x60, "orange", "pink"),
    (0x1B570, 0x80, "orange", "pink"), (0x1B5F0, 0x80, "pink", "pink"), (0x1B670, 0xC0, "orange", "pink"), (0x1B730, 0x40, "orange", "pink"),
    (0x1B770, 0x80, "green", "pink"), (0x1B7F0, 0x80, "pink", "pink"), (0x1B870, 0xC0, "green", "pink"), (0x1B930, 0x40, "orange", "pink"),
    (0x1B970, 0x80, "orange", "pink"), (0x1B9F0, 0x80, "pink", "pink"), (0x1BA70, 0xC0, "orange", "pink"), (0x19910, 0x40, "orange", "orange"),
    # the potions in their rounds, and what they throw
    (0x198D0, 0x40, "orange", "orange"), (0x1A030, 0xC0, "orange", "orange"), (0x1A570, 0x40, "orange", "orange"), (0x1A990, 0x80, "orange", "orange"), (0x1A950, 0x40, "boss 25", "boss 25"),
    # bosses
    (0x19950, 0x6E0, "boss 100", "boss 100"), (0x1A0F0, 0x480, "boss 50", "boss 50"), (0x1A5B0, 0x3A0, "boss 75", "boss 75"),
    (0x1AA10, 0x5C0, "boss 25", "boss 25"),
)


def graphics():
    """Palettes for every 32 bytes of the ROM: bits 0-3 with the first object palette, bits 4-7 with the second."""
    table = bytearray([NUMBER["orange"] | NUMBER["pink"] << 4]) * 0x1000
    for offset, size, first, second in SPRITES:
        for block in range(offset // 32, (offset + size - 1) // 32 + (offset % 32 == 0)):
            table[block] = NUMBER[first] | NUMBER[second] << 4
    return table


def tile_palettes():
    """The palette of every background tile, 256 bytes for each scene."""
    maps = bytearray()
    for _, used in SCENES:
        page = bytearray(256)
        for palette, ranges in used.items():
            for tile in tiles(ranges) if ranges else ():
                page[tile] = palette
        maps += page
    return maps


def data():
    """RGBDS source for bb1color.asm."""
    def words(palettes):
        return "\n".join("    dw " + ",".join(f"${color(rgb):04X}" for rgb in palette) for palette in palettes)

    def table(values):
        rows = (values[i:i + 32] for i in range(0, len(values), 32))
        return "\n".join("    db " + ",".join(map(str, row)) for row in rows)

    distinct = list(dict.fromkeys(BLOCKS))
    lines = [f"DEF SCENE EQU ${SCENE:04X}", f"DEF BLANK EQU {BLANK}", 'SECTION "tables",ROMX[$6000],BANK[1]', "BLOCK_COLORS:", "    db " + ",".join(f"LOW(.set{distinct.index(b)})" for b in BLOCKS)]
    lines += [f".set{number}:\n{words([palette])}" for number, palette in enumerate(distinct)]
    lines += ["    ds align[7]", "OBJECT_PALETTES:", words([(WHITE, *palette) for palette in OBJECTS.values()])]
    lines += ["STATUE:", words([STATUE]), "PALETTES:", *(words(palettes) for palettes, _ in SCENES)]
    shared = [max(0, *(NUMBER[name] - 7 for name in used)) for used in SCENE_SPRITES]
    lines += ["SCENE_SPECIALS:", "    db 0," + ",".join(map(str, shared)), "ASSERT HIGH(SCENE_SPECIALS) == HIGH(@)"]
    lines += ["SCENE_SPRITES:", *(f"    dw .scene{number}" for number in range(len(SCENE_SPRITES)))]
    for number, used in enumerate(SCENE_SPRITES):
        lines.append(f".scene{number}:")
        for name, ranges in used.items():
            for part in ranges.split(","):
                run = list(tiles(part))
                lines.append(f"    db {run[0]},{len(run)},{min(NUMBER[name], 7)}")
        lines.append("    db 0,0")
    lines += ["    ds align[8]", "TILES:", table(tile_palettes()), 'SECTION "graphics",ROMX[$7000],BANK[1]', "GRAPHICS:", table(graphics()), ""]
    return "\n".join(lines)
