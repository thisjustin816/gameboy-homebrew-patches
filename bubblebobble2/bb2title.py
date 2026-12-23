"""Part 2's title logo: its layout and colors.

The logo's art has three shades: white, a fill and an outline. Here every shape gets a color of its own. The robot and the green dragon
have the colors of their sprites. A tile can show four colors, so the color code (bb2color.asm) makes a second copy of the logo's tiles
in video memory bank 1, each drawn for the palette that fits it best."""
from palettes import WHITE

TILE_ART = 0x18000                  # tile 0 in the ROM
COLUMNS = 20
FIRST_ROW = 2                       # of the map
ROWS = (                            # (column, tiles) for each row from FIRST_ROW on
    (3, "03 01 02 -- -- 05 06 07 08 09 0A 0B 0C 0D"),
    *((3, " ".join(f"{16 * row + column:02X}" for column in range(14))) for row in range(1, 8)),
    (6, "0E 0F 2E 2F 4E 4F 6E 6F 04"), (6, "1E 1F 3E 3F 5E 5F 7E 7F"),
)
MAP_ROWS = 13                       # as many as Bubble Bobble DX's menu shows
LETTERS_TOP = 80                    # the line from which every filled shape is part of the words PART 2

MAGENTA, NAVY, GOLD = (255, 0, 214), (0, 24, 41), (247, 189, 0)
GREEN, CREAM = (0, 165, 82), (255, 231, 140)
BLUE = (90, 206, 255)
STEEL, DARK_STEEL = (123, 165, 255), (0, 41, 214)
SHADES = WHITE, MAGENTA, NAVY       # of the art, where no shape below says otherwise
# A color, and one point inside each shape that has it
SHAPES = (
    (GREEN, ((65, 26), (60, 28), (55, 34), (70, 35), (66, 38), (58, 45), (67, 45), (59, 47), (60, 48))),
    (CREAM, ((65, 25), (64, 26), (71, 30), (72, 31), (67, 34), (72, 36), (73, 37), (58, 42), (67, 44), (66, 45), (70, 45), (68, 47))),
    (BLUE, ((44, 52), (49, 52), (55, 53), (51, 54), (59, 54), (52, 55), (53, 56), (54, 57), (43, 58), (57, 60), (57, 62), (43, 63),
            (45, 64), (59, 65))),
    (DARK_STEEL, ((119, 52), (128, 52), (116, 53), (129, 53), (112, 55), (111, 56), (112, 60), (115, 60), (111, 62), (112, 65), (113, 67),
                  (117, 69))),
    (STEEL, ((121, 52), (112, 53), (113, 55), (114, 56), (112, 59), (114, 62), (123, 64), (113, 65), (118, 69), (119, 70))),
    (GOLD, ((51, 76), (63, 79), (77, 79), (86, 79), (102, 79))),
)
# Together these leave the fewest pixels without their color.
PALETTES = (
    (WHITE, MAGENTA, NAVY, GOLD), (WHITE, MAGENTA, NAVY, BLUE), (WHITE, MAGENTA, NAVY, GREEN), (CREAM, MAGENTA, NAVY, GREEN),
    (WHITE, STEEL, NAVY, DARK_STEEL), (STEEL, MAGENTA, NAVY, DARK_STEEL), (WHITE, BLUE, NAVY, GOLD),
)


def layout():
    """The tile in each place of the map's first MAP_ROWS rows, or None."""
    cells = [None] * (MAP_ROWS * COLUMNS)
    for row, (column, numbers) in enumerate(ROWS, FIRST_ROW):
        for place, number in enumerate(numbers.split(), row * COLUMNS + column):
            if number != "--":
                cells[place] = int(number, 16)
    return cells


def decode(tile):
    return [[tile[2 * y] >> 7 - x & 1 | (tile[2 * y + 1] >> 7 - x & 1) << 1 for x in range(8)] for y in range(8)]


def encode(pixels):
    return bytes(sum((row[x] >> plane & 1) << 7 - x for x in range(8)) for row in pixels for plane in (0, 1))


def fill(pixels, x, y):
    """The shape around a point: every pixel of its shade that touches it."""
    found, todo = {(x, y)}, [(x, y)]
    while todo:
        x, y = todo.pop()
        for cell in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if cell not in found and 0 <= cell[0] < 160 and 0 <= cell[1] < len(pixels) and pixels[cell[1]][cell[0]] == pixels[y][x]:
                found.add(cell)
                todo.append(cell)
    return found


def paint(cell, palettes):
    """The palette that shows 8 x 8 colors best, and the tile for it."""
    def nearest(palette):
        return {color: min(range(4), key=lambda number: sum((a - b) ** 2 for a, b in zip(color, palette[number]))) for color in used}

    def error(palette):
        return sum(count * sum((a - b) ** 2 for a, b in zip(color, palette[number])) ** .5
                   for (color, count), number in zip(used.items(), nearest(palette).values()))

    used = {}
    for row in cell:
        for color in row:
            used[color] = used.get(color, 0) + 1
    best = min(range(len(palettes)), key=lambda number: error(palettes[number]))
    numbers = nearest(palettes[best])
    return best, encode([[numbers[color] for color in row] for row in cell])


def recolor(rom):
    """{tile: (palette, tile data)}"""
    cells = layout()
    tiles = {tile: decode(rom[TILE_ART + 16 * tile:TILE_ART + 16 * tile + 16]) for tile in cells if tile is not None}
    blank = [[0] * 8] * 8
    pixels = [[value for tile in cells[row * COLUMNS:(row + 1) * COLUMNS] for value in tiles.get(tile, blank)[y]]
              for row in range(MAP_ROWS) for y in range(8)]
    colors = [[GOLD if value == 1 and y >= LETTERS_TOP else SHADES[value] for value in row] for y, row in enumerate(pixels)]
    for color, points in SHAPES:
        for point in points:
            for x, y in fill(pixels, *point):
                colors[y][x] = color
    found = {}
    for place, tile in enumerate(cells):
        if tile is not None:
            left, top = 8 * (place % COLUMNS), 8 * (place // COLUMNS)
            found[tile] = paint([row[left:left + 8] for row in colors[top:top + 8]], PALETTES)
    return found


def picture(rom):
    """The colors that the title screen shows, line by line."""
    found, cells = recolor(rom), layout()
    shown = {tile: [[PALETTES[palette][number] for number in row] for row in decode(data)] for tile, (palette, data) in found.items()}
    blank = [[WHITE] * 8] * 8
    return [[color for tile in cells[row * COLUMNS:(row + 1) * COLUMNS] for color in shown.get(tile, blank)[y]]
            for row in range(MAP_ROWS) for y in range(8)]


def changes(rom):
    """For each byte of tiles 0-127, the bits that differ in the second copy."""
    changed = bytearray(0x800)
    for tile, (_, data) in recolor(rom).items():
        art = rom[TILE_ART + 16 * tile:TILE_ART + 16 * tile + 16]
        changed[16 * tile:16 * tile + 16] = bytes(a ^ b for a, b in zip(art, data))
    return bytes(changed)
