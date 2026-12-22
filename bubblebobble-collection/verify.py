#!/usr/bin/env python3
"""Play each game of the collection beside its original in SameBoy's core and compare them.

    python3 verify.py SAMEBOY CLASSIC PART1 PART2 [classic] [part1] [columns] [part2] [saves] [--rounds 1-20] [--frames 300]

SAMEBOY is a SameBoy 1.0.5 source folder in which `make bootroms` has run. Both ROMs of a pair get the same buttons and the same
random numbers. The comparison stops them at the same point of their own code once a frame."""
import argparse
import ctypes
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

import build
import part1
from tools import BANK, HERE

RIGHT, LEFT, UP, DOWN, A, B, SELECT, START = (1 << bit for bit in range(8))
RAM, CART, VRAM, OAM = 1, 2, 3, 7           # GB_direct_access_t
FRAME = 70224
SRAM = 0x2000


def compile_core(sameboy, work):
    flags = ["-std=gnu11", "-D_GNU_SOURCE", "-DGB_INTERNAL", '-DGB_VERSION="1.0.5"', '-DGB_COPYRIGHT_YEAR="2026"', "-O2", "-fPIC", "-w", f"-I{sameboy}"]
    jobs = []
    for source in [HERE / "emulator.c", *sorted((sameboy / "Core").glob("*.c"))]:
        jobs.append(subprocess.Popen(["clang", *flags, "-c", str(source), "-o", str(work / f"{source.stem}.o")]))
    if any(job.wait() for job in jobs):
        sys.exit("SameBoy's core did not compile")
    objects = [str(path) for path in work.glob("*.o")]
    subprocess.run(["clang", "-shared", *objects, "-lm", "-o", str(work / "core.so")], check=True)
    core = ctypes.CDLL(str(work / "core.so"))
    pointer, number, long = ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint64
    for name, result, *arguments in (
            ("open_machine", pointer, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t), ("close_machine", None, pointer),
            ("add_hook", ctypes.c_int, pointer, number), ("hook_hits", number, pointer, ctypes.c_int), ("dots", long, pointer),
            ("restart_div", None, pointer), ("pixels", pointer, pointer), ("run", ctypes.c_int, pointer, ctypes.c_int, number),
            ("press", None, pointer, ctypes.c_int), ("peek", ctypes.c_uint8, pointer, ctypes.c_uint16),
            ("poke", None, pointer, ctypes.c_uint16, ctypes.c_uint8), ("memory", pointer, pointer, ctypes.c_int, pointer), ("take_sound", number, pointer, pointer)):
        function = getattr(core, name)
        function.restype, function.argtypes = result, arguments
    return core


class Machine:
    core = boot = None

    def __init__(self, rom, save=b"", at=0):
        self.handle = self.core.open_machine(rom, len(rom), self.boot, len(self.boot))
        cart = self.memory(CART)
        cart[:] = 0xFF
        cart[at:at + len(save)] = np.frombuffer(save, np.uint8)
        self.core.restart_div(self.handle)

    def __getattr__(self, name):
        function = getattr(self.core, name)
        return lambda *arguments: function(self.handle, *arguments)

    def memory(self, kind):
        """A live view of one of the machine's memories."""
        size = ctypes.c_size_t()
        address = self.core.memory(self.handle, kind, ctypes.byref(size))
        return np.ctypeslib.as_array(ctypes.cast(address, ctypes.POINTER(ctypes.c_uint8)), (size.value,))

    def sound(self):
        out = np.zeros(16384, np.uint32)
        return out[:self.core.take_sound(self.handle, out.ctypes.data)]

    def screen(self):
        return np.ctypeslib.as_array(ctypes.cast(self.core.pixels(self.handle), ctypes.POINTER(ctypes.c_uint32)), (144 * 160,)).copy()

    def hold(self, keys, frames):
        self.press(keys)
        self.run(-1, frames * FRAME)

    def choose(self, game):
        """Start a game from the collection's menu."""
        self.hold(0, 400)
        for _ in range(game):
            self.hold(DOWN, 4)
            self.hold(0, 4)
        self.hold(A, 4)
        self.press(0)


