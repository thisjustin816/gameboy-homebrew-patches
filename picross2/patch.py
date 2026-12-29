#!/usr/bin/env python3
"""Revise the English text of Zed's Picross 2 translation (Game Boy).

  1. Rewrites messages in the tutorial, the Wario's Picross rules and the
     stage-clear screens: typos, punctuation and lines that say something else
     than the Japanese does. text.py lists them.
  2. Points the last stage-clear message at its first letter. The translation
     moved the text by one character and left the pointer behind.
  3. Rewrites the reveal captions that are misspelled or don't match the
     Japanese caption, centered the way the translation centers them.
  4. Gives Quick Picross its Japanese letter puzzles back and has them fill in 30 new
     English phrases. Each puzzle is worth its share of the phrase's letters.
  5. Redraws one word of the TIME LIMIT OFF text on the CONFIG screen.
  6. Puts the shop sign back on the Quick Picross screen, reading SOBA, and draws the
     GOT IT! button in heavier letters.
  7. Adds nine glyphs of narrow letters, for the one caption that needs them, and
     five pairs of ordinary characters, which make the captions shorter in the ROM.
     A thinner space keeps three more captions off the frame.
  8. Repairs the global checksum. The header checksum is unchanged.

The new texts go where the old ones were and in the free space at the end of the
same bank, with their pointers changed to match. The build refuses any ROM it
has no profile for, and any text whose current wording is not the one text.py
expects.
"""
import argparse
import hashlib
import pathlib
import string
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
sys.path.insert(0, str(HERE))
from checksum import OFF_GLOBAL_SUM, OFF_HDR_SUM, global_checksum, header_checksum
from ips import make_ips
import text

IPS_NAME = "Picross2-text-fixes.ips"
BANK_SIZE = 0x4000

TRANSLATION = {
    "name": "Picross 2 (Japan) (SGB Enhanced), English translation v1.0 by Zed",
    "widths": 0x3434,           # one byte per glyph
    "positions": 0x3534,        # one word per glyph: tile row, then tile column * 16 + pixel row * 2
    "font": 0x5C000,            # 16 tiles a row
    "message_bank": 0x02,
    # Tables of message pointers, as (file offset, entries).
    "message_tables": [(0xB551, 9), (0x6C2AE, 29)],
    "captions": {               # mode: (bank, pointer table, pointers per stage)
        "easy": (0x09, 0x24E16, 1),
        "mario": (0x09, 0x24469, 4),
        "wario": (0x15, 0x57480, 4),
    },
    "phrase_bank": 0x08,
    "phrase_table": 0x20A5B,    # three volumes of ten
    "phrase_counts": 0x2061C,   # the number of puzzles in each phrase
    "puzzle_pictures": 0x1F400, # one letter each, a byte per row
    "next_puzzle": 0x20764,     # turns the letter code in HL into the address of its picture
    "draw_solved": (0x20928, 0x2092D),      # the two bytes of the routine called to draw a solved letter
    "phrase_space": 0x20757,    # how far a space moves the next letter of a phrase, in pixels
    "config_word": 0x76800 + 0x03 * 16,     # tiles $83 to $86, right to left on the screen
    "sign": 0x41150,            # the shop sign: five tiles over five
    "button": (0x413B0, 0x414B0),           # the GOT IT! button: its top five tiles, then its bottom five
}
# The translation's IPS leaves the global checksum wrong. Some copies have it repaired, and nothing
# else differs, so both give the same patched ROM.
ROM_PROFILES = {
    "34bc051c58166d7bd1fc2540870edfdb": TRANSLATION,
    "6d5ce8847acd4a27190e32207859f467": TRANSLATION,
}

LINE = 0xFFFE
END = 0xFFFF
SPACE = 0xDF
CAPTION_CENTER = 45                 # the column captions are centered on, in pixels
CAPTION_MAX = 87                    # one more pixel draws over the box's frame
CAPTIONS_PER_STAGE = 10
PHRASE_SPACE = 6                     # was 8, the width of a Japanese letter and wide for English ones
THIN_SPACE = 0xFF                    # an unused glyph: a space one pixel narrower
NARROW_CODES = range(0xF1, 0xFA)     # unused glyphs that this patch fills, one or two letters each
PAIR_CODES = range(0xFA, 0xFF)       # and five pairs in the game's own letters, to save room

