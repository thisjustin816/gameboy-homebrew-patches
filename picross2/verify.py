#!/usr/bin/env python3
"""Check the Picross 2 text fixes in PyBoy.

usage: verify.py TRANSLATED.gb PATCHED.gb [screenshot folder]

TRANSLATED is the ROM with Zed's translation v1.0. Needs `pip install pyboy pillow`.
"""
import hashlib
import io
import pathlib
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "common"))
import patch as P
import text
from ips import apply_ips
from PIL import Image
from pyboy import PyBoy

PROFILE = P.TRANSLATION
STATE, STEP = 0xCDC5, 0xCDC6                # the screen the game is on, and its step
TUTORIAL, ROOM, WARIO_RULES, CONFIG, QUICK, CLEAR = 3, 7, 8, 9, 11, 15
CURSOR_X, CURSOR_Y = 0xCDCB, 0xCDCC
BOARD, LEFT = 0xCE2F, 0xD531                # 16 bytes a row: bit 0 solution, bit 1 chiseled; cells left
SIZE = 0xD52F
DRAW_GLYPH = 0x26B2                         # draws the caption glyph in DE at x B, line C
READ_CAPTION = 0x262B
CLEAR_LIST = (0x1B, 0x41FF)                 # picks the next message of clear sequence [$DF61]
CLEAR_SEQUENCES = 20
PICK_PHRASE = (0x08, 0x4A30)                # E holds the phrase, D the volume
ROOM_CHECK = (0x08, 0x55B9)                 # A: Mario is at a puzzle; [$DF5A]: 1 or 2 announces an extra one
VOLUME_NODES = (3, 7, 11)                   # where the three volumes sit on the stage map
FRAME_X, FRAME_ROWS = 148, range(100, 141)   # the right edge of the reveal box
PHRASE_FRAME, PHRASE_ROWS = range(148, 151), range(117, 140)     # and of the Quick Picross box
SIGN_BOX = (112, 0, 152, 16)
BUTTON_BOX = (112, 56, 149, 72)
failures = 0


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}{': ' + detail if detail else ''}")


class Game:
    def __init__(self, rom):
        self.dir = tempfile.TemporaryDirectory()
        path = pathlib.Path(self.dir.name) / "game.gb"
        path.write_bytes(rom)
        self.p = PyBoy(str(path), window="null", cgb=False, sound_emulated=False, no_input=True)
        self.p.set_emulation_speed(0)
        self.m = self.p.memory
        self.wait(480)
        self.press("start", 200)

    def wait(self, frames):
        self.p.tick(frames, True, False)

    def press(self, key, frames, hold=6):
        self.p.button(key, hold)
        self.wait(frames)

    def screen(self, box=(0, 0, 160, 144)):
        return self.p.screen.image.convert("L").crop(box)

    def enter(self, state, frames=300):
        self.m[STATE], self.m[STEP] = state, 0
        self.wait(frames)

    def solve(self, stop_before_last=False):
        """Chisel the open board with the D-pad and A."""
        size = self.m[SIZE]
        cells = [(y, x if y % 2 == 0 else size - 1 - x) for y in range(size) for x in range(size)]
        for y, x in cells * 2:      # the second pass is for a press the game missed
            at = BOARD + 16 * y + x
            if self.m[at] & 3 != 1:
                continue
            for axis, to, less, more in ((CURSOR_Y, y, "up", "down"), (CURSOR_X, x, "left", "right")):
                for _ in range(60):
                    if self.m[axis] == to:
                        break
                    self.press(less if self.m[axis] > to else more, 16, 4)
            if stop_before_last and self.m[LEFT] == 1:
                return
            for _ in range(5):
                if self.m[at] & 2 or not self.m[LEFT]:
                    break
                self.press("a", 16, 4)
            if not self.m[LEFT]:
                return

    def close(self):
        self.p.stop(save=False)


