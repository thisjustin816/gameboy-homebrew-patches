#!/usr/bin/env python3
"""Play the color patch beside the plain patch in SameBoy's core and compare them.

    python3 verify_color.py SAMEBOY PLAIN COLOR [--gray] [--columns] [--rounds 1-20] [--frames 300]

SAMEBOY is a SameBoy 1.0.5 source folder in which `make bootroms` has run. PLAIN and COLOR are the ROMs that patch.py makes without
and with --color. Both run as a Game Boy Color, or as a Game Boy with --gray."""
import argparse
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "common")]

import compare                                                  # noqa: E402
from sameboy import CART, Machine, Pair, compile_core           # noqa: E402


def rounds(text):
    first, _, last = text.partition("-")
    return range(int(first), int(last or first) + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sameboy", type=Path)
    parser.add_argument("plain", type=Path)
    parser.add_argument("color", type=Path)
    parser.add_argument("--gray", action="store_true", help="run both as a Game Boy")
    parser.add_argument("--columns", action="store_true", help="only check the columns that start late")
    parser.add_argument("--rounds", type=rounds, default=range(1, 101))
    parser.add_argument("--frames", type=int, default=300)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        compile_core(args.sameboy, Path(folder))
        tiles = None if args.gray else compare.redrawn(args.plain.read_bytes())
        for number in [4] if args.columns else args.rounds:
            machines = [Machine(path.read_bytes(), compare.save(number), color=not args.gray) for path in (args.plain, args.color)]
            pair = Pair(*machines, (compare.HOOKS, compare.COLOR_HOOKS))
            compare.start(pair, number)
            if args.columns:
                print(f"every tile drawn, {compare.columns(pair, tiles)} full columns that came late in the plain patch")
            else:
                frames = compare.length(number, args.frames)
                waited = compare.play(pair, number, frames, tiles)
                print(f"round {number}: {frames} frames equal; {waited} bubbles waited a frame", flush=True)
            if len(pair.differences(CART)):
                raise AssertionError(f"round {number}: the save differs")
            pair.close()
    print("ALL PASS")


if __name__ == "__main__":
    main()
