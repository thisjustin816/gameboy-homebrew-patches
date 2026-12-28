#!/usr/bin/env python3
"""Play the color patch beside the plain patch in SameBoy's core and compare them.

    python3 verify_color.py SAMEBOY PLAIN COLOR [--gray] [--stages 1-20] [--frames 300]
    python3 verify_color.py SAMEBOY PLAIN COLOR --touch

SAMEBOY is a SameBoy 1.0.5 source folder in which `make bootroms` has run. PLAIN and COLOR are the ROMs that patch.py makes without
and with --color. Both run as a Game Boy Color, or as a Game Boy with --gray. --touch gives random objects to
the check for objects that touch, which the color patch rewrites."""
import argparse
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "common")]

import bb2compare                                               # noqa: E402
from sameboy import CART, Machine, Pair, compile_core           # noqa: E402


def stages(text):
    first, _, last = text.partition("-")
    return range(int(first), int(last or first) + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sameboy", type=Path)
    parser.add_argument("plain", type=Path)
    parser.add_argument("color", type=Path)
    parser.add_argument("--gray", action="store_true", help="run both as a Game Boy")
    parser.add_argument("--touch", action="store_true", help="compare the check for objects that touch")
    parser.add_argument("--stages", type=stages, default=range(1, 81))
    parser.add_argument("--frames", type=int, default=300)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        compile_core(args.sameboy, Path(folder))
        for number in args.stages:
            machines = [Machine(path.read_bytes(), bb2compare.save(number), color=not args.gray) for path in (args.plain, args.color)]
            pair = Pair(*machines, [bb2compare.HOOKS + bb2compare.TOUCH] * 2)
            bb2compare.start(pair, number)
            if args.touch:
                print(f"stage {number}: the check for objects that touch gave the same", sorted(bb2compare.touch(pair, number).items()), flush=True)
                pair.close()
                continue
            before, after = bb2compare.play(pair, number, args.frames, args.plain.read_bytes(), not args.gray)
            if len(pair.differences(CART)):
                raise AssertionError(f"stage {number}: the save differs")
            print(f"stage {number}: {args.frames} frames equal; slow frames: {before} before, {after} after", flush=True)
            pair.close()
    print("ALL PASS")


if __name__ == "__main__":
    main()