class Pair:
    """A game on its own and in the collection."""

    def __init__(self, original, collection, game, hooks, save=b""):
        self.bank = game * SRAM
        self.own, self.port = self.machines = Machine(original, save), Machine(collection, save, self.bank)
        for machine, offsets in zip(self.machines, hooks):
            for offset in offsets:
                machine.add_hook(offset)
        self.port.choose(game)
        for machine in self.machines:
            machine.restart_div()

    def run(self, hook=0, frames=300):
        return all([machine.run(hook, frames * FRAME) for machine in self.machines])

    def step(self, keys, count=1, hook=0):
        for _ in range(count):
            for machine in self.machines:
                machine.press(keys)
            if not self.run(hook):
                raise AssertionError("one of the games stopped")

    def differences(self, kind, size=None):
        own, port = (machine.memory(kind)[:size] for machine in self.machines)
        return np.nonzero(own != port)[0]

    def save_differs(self):
        port = self.port.memory(CART)
        others = np.delete(port, np.s_[self.bank:self.bank + SRAM])
        return (self.own.memory(CART)[:SRAM] != port[self.bank:self.bank + SRAM]).any() or (others != 0xFF).any()

    def close(self):
        for machine in self.machines:
            machine.close_machine()


def same_attribute(own, port):
    """Sprite attributes agree when they differ only by the color palette that stands for the second object palette."""
    return port == own | 1 and own & 0x11 == 0x10


def sprites(machine):
    """The sprites that can be seen, in the order in which a Game Boy draws them."""
    seen = []
    for y, x, tile, attribute in machine.memory(OAM)[:160].reshape(-1, 4).tolist():
        if 0 < y < 160 and 0 < x < 168:
            seen.append((y, x, tile, attribute & 0xFE if attribute & 0x11 == 0x11 else attribute))
    return sorted(seen, key=lambda sprite: sprite[1])


def buttons(seed):
    """Random play: one choice every 12 frames, with the buttons let go for the last four."""
    choose, keys = random.Random(seed), 0
    while True:
        for frame in range(12):
            if frame == 0:
                keys = choose.choice((LEFT, RIGHT)) if choose.random() < 0.75 else 0
                keys |= A if choose.random() < 0.4 else 0
                keys |= B if choose.random() < 0.5 else 0
                keys |= choose.choice((UP, DOWN)) if choose.random() < 0.1 else 0
            if frame == 8:
                keys &= ~(A | B)
            yield keys


def classic(roms, collection, _, args):
    """Everything must be equal: this is the same code at the same address."""
    for seed in range(2):
        pair = Pair(roms[0], collection, 0, ((0x2E0,), (0x2E0,)))
        pair.run()
        choose, held = random.Random(seed), 0
        for frame in range(args.frames * 20):
            if frame % 16 == 0 and frame < 1500:
                held = choose.choice((START, A))
            elif frame % 16 == 0:
                held = choose.choice((LEFT, RIGHT, 0)) | choose.choice((A, B, 0, A | B)) | (START if choose.random() < 0.02 else 0)
            for machine in pair.machines:
                machine.sound()
            pair.step(held if frame % 16 < 10 else 0)
            for kind in (RAM, VRAM, OAM):
                if len(pair.differences(kind)):
                    raise AssertionError(f"frame {frame}: memory {kind} differs")
            if (pair.own.screen() != pair.port.screen()).any() or not np.array_equal(pair.own.sound(), pair.port.sound()):
                raise AssertionError(f"frame {frame}: picture or sound differs")
        if pair.save_differs():
            raise AssertionError("the save differs")
        print(f"classic, input {seed}: {frame + 1} frames equal", flush=True)
        pair.close()


def part1_ram(pair):
    """Differing addresses, without the game's stack, its saved bank numbers and the sprite attribute bit for color."""
    found = []
    for at in pair.differences(RAM, 0x2000).tolist():
        own, port = (int(machine.memory(RAM)[at]) for machine in pair.machines)
        if 0xC00 <= at < 0xCA0 or at >= 0x1E00 or at in (0xA8, 0xA9):       # sprite list being drawn, stacks, a time stamp
            continue
        if at < 0x200 and at % 4 == 3 and same_attribute(own, port) or port == own | 0x40 and 1 <= own < 0x40:
            continue
        found.append(f"${0xC000 + at:04X}")
    return found


# Round 26 loads two tiles from $FF41 on, so they hold hardware registers: the sprite copy's address and two that a Game Boy lacks.
REGISTER_TILES = {0x705, 0x70C, 0x715}