# The message and caption font. Many glyphs hold two letters. Captions set letters one pixel apart
# and messages two, so the font has the common pairs twice: one pixel apart for captions, and two
# pixels apart from $AB to $DE for messages.
GLYPHS = {
    first + i: letters
    for first, run in (
        (0x00, "A B C D E F G H I J K L M N O P Q R S T U V W X Y Z"),
        (0x1A, "a b c d e f g h i j k l m n o p q r s t u v w x y z"),
        (0x4A, "re ou ea or ag xt"),
        (0x53, "ne"),
        (0x5D, "no ed"),
        (0x61, "sa"),
        (0x64, "ow"),
        (0x66, "us el oy ir de da do ur ps ke ba sh ta ph ai am lu os te il ck mo oo om me ht "
               "au un ti at li ee bu se sk 's io as ri en st in ol ing on la ch ho ra al is ov "
               "le an it ll es ar"),
        (0xA0, "0 1 2 3 4 5 6 7 8 9 -"),
        (0xAB, "re ou ea or ag xt ne no ed el ir ke ai lu ck oo un ti at bu 's io as en st in "
               "on la ch is ov le an it ll es th er to et ic ro ss ho ar t u v w x y z"),
        (0xE0, ", . ( )"),
        (0xE4, "\N{MULTIPLICATION SIGN}"),
        (0xE5, "\" ' ! ? : th er to et ic ro ss"),
        (NARROW_CODES[0], "ac hy ce ph al os au ru s"),
    )
    for i, letters in enumerate(run.split())
} | dict(zip(PAIR_CODES, (" s", "e ", " b", "ig", "of"))) | {SPACE: " ", THIN_SPACE: " ", LINE: "\n"}
CAPTION_CODES = {letters: code for code, letters in GLYPHS.items()
                 if not 0xAB <= code < SPACE and code not in (*NARROW_CODES, THIN_SPACE)}
MESSAGE_CODES = {letters: code for code, letters in GLYPHS.items()
                 if (len(letters) == 2) == (0xAB <= code < SPACE) and code not in (*NARROW_CODES, THIN_SPACE)}

PHRASE_CODES = {letter: code for letter, code in CAPTION_CODES.items() if len(letter) == 1}

# "Pachycephalosaurus" is 105 pixels wide in the game's letters. These are one or two pixels narrower.
NARROW_CAPTION = "Pachycephalosaurus"
NARROW_LETTERS = {
    "a": "....|....|....|###.|...#|.###|#..#|.###|....|....",
    "c": "...|...|...|.##|#..|#..|#..|.##|...|...",
    "e": "....|....|....|.##.|#..#|####|#...|.###|....|....",
    "h": "#...|#...|#...|###.|#..#|#..#|#..#|#..#|....|....",
    "l": "#|#|#|#|#|#|#|#|.|.",
    "o": "....|....|....|.##.|#..#|#..#|#..#|.##.|....|....",
    "p": "....|....|....|###.|#..#|#..#|#..#|###.|#...|#...",
    "r": "...|...|...|#.#|##.|#..|#..|#..|...|...",
    "s": "....|....|....|.###|#...|.##.|...#|###.|....|....",
    "u": "....|....|....|#..#|#..#|#..#|#..#|.###|....|....",
    "y": ".....|.....|.....|#...#|#...#|.#.#.|.#.#.|..#..|..#..|##...",
}

# The original sign says WANKO, for wanko soba. The translation drew a plain awning over it.
# This is the original curtain. Color 1 is white, 0 light gray, 2 dark gray and 3 black.
SIGN = """
1112211111122111111221111112211111122111
0002200000022000000220000002200000022000
3333333333333333333333333333333333333333
2222222222222222222222222222222222222222
2222222222222222222222222222222222222222
2222221111122211112221111122221111222222
2222211222222112211221122112211221122222
2222211111222112211221111122211221122222
2222221111122112211221122112211111122222
2222222221122112211221122112211221122222
2222211111222211112221111122211221122222
2222222222222222222222222222222222222222
2222222222222222222222222222222222222222
2222222022222220222222202222222022222222
2222222022222220222222202222222022222222
3333333033333330333333303333333033333333
"""

