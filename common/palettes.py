"""Game Boy Color palette helpers."""

WHITE, BLACK = (255, 255, 255), (0, 0, 0)


def color(rgb):
    """The two-byte value for a color of three values from 0 to 255."""
    red, green, blue = (round(value * 31 / 255) for value in rgb)
    return red | green << 5 | blue << 10


def tiles(ranges):
    """The tile numbers in a list of hexadecimal ranges, such as "28-2C,30"."""
    for part in ranges.split(","):
        first, _, last = part.partition("-")
        yield from range(int(first, 16), int(last or first, 16) + 1)
