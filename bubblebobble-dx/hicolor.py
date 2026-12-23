"""Pictures with more colors than eight palettes hold, for a Game Boy Color at double speed.

title_frame in menu.asm writes four palettes after each line: 0-3 before each even line and 4-7 before each odd one. So a palette's
colors stay for two lines. A tile still has one palette number for its eight lines, and each two of its lines share four colors with the
other tiles of that palette. This module chooses the palette of each tile and the colors for every line."""
from functools import lru_cache

from bb2title import encode

COLUMNS, ROWS = 20, 18
HEIGHT = 8 * ROWS


def distance(a, b):
    red, green, blue = (x - y for x, y in zip(a, b))
    return 2 * red * red + 4 * green * green + 3 * blue * blue


@lru_cache(None)
def reduce(counts):
    """Four colors for ((color, pixels), ...), and how far off the pixels then are."""
    groups = [[color, count, ((color, count),)] for color, count in counts]
    off = 0
    while len(groups) > 4:
        cost, first, second = min((distance(a[0], b[0]) * a[1] * b[1] / (a[1] + b[1]), i, j)
                                  for i, a in enumerate(groups) for j, b in enumerate(groups[:i]))
        a, b = groups[first], groups[second]
        total = a[1] + b[1]
        merged = [tuple((x * a[1] + y * b[1]) / total for x, y in zip(a[0], b[0])), total, a[2] + b[2]]
        groups = [group for number, group in enumerate(groups) if number not in (first, second)] + [merged]
        off += cost
    return tuple(tuple(round(part) for part in group[0]) for group in groups), off


def colors_of(rows, places):
    counts = {}
    for line, column in places:
        for color in rows[line][8 * column:8 * column + 8]:
            counts[color] = counts.get(color, 0) + 1
    return tuple(sorted(counts.items()))


def spans(palette):
    """The pairs of lines that a palette's colors stay for."""
    return [(line, min(line + 2, HEIGHT)) for line in range(0, HEIGHT, 2)] if palette < 4 else \
           [(max(line, 0), min(line + 2, HEIGHT)) for line in range(-1, HEIGHT, 2)]


class Picture:
    """The palette of each tile, improved until no change of one tile, and no exchange of two, helps."""

    def __init__(self, rows):
        self.rows, self.used = rows, [[frozenset()] * 8 for _ in range(ROWS)]      # the columns of each palette, for each row
        self.costs = {}
        for row in range(ROWS):
            for column in sorted(range(COLUMNS), key=lambda column: -len(colors_of(rows, [(line, column) for line in range(8 * row, 8 * row + 8)]))):
                self.move(row, column, min(range(8), key=lambda number: self.change(row, {number: self.used[row][number] | {column}})))
        while any([self.improve(row) for row in range(ROWS)]):
            pass

    def places(self, start, end, palette, row=None, columns=()):
        """The tiles' lines that a palette has from start to end, if it had these columns in the row."""
        return tuple((line, column) for line in range(start, end)
                     for column in sorted(columns if line // 8 == row else self.used[line // 8][palette]))

    def cost(self, row, palette, columns):
        """How far off the lines are that the palette's columns in a row have a part in."""
        total = 0
        for start, end in spans(palette):
            if start < 8 * row + 8 and end > 8 * row:
                places = self.places(start, end, palette, row, columns)
                if places not in self.costs:
                    self.costs[places] = reduce(colors_of(self.rows, places))[1]
                total += self.costs[places]
        return total

    def change(self, row, columns):
        return sum(self.cost(row, palette, new) - self.cost(row, palette, self.used[row][palette]) for palette, new in columns.items())

    def move(self, row, column, palette):
        self.used[row] = [columns - {column} | ({column} if number == palette else frozenset()) for number, columns in enumerate(self.used[row])]

    def improve(self, row):
        """Make the best change to a row, if there is one."""
        used, options = self.used[row], []
        home = {column: number for number in range(8) for column in used[number]}
        for column, old in home.items():
            options += [{old: used[old] - {column}, new: used[new] | {column}} for new in range(8) if new != old]
            options += [{old: used[old] - {column} | {other}, new: used[new] - {other} | {column}}
                        for other, new in home.items() if other > column and new != old]
        options += [{a: used[b], b: used[a]} for a in range(8) for b in range(a)]
        best = min(options, key=lambda columns: self.change(row, columns))
        if self.change(row, best) > -1e-6:
            return False
        self.used[row] = [best.get(number, columns) for number, columns in enumerate(used)]
        return True


def build(rows):
    """Return ([(tile, palette)] for 20 x 18 cells, and the palettes to write: all eight for the first line, then four for each line).
    The colors of rows are three values from 0 to 31."""
    best = Picture(rows)
    shown = {}                                  # {(line, palette): four colors}
    for palette in range(8):
        for start, end in spans(palette):
            four = reduce(colors_of(rows, best.places(start, end, palette)))[0]
            shown.update({(line, palette): (four * 4)[:4] if four else ((0, 0, 0),) * 4 for line in range(start, end)})
    cells = []
    for row in range(ROWS):
        for column in range(COLUMNS):
            palette = next(number for number, columns in enumerate(best.used[row]) if column in columns)
            cells.append((encode([[min(range(4), key=lambda number: distance(shown[line, palette][number], color))
                                   for color in rows[line][8 * column:8 * column + 8]] for line in range(8 * row, 8 * row + 8)]), palette))
    writes = [shown[0, palette] for palette in range(8)]
    for line in range(1, HEIGHT):
        writes += [shown[line, palette + line % 2 * 4] for palette in range(4)]
    return cells, writes