# The Quick Picross button that opens the letter picker, with strokes as heavy as the Japanese ones.
# Color 0 turns white when the button is chosen.
BUTTON = """
3333333333333333333333333333333333333000
3222222222222222222222222222222222223000
3200000000000000000000000000000000023000
3200000000000000000000000000000000023000
3200222200222022222200220222222022023000
3202200002202200220000220002200022023000
3202200002202200220000220002200022023000
3202202202202200220000220002200022023000
3202202202202200220000220002200022023000
3202202202202200220000220002200000023000
3202202202202200220000220002200022023000
3200222200222000220000220002200022023000
3200000000000000000000000000000000023000
3200000000000000000000000000000000023000
3222222222222222222222222222222222223000
3333333333333333333333333333333333333000
"""

# The word the CONFIG screen draws in tiles $86 to $83, and the space before "puzzle".
CONFIG_OLD = """
.......................#.......#
......................#.#......#
..###.###..#.##..##...#...#..#.#
.#.......#.##...#..#.####.#..#.#
.#.....###.#....####..#...#..#.#
.#....#..#.#....#.....#...#..#.#
..###..###.#.....###..#....###.#
................................
"""
CONFIG_NEW = """
...........#..................#.
...........#..................#.
.#.##..##..#.###..#.#..##...###.
.##...#..#.#....#.#.#.#..#.#..#.
.#....####.#..###..#..####.#..#.
.#....#....#.#..#.#.#.#....#..#.
.#.....###.#..###.#.#..###..###.
................................
"""


def word(rom, offset):
    return rom[offset] | rom[offset + 1] << 8


def file_offset(bank, address):
    return bank * BANK_SIZE + address % BANK_SIZE


def encode(letters, glyphs):
    """The fewest glyph codes that spell a text."""
    best = [[]]
    for end in range(1, len(letters) + 1):
        tries = [best[end - n] + [glyphs[letters[end - n:end]]] for n in (1, 2, 3)
                 if n <= end and best[end - n] is not None and letters[end - n:end] in glyphs]
        best.append(min(tries, key=len, default=None))
    if best[-1] is None:
        raise SystemExit(f"no glyphs for {letters!r}")
    return best[-1]


def read_codes(rom, offset):
    codes = []
    while (code := word(rom, offset)) != END:
        codes.append(code)
        offset += 2
    return codes


def decode(codes):
    return "".join(GLYPHS[c] for c in codes)


def width(rom, profile, codes):
    """Pixels from the first column to the last, one blank column between glyphs."""
    return sum(rom[profile["widths"] + c] + 1 for c in codes) - 1


def caption_codes(rom, profile, letters):
    """The glyph codes of a caption, squeezed where it would not fit in the box. rom has the new glyphs."""
    if letters == NARROW_CAPTION:
        return [CAPTION_CODES[letters[0]], *NARROW_CODES]
    codes = encode(letters, CAPTION_CODES)
    if width(rom, profile, codes) == CAPTION_MAX + 1 and " " in letters:
        space = letters.index(" ", letters.find(", ") + 1)      # after a comma, which leaves the most room
        codes = encode(letters[:space], CAPTION_CODES) + [THIN_SPACE] + encode(letters[space + 1:], CAPTION_CODES)
    return codes


def pack(codes):
    return b"".join(c.to_bytes(2, "little") for c in codes)


