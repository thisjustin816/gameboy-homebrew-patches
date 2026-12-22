#!/usr/bin/env python3
"""Play each game of the collection beside its original in SameBoy's core and compare them.

    python3 verify.py SAMEBOY CLASSIC PART1 PART2 [classic] [part1] [columns] [part2] [saves] [--rounds 1-20] [--frames 300]

SAMEBOY is a SameBoy 1.0.5 source folder in which `make bootroms` has run. Both ROMs of a pair get the same buttons and the same
random numbers. The comparison stops them at the same point of their own code once a frame."""
import argparse
import random
import tempfile
from pathlib import Path

import numpy as np

import build
import compare
import part1
from sameboy import DOWN, FRAME, LEFT, OAM, RAM, RIGHT, START, VRAM, A, B, CART, Machine, Pair, buttons, compile_core
from tools import BANK

SRAM = 0x2000


def choose(machine, game):
    """Start a game from the collection's menu."""
    machine.hold(0, 400)
    for _ in range(game):
        machine.hold(DOWN, 4)
        machine.hold(0, 4)
    machine.hold(A, 4)
    machine.press(0)


class Game(Pair):
    """A game on its own and in the collection."""

    def __init__(self, original, collection, game, hooks, save=b""):
        self.bank = game * SRAM
        own, port = Machine(original, save), Machine(collection, save, self.bank)
        choose(port, game)
        super().__init__(own, port, hooks)

    def save_differs(self):
        port = self.port.memory(CART)
        others = np.delete(port, np.s_[self.bank:self.bank + SRAM])
        return (self.own.memory(CART)[:SRAM] != port[self.bank:self.bank + SRAM]).any() or (others != 0xFF).any()


def part1_pair(roms, collection, number):
    """Part 1 and its copy, at the start of a round."""
    offset = part1.BASE * BANK
    pair = Game(roms[1], collection, 1, (compare.HOOKS, [offset + hook for hook in compare.HOOKS]), compare.save(number))
    compare.start(pair, number)
    return pair


def play_part1(roms, collection, _, args):
    for number in args.rounds or range(1, 101):
        pair = part1_pair(roms, collection, number)
        waited = compare.play(pair, number, args.frames)
        if pair.save_differs():
            raise AssertionError(f"round {number}: the save differs")
        print(f"part 1, round {number}: {args.frames} frames equal; {waited} bubbles waited a frame", flush=True)
        pair.close()


def columns(roms, collection, _, args):
    pair = part1_pair(roms, collection, 4)
    print(f"columns: every tile drawn, {compare.columns(pair)} full columns that came late in the original", flush=True)
    pair.close()


def classic(roms, collection, _, args):
    """Everything must be equal: this is the same code at the same address."""
    for seed in range(2):
        pair = Game(roms[0], collection, 0, ((0x2E0,), (0x2E0,)))
        pair.run()
        pick, held = random.Random(seed), 0
        for frame in range(args.frames * 20):
            if frame % 16 == 0 and frame < 1500:
                held = pick.choice((START, A))
            elif frame % 16 == 0:
                held = pick.choice((LEFT, RIGHT, 0)) | pick.choice((A, B, 0, A | B)) | (START if pick.random() < 0.02 else 0)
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
        pair = Game(roms[2], collection, 2, hooks, part2_save(number))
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
            raise AssertionError(f"stage {number}: wrong palettes")
        print(f"part 2, stage {number}: {args.frames} frames equal; {faster} took a VBlank less, {slower} one more", flush=True)
        pair.close()


def saves(_, collection, __, args):
    """One cartridge, switched off between games: a game may change its own SRAM bank only."""
    cart, pick = b"\xff" * 4 * SRAM, random.Random(5)
    for game in (0, 1, 2, 1, 0, 2):
        machine = Machine(collection, cart)
        choose(machine, game)
        for turn in range(args.frames):
            menu = turn < args.frames // 2
            machine.hold(pick.choice((START, START, A, DOWN) if menu else (LEFT, RIGHT, A, B, START)), 8)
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
        compile_core(args.sameboy, work)
        (work / "rom").mkdir()
        collection, names = build.combine(*roms, work / "rom")
        for name in args.checks or CHECKS:
            CHECKS[name](roms, collection, names, args)
    print("ALL PASS")


if __name__ == "__main__":
    main()