def start_part1(roms, collection, number):
    """Both games at the start of a round, stopping at the end of the VBlank handler (hook 0) or before it draws columns (hook 1)."""
    offset = part1.BASE * BANK
    save = bytes((0xB0, 0xB1, number - 1, 0, number - 1 ^ 0xA5))
    pair = Pair(roms[1], collection, 1, ((0xCB8, 0xC78), (offset + 0xCB8, offset + 0xC78)), save)
    pair.run()
    for keys, frames in (*((0, 55), (START, 5)) * 11, (0, 55), (DOWN, 5), (0, 30), (START, 5), (0, 490), (A, 4), (0, 150), (START, 5), (0, 150)):
        pair.step(keys, frames)
    if [machine.peek(0xC200) for machine in pair.machines] != [number - 1] * 2:
        raise AssertionError(f"round {number} did not start")
    return pair


def play_part1(roms, collection, _, args):
    for number in args.rounds or range(1, 101):
        pair = start_part1(roms, collection, number)
        for machine in pair.machines:
            machine.sound()
        for frame, keys in zip(range(args.frames), buttons(number)):
            pair.step(keys)
            wrong = part1_ram(pair)
            if frame and set(pair.differences(VRAM, 0x2000).tolist()) - REGISTER_TILES:
                wrong.append("video memory")
            if sprites(pair.own) != sprites(pair.port):
                wrong.append("sprites")
            if not np.array_equal(pair.own.sound(), pair.port.sound()):
                wrong.append("sound")
            if wrong:
                raise AssertionError(f"round {number}, frame {frame}: {wrong[:8]}")
        if pair.save_differs():
            raise AssertionError(f"round {number}: the save differs")
        print(f"part 1, round {number}: {args.frames} frames equal", flush=True)
        pair.close()


def queued_tiles(machine):
    """What Part 1 is about to write to video memory: {address: tile}."""
    queue, at, tiles = machine.memory(RAM)[0x1D00:0x1E00].tolist(), 0, {}
    while queue[at]:
        count, target = queue[at], queue[at + 1] | queue[at + 2] << 8
        for tile in queue[at + 3:at + 3 + count]:
            tiles[target] = tile
            target += 1
        at += 3 + count
    return tiles


def columns(roms, collection, _, args):
    """Item effect 37 makes Part 1 draw a full column of tiles late in VBlank. Every tile must reach video memory."""
    pair = start_part1(roms, collection, 4)
    late = 0
    for frame, keys in zip(range(300), buttons(37)):
        if frame == 60:
            for machine in pair.machines:
                machine.poke(0xC881, 37)
                machine.poke(0xC880, machine.peek(0xC880) | 1)
        pair.step(keys, hook=1)
        tiles, line = queued_tiles(pair.port), pair.port.peek(0xFF44)
        late += len(tiles) == 32 and line not in range(144, 148)
        pair.run()
        video = pair.port.memory(VRAM)
        if any(video[address - 0x8000] != tile for address, tile in tiles.items()) or len(pair.differences(VRAM, 0x2000)):
            raise AssertionError(f"frame {frame}: tiles are missing")
    if not late:
        raise AssertionError("no column was drawn late, so this checked nothing")
    print(f"columns: every tile drawn, with {late} full column{'s' * (late != 1)} drawn late", flush=True)
    pair.close()


def part2_save(number):
    """The saved password of a stage."""
    world, stage = (number - 1) // 20 + 1, (number - 1) % 20 + 1
    left = 0x25 - stage & 0xFF
    password = ((stage >> 3) + world << 2 & 0xFF, world << 3 & 0xFF, stage + (left >> 2) & 0xFF, left)
    return bytes((0xB0, 0xB2, *password, sum(password) & 0xFF ^ 0xA5))


# Times and interrupt state, the main loop's stack, and pointers to routines that moved
PART2_FREE = {0xBCA, 0xBCB, 0x102, 0x111, 0x112, 0x154, *range(0x16A, 0x16D), *range(0x3C2, 0x3EA), *range(0xC00, 0xCA0), *range(0xF00, 0xF80)}


def part2_ram(pair):
    found = []
    for at in pair.differences(RAM, 0xF80).tolist():
        own, port = (int(machine.memory(RAM)[at]) for machine in pair.machines)
        attribute = at % 4 == 3 and at < 0xA0 or 0x301 <= at < 0x329
        if at not in PART2_FREE and not (attribute and own & 0xF8 == port & 0xF8):      # the low bits are the color palette
            found.append(f"${0xC000 + at:04X}")
    return found


def part2_colors(machine):
    """Part 2 keeps a palette for each background tile. Every cell of its two maps must have its tile's palette."""
    work, video = machine.memory(RAM), machine.memory(VRAM)
    for start, stop, table in ((0x1800, 0x1C00, 0x2100), (0x1C00, 0x1C14, 0x2300), (0x1C20, 0x1C34, 0x2300)):
        if (work[table + video[start:stop].astype(int)] != video[start + 0x2000:stop + 0x2000]).any():
            return False
    return True