class Bank:
    """Places the new texts of one bank in the room the old ones leave and the blank bytes at the
    end of the bank."""

    def __init__(self, rom, bank):
        self.rom = rom
        end = start = (bank + 1) * BANK_SIZE
        while rom[start - 1] == 0xFF:
            start -= 1
        start += 2                  # the last text before it may end in this $FFFF
        self.free = [(start, end - start)]
        self.waiting = []

    def reserve(self, size):
        """Takes room at the end of the bank for something that can't move later."""
        start, free = self.free[0]
        self.free[0] = start, free - size
        return start + free - size

    def replace(self, start, size, data, pointers):
        """pointers: functions that each write a new address to one pointer to this text."""
        self.rom[start:start + size] = b"\xFF" * size
        self.free.append((start, size))
        self.waiting.append((data, pointers))

    def finish(self):
        slots = []
        for start, size in sorted(self.free):
            if slots and sum(slots[-1]) == start:
                slots[-1] = slots[-1][0], slots[-1][1] + size
            else:
                slots.append((start, size))
        for data, pointers in sorted(self.waiting, key=lambda w: -len(w[0])):
            fits = [slot for slot in slots if slot[1] >= len(data)]
            if not fits:
                raise SystemExit(f"no room for {len(data)} more bytes; free: {sorted(n for _, n in slots)}")
            start, size = slot = min(fits, key=lambda s: s[1])
            slots.remove(slot)
            slots.append((start + len(data), size - len(data)))
            self.rom[start:start + len(data)] = data
            for write in pointers:
                write(BANK_SIZE + start % BANK_SIZE)


def message_pointers(rom, profile):
    """{address: [functions that change one pointer to it]}, for every message."""
    found = {}

    def table_entry(offset):
        def write(address):
            rom[offset:offset + 2] = address.to_bytes(2, "little")
        return write

    def code_site(offset):
        def write(address):
            rom[offset + 1], rom[offset + 6] = address & 0xFF, address >> 8
        return write

    for table, count in profile["message_tables"]:
        for offset in range(table, table + 2 * count, 2):
            found.setdefault(word(rom, offset), []).append(table_entry(offset))
    # ld a,low / ld [$D56D],a / ld a,high / ld [$D56E],a
    for i in range(0x8000, 0x24000):
        if (rom[i] == 0x3E and rom[i + 2:i + 6] == b"\xEA\x6D\xD5\x3E" and rom[i + 7:i + 10] == b"\xEA\x6E\xD5"):
            found.setdefault(rom[i + 1] | rom[i + 6] << 8, []).append(code_site(i))
    return found


def message_codes(address, message):
    """The 3-and-1 example has four lines. Use tighter pairs on its longest line."""
    if address == 0x706D:
        first, longest, last = message[1:].split("\n")
        tight = {k: v for k, v in CAPTION_CODES.items() if v not in PAIR_CODES}
        tight[" "] = THIN_SPACE
        return [LINE, *encode(first, MESSAGE_CODES), LINE, *encode(longest, tight),
                LINE, *encode(last, MESSAGE_CODES)]
    return encode(message, MESSAGE_CODES)


def patch_messages(rom, profile, say):
    pointers = message_pointers(rom, profile)
    bank = profile["message_bank"]
    tail = Bank(rom, bank)
    for address, (old, new) in text.MESSAGES.items():
        start = file_offset(bank, address)
        codes = read_codes(rom, start)
        if decode(codes) != old:
            raise SystemExit(f"message {address:#06x}: expected {old!r}, found {decode(codes)!r}")
        if address not in pointers:
            raise SystemExit(f"message {address:#06x} has no pointer")
        tail.replace(start, 2 * len(codes) + 2, pack(message_codes(address, new)) + b"\xFF\xFF", pointers[address])
    tail.finish()
    say(f"{len(text.MESSAGES)} messages")

    # The last stage-clear message starts one character before its pointer.
    old, new = text.NEXT_STAGE
    start = file_offset(bank, old)
    table, count = profile["message_tables"][1]
    last = table + 2 * (count - 1)
    if word(rom, last) != old + 2 or decode(read_codes(rom, start)) != new:
        raise SystemExit("the last stage-clear message is not where the patch expects it")
    rom[last:last + 2] = old.to_bytes(2, "little")
    say(f"{last:#07x}: pointer {old + 2:#06x} -> {old:#06x}")


def caption_keys():
    for mode, stages in (("easy", 1), ("mario", 10), ("wario", 10)):
        for stage in range(1, stages + 1):
            for number in range(1, CAPTIONS_PER_STAGE + 1):
                yield mode, stage, number


def caption_slot(profile, mode, stage, number):
    bank, table, per_stage = profile["captions"][mode]
    index = (stage - 1) * CAPTIONS_PER_STAGE + number - 1
    return bank, table + (index * per_stage + per_stage - 1) * 2


