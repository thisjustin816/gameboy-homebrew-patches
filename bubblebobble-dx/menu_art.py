"""Build the graphics of the title screen (title_art.py) and the game menu from the three games' own title screens.

menu_map.py says where the art of Classic and Part 1 is, and bb2title.py has the layout and colors of Part 2's logo."""
import bb2title
import hicolor
import menu_map as at
import title_art
from bb2title import CREAM, DARK_STEEL, STEEL, decode, encode

TITLES = ("PART 1", "PART 2", "CLASSIC")
MESSAGE = "THIS GAME NEEDS A", "", "GAME BOY COLOR"      # on a Game Boy
WHITE, BLACK = 0x7FFF, 0x0000


def rgb(red, green, blue):
    return red >> 3 | green >> 3 << 5 | blue >> 3 << 10


MAGENTA, SKY, NAVY = rgb(*bb2title.MAGENTA), rgb(0, 123, 247), rgb(*bb2title.NAVY)

LOGO_ROWS = 12                  # above the box, which is always the window
TEXT_PALETTE = 4                # Classic's own white, two grays and black
LOGO_PALETTE = 6
PART2_PALETTES = dict(zip((2, 3, 5, 6, 7), (
    *bb2title.PALETTES[:2], (CREAM, bb2title.MAGENTA, bb2title.NAVY, bb2title.GREEN),
    (STEEL, bb2title.MAGENTA, bb2title.NAVY, DARK_STEEL), (bb2title.WHITE, STEEL, bb2title.NAVY, bb2title.GREEN))))
TINT_PALETTE = 3                # and up, for the sprites on the Part 2 logo
HAND_ATTRIBUTE = 2              # Classic's own sprite palette for its hand
FONT_LEFT, FONT_TOP, LINE_HEIGHT = 17, 1, 10    # in the box's 128 x 32 inside
HAND_X, HAND_Y = 24, 105 + 16


class Tiles:
    """Tiles for one kind of layer, spread over both video memory banks, each kept once."""

    def __init__(self, size):
        self.size, self.index, self.data = size, {}, []

    def add(self, tile):
        if tile not in self.index:
            self.index[tile] = len(self.data)
            self.data.append(tile)
        return self.index[tile]

    def place(self, number, attribute):
        """(tile number, attribute) as the hardware wants them."""
        per_bank = 256 * 16 // self.size
        if number >= 2 * per_bank:
            raise ValueError("too many menu tiles")
        return number % per_bank * self.size // 16, attribute | number // per_bank << 3


def tile_at(rom, address):
    return bytes(16) if address < 0 else bytes(rom[address:address + 16])


def title_text(classic):
    """The three titles in Classic's font with its shadow, as the 16 x 4 tiles inside the box."""
    pixels = [[0] * 128 for _ in range(32)]
    for line, title in enumerate(TITLES):
        for column, letter in enumerate(title):
            if letter == " ":
                continue
            glyph = decode(tile_at(classic, at.CLASSIC_FONT[letter]))
            for offset, shade in ((1, 1), (0, 3)):
                for y in range(8):
                    for x in range(8):
                        if glyph[y][x]:
                            pixels[FONT_TOP + line * LINE_HEIGHT + y + offset][FONT_LEFT + 8 * column + x + offset] = shade
    return [[encode([row[8 * x:8 * x + 8] for row in pixels[8 * y:8 * y + 8]]) for x in range(16)] for y in range(4)]