def play_part2(roms, collection, names, args):
    """Compare at the end of each frame's game logic (hook 1), which is where a slow frame ends too."""
    def state():
        return pair.own.peek(0xC103) | pair.own.peek(0xC104) << 8

    title, playing = 0x387F, 0x390
    for number in args.rounds or range(1, 81):
        hooks = (0x220, 0x21A), (names["R_0220"], names["R_021A"])
        pair = Pair(roms[2], collection, 2, hooks, part2_save(number))
        pair.run()
        pair.step(0, 200)
        while state() != title:
            pair.step(0)
        pair.step(0, 30)
        for keys, after in ((START, 40), (DOWN, 30), (START, 100), (START, 200), (START, 1)):
            pair.step(keys, 5)
            pair.step(0, after)
        while state() != playing:
            pair.step(0)
        pair.step(0, 2, hook=1)
        for _ in range(4):
            behind = pair.own.peek(0xC109) - pair.port.peek(0xC109) & 0xFF
            if behind:
                pair.machines[behind < 128].run(1, 9 * FRAME)
        slower = faster = 0
        for frame, keys in zip(range(args.frames), buttons(number - 1)):
            before = [machine.hook_hits(0) for machine in pair.machines]
            pair.step(keys, hook=1)
            own, port = (machine.hook_hits(0) - count for machine, count in zip(pair.machines, before))
            faster, slower = faster + (port < own), slower + (port > own)
            for address in range(0xFF8A, 0xFF91):       # the button state, whichever VBlank read it
                pair.port.poke(address, pair.own.peek(address))
            wrong = part2_ram(pair)
            if wrong:
                raise AssertionError(f"stage {number}, frame {frame}: {wrong[:8]}")
        if len(pair.differences(VRAM, 0x2000)) or pair.save_differs():
            raise AssertionError(f"stage {number}: video memory or the save differs")
        if not part2_colors(pair.port):
            raise AssertionError(f"stage {number}: a background tile has another tile's palette")
        print(f"part 2, stage {number}: {args.frames} frames equal; {faster} took a VBlank less, {slower} one more", flush=True)
        pair.close()


def saves(_, collection, __, args):
    """One cartridge, switched off between games: a game may change its own SRAM bank only."""
    cart, choose = b"\xff" * 4 * SRAM, random.Random(5)
    for game in (0, 1, 2, 1, 0, 2):
        machine = Machine(collection, cart)
        machine.choose(game)
        for turn in range(args.frames):
            menu = turn < args.frames // 2
            machine.hold(choose.choice((START, START, A, DOWN) if menu else (LEFT, RIGHT, A, B, START)), 8)
            machine.hold(0, 8)
        after = machine.memory(CART).tobytes()
        changed = [bank for bank in range(4) if after[bank * SRAM:(bank + 1) * SRAM] != cart[bank * SRAM:(bank + 1) * SRAM]]
        if not set(changed) <= {game}:
            raise AssertionError(f"game {game} changed SRAM banks {changed}")
        print(f"saves: game {game} changed SRAM banks {changed}", flush=True)
        cart = after
        machine.close_machine()


CHECKS = {"classic": classic, "part1": play_part1, "columns": columns, "part2": play_part2, "saves": saves}


def rounds(text):
    first, _, last = text.partition("-")
    return range(int(first), int(last or first) + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sameboy", type=Path)
    parser.add_argument("roms", nargs=3)
    parser.add_argument("checks", nargs="*", help="any of " + ", ".join(CHECKS) + "; all by default")
    parser.add_argument("--rounds", type=rounds, help="for part1 and part2")
    parser.add_argument("--frames", type=int, default=300)
    args = parser.parse_args()
    unknown = set(args.checks) - set(CHECKS)
    if unknown:
        parser.error(f"unknown check: {', '.join(unknown)}")
    roms = build.load(args.roms)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        Machine.core = compile_core(args.sameboy.resolve(), work)
        Machine.boot = (args.sameboy / "build/bin/BootROMs/cgb_boot_fast.bin").read_bytes()
        (work / "rom").mkdir()
        collection, names = build.combine(*roms, work / "rom")
        for name in args.checks or CHECKS:
            CHECKS[name](roms, collection, names, args)
    print("ALL PASS")


if __name__ == "__main__":
    main()