def read_caption(rom, profile, mode, stage, number):
    """(pointer's offset, caption's offset, x, y, glyph codes)"""
    bank, pointer = caption_slot(profile, mode, stage, number)
    at = file_offset(bank, word(rom, pointer))
    codes = read_codes(rom, at + 2)
    if rom[at + 2 + 2 * len(codes) + 2] != 0:
        raise SystemExit(f"{mode} {stage}-{number:02}: the caption has a second line")
    return pointer, at, rom[at], rom[at + 1], codes


def glyph_cell(rom, profile, code):
    """The glyph's top left pixel in the font picture."""
    at = word(rom, profile["positions"] + 2 * code)
    return at % 0x100 // 16 * 8, at // 0x100 * 8 + at % 16 // 2


def font_byte(profile, x, y):
    return profile["font"] + y // 8 * 0x100 + x // 8 * 16 + y % 8 * 2


def read_glyph(rom, profile, code):
    left, top = glyph_cell(rom, profile, code)
    return ["".join("#" if rom[font_byte(profile, x, y)] >> 7 - x % 8 & 1 else "."
                    for x in range(left, left + rom[profile["widths"] + code])) for y in range(top, top + 10)]


def add_glyphs(rom, profile, say):
    """Draw the new glyphs in the font's unused last cells."""
    for code in (*NARROW_CODES, *PAIR_CODES):
        letters = [NARROW_LETTERS[c].split("|") if code in NARROW_CODES
                   else read_glyph(rom, profile, CAPTION_CODES[c]) for c in GLYPHS[code]]
        rows = [".".join(row) for row in zip(*letters)]
        if rom[profile["widths"] + code]:
            raise SystemExit(f"glyph {code:#04x} is already in use")
        rom[profile["widths"] + code] = len(rows[0])
        left, top = glyph_cell(rom, profile, code)
        for y, row in enumerate(rows, top):
            for x, dot in enumerate(row, left):
                if dot == "#":
                    at = font_byte(profile, x, y)
                    rom[at] |= 0x80 >> x % 8
                    rom[at + 1] |= 0x80 >> x % 8
    rom[profile["widths"] + THIN_SPACE] = 1
    say(f"{len(NARROW_CODES) + len(PAIR_CODES) + 1} glyphs")


def patch_captions(rom, profile, say):
    """The new captions need more room than the old ones leave, so every caption of a bank moves
    and the gaps between them close up."""
    tails = {bank: Bank(rom, bank) for bank, _, _ in profile["captions"].values()}
    for mode, stage, number in caption_keys():
        name = f"{mode} {stage}-{number:02}"
        pointer, at, x, y, codes = read_caption(rom, profile, mode, stage, number)
        fresh = encode(decode(codes), CAPTION_CODES)
        if (mode, stage, number) in text.CAPTIONS:
            old, new = text.CAPTIONS[mode, stage, number]
            if decode(codes) != old:
                raise SystemExit(f"{name}: expected {old!r}, found {decode(codes)!r}")
            fresh = caption_codes(rom, profile, new)
            wide = width(rom, profile, fresh)
            if wide > CAPTION_MAX:
                raise SystemExit(f"{name}: {new!r} is {wide} pixels wide; the box holds {CAPTION_MAX}")
            x = CAPTION_CENTER - (wide + 1) // 2
        data = bytes([x, y]) + pack(fresh) + b"\xFF\xFF\x00"

        def write(address, pointer=pointer):
            rom[pointer:pointer + 2] = address.to_bytes(2, "little")

        tails[profile["captions"][mode][0]].replace(at, 2 + 2 * len(codes) + 3, data, [write])
    for tail in tails.values():
        tail.finish()
    say(f"{len(text.CAPTIONS)} captions")


PHRASE_LETTERS = string.ascii_uppercase + string.ascii_lowercase
PUZZLE_LETTERS = (                  # in the order of their pictures
    "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをんっゃゅょ"
    "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽぁぃぅぇぉ"
    "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲンッャュョ"
    "ガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポァィゥェォ0123456789ー")
