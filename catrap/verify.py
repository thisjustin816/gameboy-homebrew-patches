"""Check the published patch, optionally testing the two supplied ROMs in PyBoy."""
import argparse
import hashlib
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path

import patch

IPS = Path(__file__).with_name("Catrap-autosave.ips")


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def check_assembly():
    """Compare assembled code and hooks with the literal records even without a ROM."""
    diff = IPS.read_bytes()
    check(hashlib.sha256(diff).hexdigest() == patch.IPS_SHA, "Wrong IPS hash")
    records = {}
    i = 5
    while diff[i:i+3] != b"EOF":
        offset = int.from_bytes(diff[i:i+3], "big")
        size = int.from_bytes(diff[i+3:i+5], "big")
        check(size and i + 5 + size <= len(diff) - 3, "Bad IPS record")
        records.update(enumerate(diff[i+5:i+5+size], offset))
        i += 5 + size

    code, symbols = patch.assemble()
    # Only the title block leaves unused room. IPS records can bridge short
    # unchanged gaps, so they do not define the assembled address ranges.
    expected = set()
    for name, (start, end, _) in patch.ROOM.items():
        expected.update(range(start, 0x1769 if name == "title" else end))
    check(code.keys() == expected, "Unexpected assembly coverage")
    for address, old, new, _ in patch.hooks(symbols):
        for j, (before, after) in enumerate(zip(bytes.fromhex(old), new)):
            check(records.get(address+j, before) == after, "Hook mismatch")
    for address, value in code.items():
        # The two unchanged RET bytes at the ends of these routines have no IPS record.
        if address in (0x297, 0x27F7):
            check(value == 0xC9, "Unexpected return instruction")
        else:
            check(records.get(address) == value, f"Assembly mismatch at {address:#x}")
    print("IPS hash, assembly and hooks match.")


class Game:
    def __init__(self, emulator):
        self.p = emulator
        self.m = emulator.memory
        self.tick(300)
        self.press("start", 120)

    def tick(self, frames):
        self.p.tick(frames, False, False)

    def press(self, key, wait=12):
        self.p.button_press(key)
        self.tick(4)
        self.p.button_release(key)
        self.tick(wait)

    def pick(self, index, wait=120):
        for _ in range(index):
            self.press("down")
        self.press("a", wait)

    def save(self):
        return bytes(self.m[0, address] for address in range(0xA000, 0xC000))

    def progress(self):
        return self.m[0xFFA3] + 1, self.m[0xD55B]

    def clear(self):
        # Use the game's built-in shortcut for a round clear.
        self.press("a", 260)
        self.press("start", 60)
        self.p.button_press("start")
        self.tick(4)
        self.p.button_press("select")
        self.tick(4)
        self.p.button_release("select")
        self.p.button_release("start")
        self.tick(10)
        self.press("b", 630)
        check(self.progress() == (2, 1), "Failed to clear round one")

    def editor_input(self):
        self.pick(4)
        self.pick(2)
        self.press("a", 120)
        check(self.m[0xFF9C] == 1, "Editor input not reached")

    def cursor(self, row, col):
        for register, goal, forward, back in ((0xDDA1, row, "down", "up"),
                                              (0xDDA2, col, "right", "left")):
            for _ in range(16):
                if self.m[register] == goal:
                    break
                self.press(forward if self.m[register] < goal else back, 5)
            check(self.m[register] == goal, "Password cursor did not reach its target")

    def submit_zeros(self):
        for _ in range(4):
            self.cursor(0, 0)
            self.press("a", 5)
        check(bytes(self.m[0xD9DB:0xD9DF]) == bytes(4) and self.m[0xD9DF] & 128,
              "Input mismatch")
        self.cursor(2, 10)
        self.press("a", 200)


@contextmanager
def game(data, save=None):
    from pyboy import PyBoy

    ram = BytesIO(save) if save is not None else None
    emulator = PyBoy(BytesIO(data), window="null", sound_emulated=False, ram_file=ram)
    try:
        emulator.set_emulation_speed(0)
        yield Game(emulator)
    finally:
        emulator.stop(save=False)


def check_recovery(data, saved):
    # With zero progress and index 100 the second sum equals the magic
    # byte. Reusing the zero flag here used to loop forever at startup.
    invalid = bytes([0xC7]) + bytes(101) + bytes([100, 0x09, 0xC7])
    ram = bytearray(saved)
    ram[:len(invalid)] = invalid
    with game(data, bytes(ram)) as g:
        check(g.progress() == (2, 1) and g.save() == saved, "Backup recovery failed")

    ram[0x100:0x100 + len(invalid)] = invalid
    with game(data, bytes(ram)) as g:
        check(g.progress() == (1, 0) and g.save() == ram, "Invalid copies loaded")
        # A stuck boot loop also leaves empty progress. Prove the menu works.
        g.clear()
        repaired = g.save()
    with game(data, repaired) as g:
        check(g.progress() == (2, 1), "Could not save after rejecting both copies")


def play(data, patched):
    with game(data) as g:
        g.clear()
        if patched:
            saved = g.save()
        g.editor_input()
        g.press("start", 130)
        g.pick(5, 200)
        check(g.m[0xFF9C] == int(not patched), "Unexpected mode after editor exit")
        g.pick(2)
        g.submit_zeros()
        check(g.progress() == ((1, 0) if patched else (2, 1)), "Campaign password result")
        if patched:
            reset = g.save()

    if patched:
        check_recovery(data, saved)
        for ram, want in ((saved, (2, 1)), (reset, (1, 0))):
            with game(data, ram) as g:
                check(g.progress() == want, "Wrong progress on cold boot")

    with game(data) as g:
        g.clear()
        # A nonempty custom level makes an unintended overwrite observable.
        g.pick(4)
        g.pick(0, 200)
        g.press("a", 120)
        for key in "right a right right a down a b left down a".split():
            g.press(key, 10)
        g.press("select", 120)
        before = bytes(g.m[0xC6A3:0xC748])
        if patched:
            saved = g.save()
        g.pick(2, 200)
        g.press("a", 120)
        g.submit_zeros()
        after = bytes(g.m[0xC6A3:0xC748])
        check((before == after) == patched, "Unexpected editor slot change")
        check(g.progress() == (2, 1), "Editor changed campaign progress")
        if patched:
            check(g.save() == saved, "Editor changed the save")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roms", nargs="*", type=Path)
    args = parser.parse_args()
    if len(args.roms) not in (0, 2):
        parser.error("provide both STOCK.gb and PATCHED.gb, or neither")
    check_assembly()
    if args.roms:
        original, patched_path = args.roms
        rom, diff = patch.build(original)
        check(diff == IPS.read_bytes() and rom == patched_path.read_bytes(), "Rebuild mismatch")
        play(original.read_bytes(), False)
        play(rom, True)
        print("Rebuild, autosave and editor checks passed.")