def glyph_masks(rom, codes, gap=2):
    """A line of text as the set of its lit pixels, from the ROM's font and widths. Messages leave
    two blank columns between glyphs, captions and phrases one."""
    lit, x = set(), 0
    for c in codes:
        at = P.word(rom, 0x3534 + 2 * c)
        x0, y0 = at % 0x100 // 16 * 8, at // 0x100 * 8 + at % 16 // 2
        for dy in range(10):
            for dx in range(rom[PROFILE["widths"] + c]):
                px, py = x0 + dx, y0 + dy
                t = 0x5C000 + py // 8 * 0x100 + px // 8 * 16 + py % 8 * 2
                if (rom[t] | rom[t + 1]) >> (7 - px % 8) & 1:
                    lit.add((x + dx, dy))
        x += rom[PROFILE["widths"] + c] + gap
    return lit


def shown_at(image, lit, ink, top=0):
    """Where a line of text is on the screen, or None."""
    pixels = image.load()
    here = {(x, y) for y in range(image.height) for x in range(image.width) if ink(pixels[x, y])}
    if not lit:
        return 0, 0
    fx, fy = min(lit, key=lambda p: (p[1], p[0]))
    right, bottom = max(a for a, _ in lit), max(b for _, b in lit)
    dark = {(a, b) for a in range(right + 1) for b in range(bottom + 1)} - lit
    for x, y in sorted(here, key=lambda p: (p[1], p[0])):
        if y >= top and all((x - fx + a, y - fy + b) in here for a, b in lit) \
                and not any((x - fx + a, y - fy + b) in here for a, b in dark):
            return x - fx, y - fy
    return None


def white(v):
    return v > 200


def message_seen(rom, frames, codes):
    """True when one captured frame shows every line of a message, in order."""
    lines = [[]]
    for code in codes:
        if code == P.LINE:
            lines.append([])
        else:
            lines[-1].append(code)
    lines = [glyph_masks(rom, line) for line in lines if set(line) - {P.SPACE}]
    for image in frames:
        top = 0
        for lit in lines:
            at = shown_at(image, lit, white, top)
            if at is None:
                break
            top = at[1] + 8
        else:
            return True
    return False


