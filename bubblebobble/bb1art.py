"""Part 1's sprites for a Game Boy Color: every character solid, with light parts of its own and a dark outline.

The Game Boy's sprites have two shades besides black at most, and their eyes and bellies are holes that show what is behind them. Here,
colors 1, 2 and 3 of a palette are its third (often white), main and dark color (bb1color.OBJECTS), and holes get a color. The rules below say
which color each shade of the ROM's own graphics becomes, so this file has no graphics in it."""
import numpy as np

LIGHT, MAIN, DARK = 1, 2, 3

# (file offset, 8x16 halves, (color for shade 1, for shade 2, for holes), {half: the same for the angry frames, which swap the shades})
SWAPPED = range(4, 8)
ENEMIES = (
    (0x1AFD0, 12, (2, 1, 2), dict.fromkeys((4, 5), (1, 2, 2))),                    # Zen-chan
    (0x1B150, 6, (2, 1, 1), {}),                                                   # Monsta
    (0x1B210, 8, (2, 1, 1), dict.fromkeys((2, 3), (1, 2, 1))),                     # Pulpul
    (0x1B310, 10, (1, 2, 2), {**dict.fromkeys((2, 3), (1, 2, 1)), **dict.fromkeys((8, 9), (2, 2, 2))}),   # Invader, white until it is angry, and its shot
    (0x1B450, 6, (2, 1, 1), {}),                                                   # Mighta
    (0x1B570, 14, (2, 3, 1), dict.fromkeys(SWAPPED, (3, 2, 1))),                   # Hidegons
    (0x1B770, 14, (1, 2, 1), dict.fromkeys(SWAPPED, (2, 1, 1))),                   # Drunk
    (0x1B970, 14, (2, 3, 1), dict.fromkeys(SWAPPED, (3, 2, 1))),                   # Banebou
)
MIRRORED = (0x1B310,)           # drawn as one half and its mirror image
MIGHTA = 0x1B450                # its face is dark: shade 2 above its feet

# Bub: pairs of halves, then the pixels that differ from (main, dark, light): his spikes and arms in the light color, his feet in the
# dark one, one byte for each line. A light pixel at the edge gets a dark outline.
BUB = 0xC000
BURNT = 0xC280                  # three frames of him on fire. The ones after those need no change.
BUB_RULE = (2, 3, 1)
BUB_PAIRS = ((0, 5), (1, 6), (2, 7), (3, 5), (4, 6), (8, 9), (10, 11), (12, 13), (14, 15), (16, 17))
TOP, SIDE = "0103" + "00" * 14, "00807830001C88C0CC88207070040200"
BUB_LIGHT = {**dict.fromkeys((0, 1, 2, 3, 4, 10), TOP), **dict.fromkeys((5, 6, 7), SIDE), 8: "00010000000000000100000000000000",
             9: "80C07830001C08C0CC88387830060000", 11: "00807830001C88C8C69E3E1C00000000"}
BUB_MAIN = {7: "0000000000000000307040" + "00" * 5}
BUB_DARK = {0: "00" * 14 + "060C", 1: "00" * 15 + "08", 7: "00" * 13 + "300000"}


def tile(rom, offset):
    planes = np.unpackbits(np.frombuffer(bytes(rom[offset:offset + 32]), np.uint8)).reshape(16, 2, 8)
    return (planes[:, 0] + 2 * planes[:, 1]).astype(int)


def store(rom, offset, half):
    rom[offset:offset + 32] = np.packbits(np.stack((half & 1, half >> 1), 1).astype(np.uint8)).tobytes()


def holes(shades, open_bottom=True):
    """The clear pixels that the drawing closes in."""
    height, width = shades.shape
    clear, outside = shades == 0, np.zeros((height + 2, width + 2), bool)
    outside[0] = outside[:, 0] = outside[:, -1] = True
    outside[-1] = open_bottom
    clear = np.pad(clear, 1)
    while True:
        grown = outside.copy()
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            grown |= np.roll(outside, step, axis) & clear
        if (grown == outside).all():
            return (clear & ~outside)[1:-1, 1:-1]
        outside = grown


def recolor(shades, rule, inside):
    out = np.choose(shades, (0, rule[0], rule[1], DARK))
    out[inside] = rule[2]
    return out


def mask(lines):
    return np.unpackbits(np.frombuffer(bytes.fromhex(lines or "00" * 16), np.uint8)).reshape(16, 8).astype(bool)


