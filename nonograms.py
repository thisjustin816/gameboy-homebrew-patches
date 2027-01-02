"""Shared nonogram solver, patch checks and controller input."""
import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from itertools import groupby, product
from pathlib import Path

from common.checksum import global_checksum
from common.ips import apply_ips
from common.roms import read_rom


def runs(bits):
    return tuple(len(list(group)) for filled, group in groupby(bits) if filled)


@lru_cache(None)
def table(width):
    groups = {}
    for line in product((0, 1), repeat=width):
        groups.setdefault(runs(line), []).append(line)
    return groups


def solutions(rows):
    groups = table(len(rows))
    columns = [groups[runs(c)] for c in zip(*rows)]
    allowed = [groups[runs(row)] for row in rows]

    def visit(i, candidates, path):
        if i == len(rows):
            yield path
            return
        options = [{col[i] for col in column} for column in candidates]
        for row in allowed[i]:
            if all(bit in opts for bit, opts in zip(row, options)):
                # Each remaining column must still match the entire prefix.
                narrowed = [[c for c in column if c[i] == bit]
                            for column, bit in zip(candidates, row)]
                yield from visit(i + 1, narrowed, path + [row])

    yield from visit(0, columns, [])


def build(stock, edits):
    """Keep the tested IPS record order and boundaries, including the checksum last."""
    rom = bytearray(stock)
    ips = bytearray(b"PATCH")

    def replace(offset, expected, data):
        size = len(data)
        if len(expected) != size or rom[offset:offset+size] != expected:
            raise ValueError(f"Unexpected bytes at {offset:#x}")
        rom[offset:offset+size] = data
        ips.extend(offset.to_bytes(3, "big") + size.to_bytes(2, "big") + data)

    for offset, expected, data in edits:
        replace(offset, expected if expected is not None else b"\xff" * len(data), data)
    replace(0x14E, stock[0x14E:0x150], global_checksum(rom).to_bytes(2, "big"))
    return bytes(rom), bytes(ips + b"EOF")


def patch_cli(game):
    parser = argparse.ArgumentParser()
    parser.add_argument("stock")
    parser.add_argument("-o", type=Path, required=True)
    parser.add_argument("--ips", type=Path, required=True)
    args = parser.parse_args()
    stock = read_rom(args.stock, game.MD5)
    rom, ips = build(stock, game.edits(stock))
    if sha256(ips).hexdigest() != game.IPS_SHA or apply_ips(stock, ips) != rom:
        raise ValueError("Unexpected patch output")
    if args.o.exists() or args.ips.exists() or args.o.resolve() == args.ips.resolve():
        parser.error("Choose two distinct new output files")
    for path, data in [(args.o, rom), (args.ips, ips)]:
        with path.open("xb") as f:
            f.write(data)


def verify_inputs(game):
    parser = argparse.ArgumentParser()
    parser.add_argument("stock")
    parser.add_argument("patched")
    args = parser.parse_args()
    stock = read_rom(args.stock, game.MD5)
    rom, ips = build(stock, game.edits(stock))
    if (ips != game.IPS.read_bytes() or sha256(ips).hexdigest() != game.IPS_SHA
            or rom != apply_ips(stock, ips) or rom != Path(args.patched).read_bytes()):
        raise ValueError("Stock, patched ROM, rebuilt and committed IPS disagree")
    return stock, rom


def emulator(data):
    from pyboy import PyBoy
    p = PyBoy(BytesIO(data), window="null")
    p.set_emulation_speed(0)
    return p


def play(p, commands):
    for part in commands.split():
        if part.isdigit():
            p.tick(int(part), False, False)
            continue
        for key in part:
            button = dict(u="up", d="down", l="left", r="right", s="start", t="select").get(key, key)
            p.button(button, 3)
            p.tick(8, False, False)


def moves(rows):
    x = y = 0
    result = ""
    for j, row in enumerate(rows):
        cells = range(len(row))
        for k in (cells if x < len(row)//2 else reversed(cells)):
            if row[k]:
                result += ("r" if k > x else "l") * abs(k-x) + "d" * (j-y) + "a"
                x, y = k, j
    return result
