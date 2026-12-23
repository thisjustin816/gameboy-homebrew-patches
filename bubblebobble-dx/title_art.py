"""The collection's title screen: the two dragons under Part 1's logo, with more colors than a tile map can show.

The logo comes from Part 1's title screen and the dragons from Classic's, where there is only the green one. The
rays, DX and its bubble are drawn here, and so is the shading. hicolor.py turns the picture into tiles and palettes."""
from math import atan2, hypot, pi

import bb2title
import menu_map as at
from bb2title import decode

WIDTH, HEIGHT = 160, 144
WHITE, NAVY, MAGENTA = bb2title.WHITE, bb2title.NAVY, bb2title.MAGENTA
SKY, GREEN, SPIKE, DARK_SPIKE = (0, 123, 247), (0, 231, 66), (255, 222, 115), (173, 132, 16)      # in Classic's and Part 1's art
BLUE, BLUE_SPIKE, DARK_BLUE_SPIKE = (66, 148, 255), (173, 222, 255), (90, 115, 214)
# Shading: colors from top to bottom, or from the middle of the rays out
LETTERS = (255, 90, 222), MAGENTA, (206, 0, 156)
GREENS = (82, 247, 90), GREEN, (0, 148, 57)
BLUES = (107, 189, 255), (49, 132, 255), (24, 82, 214)
CLOUD = (255, 255, 255), (255, 255, 255), (206, 231, 255)
BUBBLES = (222, 247, 255), (156, 214, 255), (99, 165, 247)
RAY, GAP = ((255, 255, 206), (255, 239, 115), (255, 214, 49)), ((255, 247, 165), (255, 206, 41), (255, 148, 16))
DRAGONS_TOP = 64
BRICKS_TOP = 120
LOGO_LEFT, LOGO_TOP = -14, -7              # from where the menu shows it
TRADEMARK = 118, 80
RAYS, CENTER_X, CENTER_Y = 14, 80, 84

# A magenta pixel for each # and a highlight for each o; the outline and the shadow are added around them
DX = (
    "..########......###.....###..",
    ".#oo#######....#oo##...#oo##.",
    ".#o#########...#o####.######.",
    ".#o##..#####....###########..",
    ".####...####.....#########...",
    ".####...####......#######....",
    ".####...####.......#####.....",
    ".####...####.......#####.....",
    ".####...####......#######....",
    ".####...####.....#########...",
    ".####..#####....###########..",
    ".###########...######.######.",
    ".##########....#####...#####.",
    "..########......###.....###..",
)
DX_LEFT, DX_TOP = 114, 34
BUBBLE_LEFT, BUBBLE_TOP, BUBBLE_SIZE = 111, 23, 36
PROMPT, PROMPT_LEFT, PROMPT_TOP = "PUSH START BUTTON", 12, 131


def color(value):
    return tuple((part := value >> shift & 31) << 3 | part >> 2 for shift in (0, 5, 10))


def tile_at(rom, address):
    return decode(bytes(16) if address < 0 else rom[address:address + 16])


def screen_colors(rom, tiles, attributes, palettes):
    """{(x, y): color} of rows of 20 tiles."""
    return {(8 * (cell % 20) + x, 8 * (cell // 20) + y): color(palettes[4 * (attributes[cell] & 7) + value])
            for cell, address in enumerate(tiles) for y, line in enumerate(tile_at(rom, address)) for x, value in enumerate(line)}


def blend(colors, part):
    """The color at a place from 0 to 1 along three colors."""
    part = min(max(part, 0), 1) * 2
    first = colors[int(part > 1)], colors[1 + int(part > 1)]
    part -= part > 1
    return tuple(round(a + (b - a) * part) for a, b in zip(*first))


def shade(cells, flat, colors, top, bottom):
    """The cells with a color from top to bottom in place of each flat one."""
    return {(x, y): blend(colors, (y - top) / (bottom - top)) if value == flat else value for (x, y), value in cells.items()}


def grow(cells):
    return {(x + dx, y + dy) for x, y in cells for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))}


def shape(cells, area):
    """The cells and everything that they enclose in the area."""
    edge = {cell for cell in area - cells if not grow({cell}) <= area}
    outside, todo = set(edge), list(edge)
    while todo:
        for cell in grow({todo.pop()}):
            if cell in area and cell not in cells and cell not in outside:
                outside.add(cell)
                todo.append(cell)
    return area - outside