# The pictures of the first 52, which the translation replaced with A to Z and a to z.
PUZZLE_PICTURES = """
df01d7c39555659b ff7b7d7d7d7d7fbf c3ffc3bdfdfdfbe7 c7ff83f7efc7b779 df05dec29d5d5dbb b7bb0db5b57777cf
df03ef81f77b7f83 fbf7efdfdfeff7fb fb7b417b7b7b7bb7 ffc3fdfbffffbfc1 efe907f7fb7f7f83 bfbfbfbfbdbdbbc7
fb01e3dbdbe3fbc7 bbbb01bbbbbfbfc1 83efdf01efdfdfe3 bf01bfa1bf7f6f71 df01dfc3bdfdfdc3 ffc33dfdfdfdfbc7
ff01f7efdfdfdfe1 bfbfb3cfbf7f7f81 db0dbfbb6359dbe7 bf617f7f7f7f6fb1 d7d7c3955551649b bf0fa39d312dadb3
ffc3ad6d6d6d6d9b fb417b7b63595ba7 df1bb97b7b7b778f cff7ffebad7575cf ffffdfaf77fbfdff 417b417b63595ba7
f781f781c7b3b5cf 8fefeb8b63695bb7 df0fdbdd9f6d6d93 d7d7c39555556d9b dfdf03df03dfdde3 b7a39535dddbefef
f76355357575ebdf eff7f1f7c7b3b5cf c7fbdfc3bdfdfdc3 f7bbbbbbbbfbf7cf 83f7efc3bdedd5e3 df09d5cb9b5bdbdd
83f7efc3bdfdfdc3 bf0fa39d3d3dbdb3 ef83c9a7d7b7bfc1 efefdfdf8faf6d73 ffffffc7fbfbe7ff ffffd7cb9befefff
ffffa78baba7efff fffff7f3e7d3cfff bab20bb5b57577cf da02ef81f77b7f83
"""


def phrase_pointer(profile, volume, number):
    return profile["phrase_table"] + 2 * ((volume - 1) * 10 + number - 1)


def read_phrase(rom, profile, volume, number):
    at = file_offset(profile["phrase_bank"], word(rom, phrase_pointer(profile, volume, number)))
    return at, decode(read_codes(rom, at))