def logo_pixels(rom, tiles):
    rows = []
    for row in range(len(tiles) // 20):
        cells = [decode(tile_at(rom, address)) for address in tiles[20 * row:20 * row + 20]]
        rows += [[value for cell in cells for value in cell[y]] for y in range(8)]
    return rows


def middle(pixels):
    """How far down the logo starts in its map to stand centered above the box."""
    used = [y for y, row in enumerate(pixels) if any(row)]
    height = used[-1] - used[0] + 1
    return used[0] - (8 * LOGO_ROWS - height) // 2


def cover(pixels, colors):
    """8 x 16 sprites for the pixels in {(x, y): color} that have one of these three colors: (left, top, two tiles)."""
    left_over, sprites = {cell for cell, color in pixels.items() if color in colors}, []
    while left_over:
        top = min(y for _, y in left_over)
        left = min(x for x, y in left_over if y < top + 16)
        grid = [[colors.index(pixels[cell]) + 1 if (cell := (left + x, top + y)) in left_over else 0 for x in range(8)] for y in range(16)]
        sprites.append((left, top, encode(grid[:8]) + encode(grid[8:])))
        left_over -= {(left + x, top + y) for x in range(8) for y in range(16)}
    return sprites


def sprite_table(front, sprites):
    """The sprite memory for [(y, x, tile, attribute)], whose tiles go to `front`."""
    if len(sprites) > 40 or any(sum(top <= y < top + 16 for top, _, _, _ in sprites) > 10 for y in range(160)):
        raise ValueError("too many sprites")
    table = b""
    for y, x, tile, attribute in sprites:
        number, attribute = front.place(front.add(tile), attribute)
        table += bytes((y, x, number, attribute))
    return table.ljust(160, b"\0")


def tint_sprites(pixels, tints):
    """Sprites for {(x, y): color}, with the palettes in {number: three colors}: (the palettes, [(y, x, tile, palette)])."""
    return ({slot: [WHITE, *(rgb(*color) for color in tint)] for slot, tint in tints.items()},
            [(y + 16, x + 8, tile, slot) for slot, tint in tints.items() for x, y, tile in cover(pixels, tint)])


def color_table(*palettes):
    return b"".join(color.to_bytes(2, "little") for palette in palettes for color in palette)


def build_title(classic, part1):
    """The title screen, as (tiles, map with attributes, palettes for each line)."""
    picture = title_art.picture(classic, part1, middle(logo_pixels(part1, at.PART1_TILES)))
    cells, palettes = hicolor.build([[tuple(value >> 3 for value in color) for color in row] for row in picture])
    back, planes = Tiles(16), [bytearray(32 * 18), bytearray(32 * 18)]
    for cell, (tile, palette) in enumerate(cells):
        place = cell // 20 * 32 + cell % 20
        planes[0][place], planes[1][place] = back.place(back.add(tile), palette)
    return back, planes, color_table(*([red | green << 5 | blue << 10 for red, green, blue in palette] for palette in palettes))


def build(classic, part1, part2):
    """Return (tiles, maps, screens): the menu's tile data, its two maps with attributes, and for each game its colors, sprites and scroll."""
    back, front = Tiles(16), Tiles(32)
    maps = [bytearray(0x800), bytearray(0x800)]
    blank = back.add(bytes(16))
    for cell in range(0x800):
        number, attribute = back.place(blank, TEXT_PALETTE)
        maps[0][cell], maps[1][cell] = number, attribute

    def put(base, row, column, tile, attribute):
        number, attribute = back.place(back.add(tile), attribute)
        maps[0][base + 32 * row + column], maps[1][base + 32 * row + column] = number, attribute

    # Rows 0-11 of Classic's title, then logo 1 from row 13 of the first map; the box and logo 2 in the second.
    used = set()
    for row in range(LOGO_ROWS):
        for column in range(20):
            cell = 20 * row + column
            put(0, row, column, tile_at(classic, at.CLASSIC_TILES[cell]), at.CLASSIC_ATTRIBUTES[cell])
    text = title_text(classic)
    for row in range(6):
        for column in range(20):
            # Classic's own border: its first row, its sides (two rows, repeated) and its last row.
            source = 20 * (12 + (0 if row == 0 else 5 if row == 5 else 2 + (row - 1) % 2)) + column
            if 0 < row < 5 and 2 <= column < 18:
                put(0x400, row, column, text[row - 1][column - 2], TEXT_PALETTE)
            else:
                put(0x400, row, column, tile_at(classic, at.CLASSIC_TILES[source]), at.CLASSIC_ATTRIBUTES[source])
                used.add(at.CLASSIC_ATTRIBUTES[source] & 7)
    if used & {LOGO_PALETTE, *PART2_PALETTES}:
        raise ValueError(f"the box uses background palettes {used}")

    for row in range(LOGO_ROWS + 1):
        for column in range(20):
            put(0, 13 + row, column, tile_at(part1, at.PART1_TILES[20 * row + column]), LOGO_PALETTE)
    # The box needs palettes of its own, which leaves Part 2's logo fewer than on its title screen. Sprites have the missing colors.
    picture, missing = bb2title.picture(part2), {}
    for row in range(LOGO_ROWS + 1):
        for column in range(20):
            cell = [line[8 * column:8 * column + 8] for line in picture[8 * row:8 * row + 8]]
            number, tile = bb2title.paint(cell, list(PART2_PALETTES.values()))
            put(0x400, 13 + row, column, tile, list(PART2_PALETTES)[number])
            for y, line in enumerate(decode(tile)):
                for x, value in enumerate(line):
                    if list(PART2_PALETTES.values())[number][value] != cell[y][x]:
                        missing[8 * column + x, 8 * row + y] = cell[y][x]

    colors = at.CLASSIC_BACKGROUND_COLORS
    sprite_colors = at.CLASSIC_SPRITE_COLORS
    screens = []

    def screen(changes, sprite_changes, sprites, scroll):
        hand = [s for s in at.CLASSIC_SPRITES if s[0] == 128]
        left = min(s[1] for s in hand)
        line = len(screens)
        sprites = [(HAND_Y + LINE_HEIGHT * line, HAND_X + s[1] - left, tile_at(classic, s[2]) + tile_at(classic, s[3]), s[4]) for s in hand] + sprites
        palettes = color_table(*(change.get(slot, base[4 * slot:4 * slot + 4])
                                 for base, change in ((colors, changes), (sprite_colors, sprite_changes)) for slot in range(8)))
        screens.append((palettes, sprite_table(front, sprites), scroll))

    screen({LOGO_PALETTE: (WHITE, MAGENTA, SKY, NAVY)}, {}, [], 8 * 13 + middle(logo_pixels(part1, at.PART1_TILES)))
    shift = middle([[color != bb2title.WHITE for color in line] for line in picture])
    wanted = sorted(set(missing.values()))
    tints, sprites = tint_sprites({(x, y - shift): color for (x, y), color in missing.items()},
                                  {TINT_PALETTE + n // 3: (wanted[n:n + 3] * 3)[:3] for n in range(0, len(wanted), 3)})
    screen({slot: [rgb(*color) for color in palette] for slot, palette in PART2_PALETTES.items()}, tints, sprites, 8 * 13 + shift)
    screen({}, {}, [(s[0], s[1], tile_at(classic, s[2]) + tile_at(classic, s[3]), s[4]) for s in at.CLASSIC_SPRITES if s[0] != 128], 0)
    return back, front, maps, screens


def tile_blocks(back, front):
    """(video memory bank, address, data) for every tile. Background numbers 0-127 are at $9000, 128-255 at $8800, sprites from $8000."""
    blocks = []
    for bank in (0, 1):
        tiles = back.data[256 * bank:256 * bank + 256]
        blocks += [(bank, 0x9000, b"".join(tiles[:128])), (bank, 0x8800, b"".join(tiles[128:]))]
        blocks.append((bank, 0x8000, b"".join(front.data[128 * bank:128 * bank + 128])))
    for bank, address, data in blocks:
        if address == 0x8000 and len(data) > 0x800 and any(b == bank and a == 0x8800 and d for b, a, d in blocks):
            raise ValueError("sprite tiles run into background tiles")
    return [block for block in blocks if block[2]]


def assembly(classic, part1, part2):
    """The data as RGBDS source for menu.asm."""
    back, front, maps, screens = build(classic, part1, part2)
    title_tiles, title_map, title_colors = build_title(classic, part1)
    lines = []

    def data(raw):
        lines.extend("    db " + ",".join(f"${value:02X}" for value in raw[i:i + 32]) for i in range(0, len(raw), 32))

    def blocks(label, tiles, planes):
        lines.append(f"{label}:              ; video memory bank, destination, length, data; bank $FF ends the list")
        for bank, address, raw in tiles + [(0, 0x9800, bytes(planes[0])), (1, 0x9800, bytes(planes[1]))]:
            lines.extend((f"    db {bank}", f"    dw ${address:04X},{len(raw)}"))
            data(raw)
        lines.append("    db $FF")

    blocks("menu_blocks", tile_blocks(back, front), maps)
    letters = sorted(set("".join(MESSAGE)) - {" "})
    lines.append("message_tiles:")
    data(b"".join(tile_at(classic, at.CLASSIC_ALPHABET + 16 * (ord(letter) - ord("A"))) for letter in letters))
    lines.append("message_map:")
    data(bytes(letters.index(letter) + 1 if letter != " " else 0 for line in MESSAGE for letter in line.center(20).ljust(32)))
    lines.append('SECTION "menu sprites",ROMX[$7B00],BANK[1]')
    lines.append("menu_sprites:             ; a page for each game, so that the sprite copy can start at $xx00")
    for _, sprites, _ in screens:
        data(sprites.ljust(256, b"\0"))
    lines.append("menu_colors:              ; background, then sprites, 128 bytes a game")
    for colors, _, _ in screens:
        data(colors)
    lines.append("menu_scroll:")
    data([scroll for _, _, scroll in screens])
    lines.append('SECTION "title",ROMX[$4000],BANK[2]')
    blocks("title_blocks", tile_blocks(title_tiles, Tiles(32)), title_map)
    lines.append("title_colors:")
    data(title_colors)
    return "\n".join(lines) + "\n"
