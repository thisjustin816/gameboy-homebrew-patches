"""Play through the first two puzzles on the original and patched games."""
from io import BytesIO

import patch
from nonograms import emulator, moves, play, solutions, verify_inputs


def enter(p, board):
    masks = [sum(v << x for x, v in enumerate(row)) for row in board]
    for _ in range(180):
        if [p.memory[0xCB94 + 2*i] for i in (6, 5, 2, 3, 4)] == masks and p.memory[0xCA55] == 8:
            play(p, "100 t 80")
            return
        play(p, "a 43")
    raise RuntimeError("Puzzle setup not reached")


def submit(p, board, expected):
    play(p, moves(board) + " s 70")
    entered = [p.memory[0xCBB2 - 2*i] for i in range(5)]
    if entered != [sum(v << x for x, v in enumerate(row)) for row in board]:
        raise RuntimeError("Input did not match the test board")
    if p.memory[0xCBA2] != int(expected):
        raise RuntimeError("Unexpected completion result")


def check_game(data, boards, alternate, patched):
    p = emulator(data)
    try:
        play(p, "450 s 160")
        enter(p, boards[0])
        submit(p, boards[0], True)
        play(p, "a 85")
        enter(p, boards[1])
        start = BytesIO()
        p.save_state(start)
        short = [list(row) for row in alternate]
        short[1][1] = 0
        wrong = [row[:] for row in short]
        wrong[0][0] = 1
        for board, expected in [(short, False), (wrong, False), (boards[1], True), (alternate, patched)]:
            start.seek(0)
            p.load_state(start)
            submit(p, board, expected)
        if patched:
            for board in boards[2:]:
                play(p, "a 85")
                enter(p, board)
                submit(p, board, True)
    finally:
        p.stop(save=False)


if __name__ == "__main__":
    stock, rom = verify_inputs(patch)
    boards = list(patch.story_boards(stock))
    if [sum(1 for _ in solutions(board)) for board in boards] != [1, 2, 1, 1]:
        raise ValueError("Unexpected solution counts")
    alternate, = (board for board in solutions(boards[1]) if board != boards[1])
    check_game(stock, boards, alternate, False)
    check_game(rom, boards, alternate, True)
    print("All four puzzles passed, including both solutions to puzzle two.")