def puzzle_shares(puzzles, phrase):
    """How many characters each puzzle draws, not counting spaces. Every share starts at a letter,
    because GOT IT! asks for the next character and offers no punctuation."""
    letters = [i for i, c in enumerate(phrase) if c.isalpha()]
    if len(letters) < len(puzzles):
        raise SystemExit(f"{phrase!r} has fewer letters than its {len(puzzles)} puzzles")
    starts = [0] + [letters[n * len(letters) // len(puzzles)] for n in range(1, len(puzzles))] + [len(phrase)]
    return [sum(not c.isspace() for c in phrase[a:b]) for a, b in zip(starts, starts[1:])]


def puzzle_code(profile, table):
    """The code that lets a puzzle be one thing and what it reveals another. table holds a pointer per
    phrase to its pictures, a byte each, and then the shares, four bits each. Returns the code and
    where its two entry points are."""
    def call(routine):              # the game's own way to call a routine in another bank
        low, high = routine.to_bytes(2, "little")
        return bytes((0x3E, low, 0xEA, 0x14, 0xC3,              # ld a, low      ld [$C314], a
                      0x3E, high, 0xEA, 0x15, 0xC3,             # ld a, high     ld [$C315], a
                      0x3E, profile["phrase_bank"], 0xEA, 0x16, 0xC3,
                      0xCD, 0xD3, 0x06))                        # call $06D3

    start = table + 2 * len(text.PHRASES)
    find = bytes((0xFA, 0x31, 0xDF, 0x87, 0x5F, 0x16, 0x00,     # ld a, [phrase]    add a    ld e, a    ld d, 0
                  0x21, *table.to_bytes(2, "little"), 0x19,     # ld hl, table      add hl, de
                  0x2A, 0x66, 0x6F, 0xC9))                      # ld a, [hl+]    ld h, [hl]    ld l, a    ret
    call_find = bytes((0xCD, *start.to_bytes(2, "little")))
    picture = start + len(find)
    picture_code = call_find + bytes((0xFA, 0x28, 0xDF, 0x5F, 0x19,     # ld a, [solved]    ld e, a    add hl, de
                                      0x6E, 0x26, 0x00,         # ld l, [hl]    ld h, 0
                                      0xCB, 0x25, 0xCB, 0x14,   # sla l    rl h    (what the jump replaced)
                                      0xC3, 0x68, 0x47))        # jp $4768
    draw = picture + len(picture_code)
    share = call_find + bytes((0xFA, 0x32, 0xDF, 0x5F, 0x19,    # ld a, [puzzles]    ld e, a    add hl, de
                               0xFA, 0x28, 0xDF, 0xCB, 0x3F,    # ld a, [solved]    srl a
                               0x5F, 0xF5, 0x19, 0xF1, 0x7E,    # ld e, a    push af    add hl, de    pop af    ld a, [hl]
                               0x38, 0x02, 0xCB, 0x37,          # jr c, odd    swap a
                               0xE6, 0x0F, 0x47))               # odd: and $0F    ld b, a
    draw_one = b"\xC5" + call(0x4779) + b"\xC1\x05"             # push bc    draw a letter    pop bc    dec b
    step = (b"\xC5\x21\x2E\xDF\x34" + call(0x4712) + b"\xC1")   # push bc    next letter, past spaces    pop bc
    loop = draw_one + bytes((0x28, len(step) + 2)) + step       # jr z, done
    draw_code = (share + loop + bytes((0x18, -(len(loop) + 2) & 0xFF))      # jr loop
                 + b"\xC3\xF1\x06")                             # done: jp $06F1, the return to the calling bank
    return find + picture_code + draw_code, picture, draw


def patch_phrases(rom, profile, say):
    bank = profile["phrase_bank"]
    pictures = bytes.fromhex(PUZZLE_PICTURES)
    rom[profile["puzzle_pictures"]:profile["puzzle_pictures"] + len(pictures)] = pictures

    tail = Bank(rom, bank)
    size = 2 * len(text.PHRASES) + len(puzzle_code(profile, 0)[0])
    block = tail.reserve(size)
    table = BANK_SIZE + block % BANK_SIZE
    code, picture, draw = puzzle_code(profile, table)
    rom[block + size - len(code):block + size] = code

    for (volume, number), (old, japanese, new) in text.PHRASES.items():
        at, found = read_phrase(rom, profile, volume, number)
        if found != old:
            raise SystemExit(f"phrase {volume}-{number}: expected {old!r}, found {found!r}")
        index = (volume - 1) * 10 + number - 1
        puzzles = [PUZZLE_LETTERS.index(c) for c in japanese]
        if rom[profile["phrase_counts"] + index] != len(puzzles):
            raise SystemExit(f"phrase {volume}-{number}: the game has a different number of puzzles")

        def pointer(offset):
            def write(address):
                rom[offset:offset + 2] = address.to_bytes(2, "little")
            return write

        data = pack(encode(new, PHRASE_CODES)) + b"\xFF\xFF"
        tail.replace(at, 2 * len(old) + 2, data, [pointer(phrase_pointer(profile, volume, number))])
        shares = puzzle_shares(puzzles, new) + [0]
        shares = bytes(high << 4 | low for high, low in zip(shares[::2], shares[1::2]))
        tail.waiting.append((bytes(puzzles) + shares, [pointer(block + 2 * index)]))
    tail.finish()

    at = profile["next_puzzle"]
    if rom[at:at + 4] != b"\xCB\x25\xCB\x14":
        raise SystemExit("the code that picks the next puzzle is not the one the patch changes")
    rom[at:at + 4] = bytes((0xC3, *picture.to_bytes(2, "little"), 0x00))        # jp picture
    low, high = profile["draw_solved"]
    if (rom[low], rom[high]) != (0x79, 0x47):
        raise SystemExit("the code that draws a solved letter is not the one the patch changes")
    rom[low], rom[high] = draw.to_bytes(2, "little")
    if rom[profile["phrase_space"] - 1:profile["phrase_space"] + 1] != b"\xC6\x08":     # add a, 8
        raise SystemExit("the code that spaces the words of a phrase is not the one the patch changes")
    rom[profile["phrase_space"]] = PHRASE_SPACE
    say(f"{len(text.PHRASES)} Quick Picross phrases, {sum(len(p[1]) for p in text.PHRASES.values())} Japanese puzzles")


def config_tiles(picture):
    """Four tiles in color 1 on color 3, right to left as the ROM stores them."""
    rows = picture.split()
    tiles = []
    for x in range(24, -1, -8):
        for row in rows:
            ink = int(row[x:x + 8].replace("#", "1").replace(".", "0"), 2)
            tiles += [0xFF, ink ^ 0xFF]
    return bytes(tiles)


def patch_config(rom, profile, say):
    at = profile["config_word"]
    old, new = config_tiles(CONFIG_OLD), config_tiles(CONFIG_NEW)
    if rom[at:at + len(old)] != old:
        raise SystemExit("the CONFIG screen's text is not the one the patch replaces")
    rom[at:at + len(new)] = new
    say("CONFIG screen: careful -> relaxed")


def shaded_tiles(picture):
    rows = picture.split()
    tiles = []
    for top in (0, 8):
        for left in range(0, 40, 8):
            for row in rows[top:top + 8]:
                colors = [int(c) for c in row[left:left + 8]]
                tiles += [sum((c >> plane & 1) << 7 - x for x, c in enumerate(colors)) for plane in (0, 1)]
    return bytes(tiles)


def patch_quick_screen(rom, profile, say):
    tiles = shaded_tiles(SIGN)
    rom[profile["sign"]:profile["sign"] + len(tiles)] = tiles
    button = shaded_tiles(BUTTON)
    half = len(button) // 2
    for at, tiles in zip(profile["button"], (button[:half], button[half:])):
        rom[at:at + half] = tiles
    say("Quick Picross screen: SOBA sign, heavier GOT IT! lettering")


def patch(rom_bytes, verbose=True):
    md5 = hashlib.md5(rom_bytes).hexdigest()
    if md5 not in ROM_PROFILES:
        raise SystemExit(f"unrecognized ROM (md5 {md5}); this patch only knows "
                         + ", ".join(p["name"] for p in ROM_PROFILES.values()))
    profile = ROM_PROFILES[md5]
    say = print if verbose else (lambda *a, **k: None)
    say(f"ROM: {profile['name']}")
    rom = bytearray(rom_bytes)
    patch_messages(rom, profile, say)
    add_glyphs(rom, profile, say)
    patch_captions(rom, profile, say)
    patch_phrases(rom, profile, say)
    patch_config(rom, profile, say)
    patch_quick_screen(rom, profile, say)
    if rom[OFF_HDR_SUM] != header_checksum(rom):
        raise SystemExit("the header checksum no longer matches; the patch must not touch the header")
    g = global_checksum(rom)
    rom[OFF_GLOBAL_SUM], rom[OFF_GLOBAL_SUM + 1] = g >> 8, g & 0xFF
    say(f"header checksum {rom[OFF_HDR_SUM]:#04x} (unchanged), global checksum {g:#06x}")
    return bytes(rom)


def make_patch(original, patched):
    """An IPS that always writes the global checksum, the only thing the known copies differ in."""
    base = bytearray(original)
    for i in (OFF_GLOBAL_SUM, OFF_GLOBAL_SUM + 1):
        base[i] = patched[i] ^ 0xFF
    return make_ips(bytes(base), patched)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("rom", help="Picross 2 with Zed's English translation v1.0 applied")
    ap.add_argument("-o", "--output", help="patched ROM to write")
    ap.add_argument("--ips", help="IPS patch to write")
    args = ap.parse_args()
    original = pathlib.Path(args.rom).read_bytes()
    patched = patch(original)
    if args.output:
        pathlib.Path(args.output).write_bytes(patched)
        print(f"wrote {args.output}  (md5 {hashlib.md5(patched).hexdigest()})")
    if args.ips:
        ips = make_patch(original, patched)
        pathlib.Path(args.ips).write_bytes(ips)
        print(f"wrote {args.ips}  ({len(ips)} bytes)")


if __name__ == "__main__":
    main()