def watch(game, state, presses, box, every=20, between=140):
    """Distinct pictures of a text box while A pages through it."""
    frames = []
    for _ in range(presses):
        for _ in range(between // every):
            game.wait(every)
            image = game.screen(box)
            if not frames or image.tobytes() != frames[-1].tobytes():
                frames.append(image)
        if game.m[STATE] != state:
            break
        game.press("a", 2, 2)
    return frames


def tutorial_frames(rom):
    game = Game(rom)
    game.enter(TUTORIAL, 60)
    frames = watch(game, TUTORIAL, 60, (0, 88, 160, 144))
    game.close()
    return frames


def rules_frames(rom):
    game = Game(rom)
    game.enter(WARIO_RULES)
    frames = watch(game, WARIO_RULES, 14, (8, 16, 152, 96))
    game.close()
    return frames


def room_frames(rom):
    """The two announcements of an extra puzzle, in the room where Mario picks puzzles."""
    frames = []
    for n in (1, 2):
        game = Game(rom)
        game.enter(ROOM)
        waiting = [n]

        def announce(_):
            if waiting:
                game.m[0xDF5A], game.m[0xD6CE] = waiting.pop(), 0
                game.p.register_file.A = 1

        game.p.hook_register(*ROOM_CHECK, announce, None)
        frames += watch(game, ROOM, 6, (0, 0, 160, 28))
        game.close()
    return frames


def clear_frames(rom):
    frames = []
    for n in range(CLEAR_SEQUENCES):
        game = Game(rom)
        game.p.hook_register(*CLEAR_LIST, lambda n: game.m.__setitem__(0xDF61, n), n)
        game.enter(CLEAR, 100)
        frames += watch(game, CLEAR, 10, (8, 16, 152, 96))
        game.close()
    return frames


def phrase_screen(rom, volume, number):
    """Solve every puzzle of one Quick Picross phrase; returns the phrase box."""
    game = Game(rom)
    game.p.hook_register(*PICK_PHRASE, lambda _: setattr(game.p.register_file, "E", number - 1), None)
    game.m[0xD6CD] = VOLUME_NODES[volume - 1]
    game.enter(QUICK)
    puzzles = rom[PROFILE["phrase_counts"] + (volume - 1) * 10 + number - 1]
    for _ in range(puzzles):
        for _ in range(60):
            if game.m[LEFT]:
                break
            game.wait(10)
        game.wait(20)
        game.solve()
        game.wait(60)
    game.wait(300)
    image = game.screen()
    game.close()
    return image


def inside_frame(image):
    """Whether the right edge of the phrase box looks the same all the way down."""
    return len({tuple(image.getpixel((x, y)) for x in PHRASE_FRAME) for y in PHRASE_ROWS}) == 1


def caption_screens(rom, keys):
    """Solve Easy Picross 1 up to its last box, then finish it once per caption with that caption chosen.

    The reveal screen is the same code for every stage. Only the stage's number is changed, at the
    routine that looks the caption up, so the pointer, position and glyphs come from the ROM."""
    game = Game(rom)
    game.press("down", 100)
    game.press("a", 250)
    game.press("a", 300)
    game.press("right", 30)
    game.press("a", 200)
    if game.m[SIZE] != 15:
        raise SystemExit("did not reach an Easy Picross board")
    game.solve(stop_before_last=True)
    game.wait(30)
    point = io.BytesIO()
    game.p.save_state(point)
    chosen, drawn, screens = {}, [], {}

    def choose(_):
        mode, stage, number = chosen["key"]
        index = (stage - 1) * 10 + number - 1
        game.m[0xD6B0] = mode != "easy"
        game.m[0xD6A4] = mode == "wario"
        if mode != "easy":
            index = index * 4 + 3
        game.m[0xD6AD], game.m[0xD6AE] = index & 0xFF, index >> 8

    game.p.hook_register(0, READ_CAPTION, choose, None)
    game.p.hook_register(0, DRAW_GLYPH, lambda _: drawn.append(
        game.p.register_file.D << 8 | game.p.register_file.E), None)
    for key in keys:
        point.seek(0)
        game.p.load_state(point)
        chosen["key"] = key
        drawn.clear()
        game.press("a", 14, 4)
        game.wait(700)
        screens[key] = list(drawn), game.screen()
    game.close()
    return screens


def main():
    stock = pathlib.Path(sys.argv[1]).read_bytes()
    patched = pathlib.Path(sys.argv[2]).read_bytes()
    out = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else None
    if out:
        out.mkdir(parents=True, exist_ok=True)

    def save(name, images, columns=6):
        if out and images:
            w, h = (max(i.size[k] for i in images) + 4 for k in (0, 1))
            sheet = Image.new("L", (columns * w, -(-len(images) // columns) * h), 128)
            for i, image in enumerate(images):
                sheet.paste(image, (i % columns * w, i // columns * h))
            sheet.save(out / f"{name}.png")

    check("the patched ROM is what patch.py builds", P.patch(stock, verbose=False) == patched)
    ips = (HERE / P.IPS_NAME).read_bytes()
    check("the committed IPS turns the translation into it", apply_ips(stock, ips) == patched,
          hashlib.md5(patched).hexdigest())
    # The two known copies of the translation differ only in the global checksum.
    others = bytearray(stock)
    others[0x14E:0x150] = b"\0\0"
    check("and gives the same ROM whatever the global checksum was", apply_ips(bytes(others), ips) == patched)

    groups = {"tutorial": (tutorial_frames, range(0x6DE5, 0x7340)),
              "rules": (rules_frames, range(0x7646, 0x7836)),
              "room": (room_frames, range(0x7836, 0x789E)),
              "clear": (clear_frames, range(0x789E, 0x7E90))}
    # Each emulator run is independent, so they share the processor's cores.
    pool = ProcessPoolExecutor()
    runs = {(name, kind): pool.submit(run, rom) for name, (run, _) in groups.items()
            for kind, rom in (("before", stock), ("after", patched))}
    phrase_runs = {key: pool.submit(phrase_screen, patched, *key) for key in text.PHRASES}
    keys = list(text.CAPTIONS)
    caption_runs = [pool.submit(caption_screens, patched, keys[i::3]) for i in range(3)]

    for name, (_, addresses) in groups.items():
        before, after = runs[name, "before"].result(), runs[name, "after"].result()
        save(f"{name}-before", before)
        save(f"{name}-after", after)
        for address, (_, new) in text.MESSAGES.items():
            if address in addresses:
                old = P.read_codes(stock, P.file_offset(PROFILE["message_bank"], address))
                codes = P.encode(new, P.MESSAGE_CODES)
                seen = (message_seen(stock, before, old), message_seen(patched, after, codes),
                        not message_seen(patched, before, codes))
                check(f"{name} {new.split(chr(10))[-1].strip()!r}", all(seen), "" if all(seen) else str(seen))
        if name == "clear":
            new = P.read_codes(stock, P.file_offset(PROFILE["message_bank"], text.NEXT_STAGE[0]))
            check("the last message keeps its first letter",
                  not message_seen(stock, before, new) and message_seen(stock, before, new[1:])
                  and message_seen(patched, after, new))

    phrases = []
    for (volume, number), (_, _, new) in text.PHRASES.items():
        image = phrase_runs[volume, number].result()
        phrases.append(image)
        check(f"Quick Picross {volume}-{number}, every puzzle solved",
              all(shown_at(image.crop((0, 112, 160, 144)), glyph_masks(patched, P.encode(word, P.PHRASE_CODES), 1), white)
                  for word in new.split()), repr(new))
        check(f"Quick Picross {volume}-{number} stays inside the frame", inside_frame(image))
    save("phrases", phrases)
    shades = (153, 255, 85, 0)
    pixels = [phrases[0].crop(SIGN_BOX).getpixel((x, y)) for y in range(16) for x in range(40)]
    check("the Quick Picross screen shows the SOBA sign",
          pixels == [shades[int(c)] for c in "".join(P.SIGN.split())])
    shades = (153, 153, 85, 0)
    pixels = [phrases[0].crop(BUTTON_BOX).getpixel((x, y)) for y in range(16) for x in range(37)]
    check("and the heavier GOT IT! button", pixels == [shades[int(c)] for row in P.BUTTON.split() for c in row[:37]])
    lines = [P.read_phrase(patched, PROFILE, v, n)[1] for v in (1, 2, 3) for n in range(1, 11)]
    old_lines = [P.read_phrase(stock, PROFILE, v, n)[1] for v in (1, 2, 3) for n in range(1, 11)]
    check("the 30 phrases are all different", len(set(lines)) == 30 and len(set(old_lines)) == 25,
          f"{len(set(old_lines))} before")

    screens = {}
    for done in caption_runs:
        screens |= done.result()
    pool.shutdown()
    save("captions", [screens[key][1] for key in keys])
    for key, (_, new) in text.CAPTIONS.items():
        drawn, _ = screens[key]
        check(f"caption {key[0]} {key[1]}-{key[2]:02}", drawn == P.caption_codes(patched, PROFILE, new), P.decode(drawn))
        frame = [screens[key][1].getpixel((FRAME_X, y)) for y in FRAME_ROWS]
        check(f"caption {key[0]} {key[1]}-{key[2]:02} stays inside the frame", set(frame) == {0})

    def caption(rom, key):
        _, _, x, y, codes = P.read_caption(rom, PROFILE, *key)
        return x, y, P.decode(codes)

    same = sum(caption(stock, key) == caption(patched, key) for key in P.caption_keys() if key not in text.CAPTIONS)
    check("every other caption is unchanged", same == 210 - len(text.CAPTIONS), str(same))

    pictures = {}
    for name, rom in (("before", stock), ("after", patched)):
        game = Game(rom)
        game.enter(CONFIG)
        on = game.screen()
        game.press("down", 60)
        pictures[name] = on, game.screen()
        game.close()
    save("config", [i for pair in pictures.values() for i in pair], 2)
    blanked = []
    for pair in pictures.values():
        image = pair[1].copy()
        image.paste(0, (56, 96, 88, 104))
        blanked.append(image)
    check("CONFIG changes only the TIME LIMIT OFF line",
          pictures["before"][0] == pictures["after"][0] and pictures["before"][1] != pictures["after"][1]
          and blanked[0] == blanked[1])

    print(f"{failures} failed" if failures else "all passed")
    sys.exit(bool(failures))


if __name__ == "__main__":
    main()
