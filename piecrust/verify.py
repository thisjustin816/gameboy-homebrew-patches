"""Check all clue classes and play Grid 06 from the title screen."""
from io import BytesIO

import patch
from nonograms import emulator, moves, play, runs, solutions, verify_inputs


def check_table(rom):
    classes = {}
    for i in range(1024):
        clue = runs(tuple(int(bit) for bit in f"{i:010b}"))
        value = rom[0x7C00 + (1023-i)]
        if classes.setdefault(clue, value) != value:
            raise ValueError("Split clue class")
    if len(set(classes.values())) != len(classes):
        raise ValueError("Different clues share a class")


def check_game(data, target, alternate, patched):
    p = emulator(data)
    try:
        play(p, "500 s 370 d 10 d 10 d 10 d 10 d 10 a 245")
        if p.memory[0xC161] != 5:
            raise RuntimeError("Did not enter Grid 06")
        start = BytesIO()
        p.save_state(start)
        short = [list(row) for row in alternate]
        short[1][1] = 0
        wrong = [row[:] for row in short]
        wrong[0][0] = 1
        for board, expected in [(short, False), (wrong, False), (alternate, patched), (target, True)]:
            start.seek(0)
            p.load_state(start)
            play(p, moves(board) + " 220")
            filled = [v == 2 for v in p.memory[0xC0F8:0xC15C]]
            if filled != [bit for row in board for bit in row]:
                raise RuntimeError("Grid 06 input did not match the test board")
            if (p.memory[0xC165] == 0) != expected:
                raise RuntimeError("Grid 06 completion mismatch")
            if expected:
                play(p, "a 245")
                if p.memory[0xC16C] != 1:
                    raise RuntimeError("Missing Grid 06 completion mark")
    finally:
        p.stop(save=False)


if __name__ == "__main__":
    stock, rom = verify_inputs(patch)
    check_table(rom)
    boards = [[tuple(stock[k:k+10]) for k in range(j, j+100, 10)]
              for j in range(0x489D, 0x600D, 100)]
    counts = [sum(1 for _ in solutions(board)) for board in boards]
    if (len(counts), sum(counts), sum(n > 1 for n in counts)) != (60, 4722, 14):
        raise ValueError("Unexpected solution counts")
    target = boards[5]
    alternate, = (board for board in solutions(target) if board != target)
    check_game(stock, target, alternate, False)
    check_game(rom, target, alternate, True)
    print("60 grids, 4722 fills, 14 ambiguous. Grid 06 controls passed.")