def draw_bub(rom, out):
    for pair in BUB_PAIRS:
        shades = np.hstack([tile(rom, BUB + 32 * half) for half in pair])
        drawn = recolor(shades, BUB_RULE, holes(shades, open_bottom=False))
        for color, masks in ((LIGHT, BUB_LIGHT), (MAIN, BUB_MAIN), (DARK, BUB_DARK)):
            drawn[np.hstack([mask(masks.get(half)) for half in pair])] = color
        light = np.pad(drawn == LIGHT, 1)
        beside = light[:-2, 1:-1] | light[2:, 1:-1] | light[1:-1, :-2] | light[1:-1, 2:]
        drawn[(drawn == 0) & beside] = DARK
        for side, half in enumerate(pair):
            store(out, BUB + 32 * half, drawn[:, 8 * side:8 * side + 8])


def draw_burnt(rom, out):
    for offset in range(BURNT, BURNT + 0xC0, 64):
        shades = np.hstack([tile(rom, offset + 32 * side) for side in (0, 1)])
        drawn = recolor(shades, (1, 2, 1), holes(shades))
        for side in (0, 1):
            store(out, offset + 32 * side, drawn[:, 8 * side:8 * side + 8])


def draw_enemies(rom, out):
    for offset, count, rule, others in ENEMIES:
        for half in range(count):
            first = half & ~1
            if offset in MIRRORED and half < 6:
                own = tile(rom, offset + 32 * half)
                inside = holes(np.hstack((own, own[:, ::-1])))[:, :8]
            else:
                pair = np.hstack([tile(rom, offset + 32 * (first + side)) for side in (0, 1)])
                own, inside = pair[:, 8 * (half - first):][:, :8], holes(pair)[:, 8 * (half - first):][:, :8]
            drawn = recolor(own, others.get(half, rule), inside)
            if offset == MIGHTA:
                face = np.zeros((16, 16), bool)
                face[:12 if half < 4 else 16, 0 if half < 4 else 5:] = True
                drawn[(own == 2) & face[:, 8 * (half - first):][:, :8]] = DARK
            store(out, offset + 32 * half, drawn)


# Items: most are drawn for a light, a main and a dark color as they are. Of these, the light shade is the main color too, or
# the main one with dark in place of the middle shade.
ITEMS = ((0xC460, 0xE000), (0x5F77, 0x6077), (0x654F, 0x68EF), (0x730F, 0x748F), (0x1B510, 0x1B570), (0x1B730, 0x1B770), (0x1B930, 0x1B970), (0x198D0, 0x19950), (0x1A030, 0x1A0F0),
         (0x1A570, 0x1A5B0), (0x1A990, 0x1AA10))
OPEN = {0xC580}                                                 # a ring
SOLID = {0xCB00, 0xCB80, 0xCBC0, 0xCCE0, 0xCD20, 0xCD80, 0xCE40, 0xCF60, 0xD080, 0xD0A0, 0xD1C0, 0xD920, 0xD940, 0xDB00, 0x66EF, 0x674F,
         0x67AF, 0x67EF, 0x730F, 0x73CF, 0x744F, 0x1B930, 0x19910}
SHADED = {0xCF20, 0xD300, 0xDB80, 0xDC40, 0xDD80, 0x678F, 0xC6C0, 0xD980, 0xDF80}


def draw_items(rom, out, sprites):
    for start, size, palette, _ in sprites:
        if not any(low <= start < high for low, high in ITEMS):
            continue
        step = 0x100 if size == 0x100 else 0x40 if size % 0x40 == 0 else 0x20
        for offset in range(start, start + size, step):
            rule = (2, 1, 0) if palette == "blue" else (1, 2, 0) if offset in OPEN else (2, 2, 1) if offset in SOLID else (2, 3, 1) if offset in SHADED else (1, 2, 1)
            halves = [tile(rom, offset + 32 * number) for number in range(step // 32)]
            if step == 0x100:
                whole = np.vstack((np.hstack(halves[:4]), np.hstack(halves[4:])))
            else:
                whole = np.hstack(halves if step == 0x40 else (halves[0], halves[0][:, ::-1]))
            drawn = recolor(whole, rule, holes(whole))
            for number in range(step // 32):
                line, column = 16 * (number // 4), 8 * (number % 4)
                store(out, offset + 32 * number, drawn[line:line + 16, column:column + 8])


# Where all of the changes are: (from, to) in the file. Each is a whole number of tiles and at most 4 KB, and no copy that the game
# makes is partly in one.
REGIONS = ((0xC000, 0xC900), (0xD900, 0xE000), (0xC900, 0xD900), (0x652F, 0x748F), (0x5F77, 0x6077), (0x198D0, 0x19950), (0x1A030, 0x1A0F0),
           (0x1A570, 0x1A5B0), (0x1A990, 0x1AA10), (0x1AFD0, 0x1BB30))


def redraw(rom, sprites):
    """The first game's ROM with its sprites redrawn. sprites is bb1color.SPRITES."""
    out = bytearray(rom)
    draw_bub(rom, out)
    draw_burnt(rom, out)
    draw_enemies(rom, out)
    draw_items(rom, out, sprites)
    return bytes(out)