def logo(part1, top):
    """Part 1's logo in its cloud, without the trademark sign. The menu shows it from its line `top`."""
    picture = {(x, y - top): (WHITE, MAGENTA, SKY, NAVY)[value] for row in range(len(at.PART1_TILES) // 20) for column in range(20)
               for y, line in enumerate(tile_at(part1, at.PART1_TILES[20 * row + column]), 8 * row) for x, value in enumerate(line, 8 * column)
               if 0 <= y - top < 96 and not (x >= TRADEMARK[0] and y - top >= TRADEMARK[1])}
    drawn = {cell for cell, value in picture.items() if value != WHITE}
    found = {(x + LOGO_LEFT, y + LOGO_TOP): picture[x, y] for x, y in shape(drawn, set(picture))}
    letters = {cell for cell, value in found.items() if value == MAGENTA}
    while letters:                              # each letter by itself
        letter = todo = {letters.pop()}
        while todo:
            todo = grow(todo) & letters
            letters -= todo
            letter = letter | todo
        lines = [y for _, y in letter]
        found.update(shade(dict.fromkeys(letter, MAGENTA), MAGENTA, LETTERS, min(lines), max(max(lines), min(lines) + 8)))
    return shade(found, WHITE, CLOUD, 0, 78)


def dragon(classic, blue):
    """The head of Classic's title screen, as {(x, y): color}; the blue one looks the other way."""
    picture = screen_colors(classic, at.CLASSIC_TILES[:240], at.CLASSIC_ATTRIBUTES[:240], at.CLASSIC_BACKGROUND_COLORS)
    for top, left, *tiles, attribute in reversed(at.CLASSIC_SPRITES):       # the first sprite is in front
        for half, address in enumerate(tiles):
            for y, line in enumerate(tile_at(classic, address)):
                for x, value in enumerate(line):
                    cell = left - 8 + x, top - 16 + 8 * half + y
                    if value and cell in picture:
                        picture[cell] = color(at.CLASSIC_SPRITE_COLORS[4 * (attribute & 7) + value])
    red = color(0x181A)
    solid = shape({cell for cell, value in picture.items() if value != WHITE}, set(picture))
    found = {}
    for (x, y), value in picture.items():
        if (x, y) not in solid or value == MAGENTA or y >= 60 or not 50 <= x < 113:
            continue
        value = GREEN if value == red else value
        if blue:
            on_back = y < 40 or x >= 99
            value = {GREEN: BLUE, **({SPIKE: BLUE_SPIKE, DARK_SPIKE: DARK_BLUE_SPIKE} if on_back else {})}.get(value, value)
        found[(112 - x if blue else x - 50), y] = value
    return shade(shade(found, GREEN, GREENS, 12, 56), BLUE, BLUES, 12, 56)


def dx():
    fill = {(x, y): WHITE if mark == "o" else MAGENTA for y, line in enumerate(DX) for x, mark in enumerate(line) if mark != "."}
    fill = shade(fill, MAGENTA, LETTERS, 0, len(DX) - 1)
    outline = grow(fill)
    return {**dict.fromkeys(outline | {(x + 1, y + 1) for x, y in outline}, NAVY), **fill}


def bubble():
    """The bubble that DX is in."""
    radius, shine, found = BUBBLE_SIZE / 2, BUBBLE_SIZE // 4, {}
    for y in range(BUBBLE_SIZE):
        for x in range(BUBBLE_SIZE):
            distance = hypot(x + .5 - radius, y + .5 - radius)
            if distance <= radius:
                found[x, y] = NAVY if distance > radius - 1.1 else blend(BUBBLES, y / BUBBLE_SIZE)
    return {**found, **{(shine + x, shine + y): WHITE for x, y in ((0, 2), (0, 1), (1, 0), (2, -1), (1, 1), (1, 2), (2, 0))}}


def prompt(part1):
    return {(8 * place + x, y): NAVY for place, letter in enumerate(PROMPT) if letter != " "
            for y, line in enumerate(tile_at(part1, at.PART1_ALPHABET + 16 * (ord(letter) - ord("A")))) for x, value in enumerate(line) if value}


def picture(classic, part1, logo_top):
    """The colors of the screen, line by line."""
    rows = []
    for y in range(HEIGHT):
        rows.append([])
        for x in range(WIDTH):
            angle = atan2(y - CENTER_Y, x - CENTER_X) / (2 * pi) * RAYS % 1
            distance = hypot(x - CENTER_X, y - CENTER_Y)
            rows[y].append(WHITE if y >= BRICKS_TOP else blend(RAY if angle < .5 or distance < 10 else GAP, distance / 100))
    border = slice(20 * 12, 20 * 13)
    bricks = screen_colors(classic, at.CLASSIC_TILES[border], at.CLASSIC_ATTRIBUTES[border], at.CLASSIC_BACKGROUND_COLORS)
    for part, left, top in ((logo(part1, logo_top), 0, 0), (dragon(classic, True), 14, DRAGONS_TOP),
                            (dragon(classic, False), 83, DRAGONS_TOP), (bubble(), BUBBLE_LEFT, BUBBLE_TOP), (dx(), DX_LEFT, DX_TOP),
                            (bricks, 0, BRICKS_TOP), (prompt(part1), PROMPT_LEFT, PROMPT_TOP)):
        for (x, y), value in part.items():
            if 0 <= y + top < HEIGHT:                   # the bricks go over the dragons' necks, and the top of the logo's part of the menu is above the screen
                rows[y + top][x + left] = value
    return rows
