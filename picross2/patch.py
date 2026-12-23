#!/usr/bin/env python3
"""Revise the English text of Zed's Picross 2 translation (Game Boy).

  1. Rewrites messages in the tutorial, the Wario's Picross rules and the
     stage-clear screens: typos, punctuation and lines that say something else
     than the Japanese does. text.py lists them.
  2. Points the last stage-clear message at its first letter. The translation
     moved the text by one character and left the pointer behind.
  3. Rewrites the reveal captions that are misspelled or don't match the
     Japanese caption, centered the way the translation centers them.
  4. Replaces the Quick Picross phrases the translation used twice.
  5. Redraws one word of the TIME LIMIT OFF text on the CONFIG screen.
  6. Repairs the global checksum. The header checksum is unchanged.

A new text goes where the old one was when it fits, and otherwise into another
replaced text's place or the free space at the end of the same bank, with its
pointer changed to match. The build
refuses any ROM it has no profile for, and any text whose current wording is
not the one text.py expects.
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

ROM_PROFILES = {
    "6d5ce8847acd4a27190e32207859f467": {
        "name": "Picross 2 (Japan) (SGB Enhanced), English translation v1.0 by Zed",
        "widths": 0x3434,           # one byte per glyph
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
        "phrase_counts": 0x2061C,   # the number of letters in each phrase
        "config_word": 0x76800 + 0x03 * 16,     # tiles $83 to $86, right to left on the screen
    },
}

LINE = 0xFFFE
END = 0xFFFF
SPACE = 0xDF
CAPTION_CENTER = 45                 # the column captions are centered on, in pixels
CAPTION_MAX = 88                    # the caption box
CAPTIONS_PER_STAGE = 10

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
    )
    for i, letters in enumerate(run.split())
} | {SPACE: " ", LINE: "\n"}
CAPTION_CODES = {letters: code for code, letters in GLYPHS.items() if not 0xAB <= code < SPACE}
MESSAGE_CODES = {letters: code for code, letters in GLYPHS.items() if (len(letters) == 2) == (0xAB <= code < SPACE)}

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
    """Glyph codes for a text, pairs first."""
    codes, i = [], 0
    while i < len(letters):
        for n in (2, 1):
            if letters[i:i + n] in glyphs and len(letters[i:i + n]) == n:
                codes.append(glyphs[letters[i:i + n]])
                i += n
                break
        else:
            raise SystemExit(f"no glyph for {letters[i]!r} in {letters!r}")
    return codes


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


def pack(codes):
    return b"".join(c.to_bytes(2, "little") for c in codes)


class Bank:
    """Places the new texts of one bank: over their old ones where they fit, and otherwise in the
    slots other texts left and the blank bytes at the end of the bank."""

    def __init__(self, rom, bank):
        self.rom = rom
        end = start = (bank + 1) * BANK_SIZE
        while rom[start - 1] == 0xFF:
            start -= 1
        start += 2                  # the last text before it may end in this $FFFF
        self.free = [(start, end - start)]
        self.waiting = []

    def replace(self, start, size, data, pointers):
        """pointers: functions that each write a new address to one pointer to this text."""
        self.rom[start:start + size] = b"\xFF" * size
        if len(data) <= size:
            self.rom[start:start + len(data)] = data
        else:
            self.free.append((start, size))
            self.waiting.append((data, pointers))

    def finish(self):
        for data, pointers in sorted(self.waiting, key=lambda w: -len(w[0])):
            fits = [slot for slot in self.free if slot[1] >= len(data)]
            if not fits:
                raise SystemExit(f"no room for {len(data)} more bytes; free: {sorted(n for _, n in self.free)}")
            start, size = slot = min(fits, key=lambda s: s[1])
            self.free.remove(slot)
            self.free.append((start + len(data), size - len(data)))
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
        tail.replace(start, 2 * len(codes) + 2, pack(encode(new, MESSAGE_CODES)) + b"\xFF\xFF", pointers[address])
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


def patch_captions(rom, profile, say):
    tails = {bank: Bank(rom, bank) for bank, _, _ in profile["captions"].values()}
    for (mode, stage, number), (old, new) in text.CAPTIONS.items():
        name = f"{mode} {stage}-{number:02}"
        pointer, at, _, y, codes = read_caption(rom, profile, mode, stage, number)
        if decode(codes) != old:
            raise SystemExit(f"{name}: expected {old!r}, found {decode(codes)!r}")
        fresh = encode(new, CAPTION_CODES)
        wide = width(rom, profile, fresh)
        if wide > CAPTION_MAX:
            raise SystemExit(f"{name}: {new!r} is {wide} pixels wide; the box holds {CAPTION_MAX}")
        data = bytes([CAPTION_CENTER - (wide + 1) // 2, y]) + pack(fresh) + b"\xFF\xFF\x00"

        def write(address, pointer=pointer):
            rom[pointer:pointer + 2] = address.to_bytes(2, "little")

        tails[profile["captions"][mode][0]].replace(at, 2 + 2 * len(codes) + 3, data, [write])
    for tail in tails.values():
        tail.finish()
    say(f"{len(text.CAPTIONS)} captions")


PHRASE_LETTERS = string.ascii_uppercase + string.ascii_lowercase


def phrase_pointer(profile, volume, number):
    return profile["phrase_table"] + 2 * ((volume - 1) * 10 + number - 1)


def read_phrase(rom, profile, volume, number):
    at = file_offset(profile["phrase_bank"], word(rom, phrase_pointer(profile, volume, number)))
    marks = {SPACE: " ", LINE: "\n"}
    return at, "".join(marks[c] if c in marks else PHRASE_LETTERS[c] for c in read_codes(rom, at))


def patch_phrases(rom, profile, say):
    tail = Bank(rom, profile["phrase_bank"])
    marks = {" ": SPACE, "\n": LINE}
    for (volume, number), (old, new) in text.PHRASES.items():
        at, found = read_phrase(rom, profile, volume, number)
        if found != old:
            raise SystemExit(f"phrase {volume}-{number}: expected {old!r}, found {found!r}")
        count = rom[profile["phrase_counts"] + (volume - 1) * 10 + number - 1]
        if sum(map(str.isalpha, new)) != count:
            raise SystemExit(f"phrase {volume}-{number}: {new!r} does not have {count} letters")
        pointer = phrase_pointer(profile, volume, number)
        data = pack([marks[c] if c in marks else PHRASE_LETTERS.index(c) for c in new]) + b"\xFF\xFF"

        def write(address, pointer=pointer):
            rom[pointer:pointer + 2] = address.to_bytes(2, "little")

        tail.replace(at, 2 * len(old) + 2, data, [write])
    tail.finish()
    say(f"{len(text.PHRASES)} Quick Picross phrases")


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
    patch_captions(rom, profile, say)
    patch_phrases(rom, profile, say)
    patch_config(rom, profile, say)
    if rom[OFF_HDR_SUM] != header_checksum(rom):
        raise SystemExit("the header checksum no longer matches; the patch must not touch the header")
    g = global_checksum(rom)
    rom[OFF_GLOBAL_SUM], rom[OFF_GLOBAL_SUM + 1] = g >> 8, g & 0xFF
    say(f"header checksum {rom[OFF_HDR_SUM]:#04x} (unchanged), global checksum {g:#06x}")
    return bytes(rom)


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
        ips = make_ips(original, patched)
        pathlib.Path(args.ips).write_bytes(ips)
        print(f"wrote {args.ips}  ({len(ips)} bytes)")


if __name__ == "__main__":
    main()
