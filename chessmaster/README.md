# The Chessmaster: crash and repetition fixes

A patch for The Chessmaster (Game Boy) that fixes two bugs that crash or freeze
the game while the computer is thinking, and makes the threefold repetition
draw follow FIDE's rule. The crashes show up in long searches, such as the
Infinite level with Force Move. The stock game announces repetition draws in
positions that were not repeated, and then ends the game.

- Game: The Chessmaster (USA) (Rev 1), 64 KB, MBC1
- Stock md5: `6b6d4a25d3c1e2890b22271c44e62dbf`
- Stock sha256: `0a44d1f127436d73fc2f64201da0e0fd40793a414e533bba0a08e02dfb51cb10`

| Patch | What it does | ROM md5 after patching |
|---|---|---|
| `Chessmaster-fixes.ips` | Fixes the thinking clock that writes over the computer's search, and the root move order that sends the search into an illegal line. Announces a repetition draw only for a position repeated under FIDE's rule. The ROM stays 64 KB, and the header is unchanged apart from the global checksum. | `66fe56617d5a469c3ebd453c6810a0cc` |

Versions:

- v1.1: the repetition rule.
- v1.0: the two crash fixes.

## The bugs

**The thinking clock.** While the computer thinks after your move, the game
counts its thinking time twice a second, in the VBlank interrupt. The code adds
the side to move to the clock's address through a register pair and sets only
half of it. The other half, B, is whatever the interrupted search left there.
The search uses B as scratch for a few instructions at a time, and a tick that
lands then adds one to a byte 256 times B past the clock, in the middle of the
search's stored lines and scores. Most of those stray writes go unnoticed, some
change the move the computer plays, and some make it play a line it can't play:
it moves a piece that isn't there, its piece lists fill with squares, and the
game runs off into data. The screen fills with garbage, or the game locks up.

**The root move order.** The search keeps its root moves in a list, best first,
and stores the line it expects after each one. When a root move fails high, the
search makes that move its principal variation and searches it again. If the
second search doesn't beat the raised bound, the list is never reordered, so it
still starts with the previous best move. The next iteration searches the
principal variation first but files what it learns under the list's first
entry, so the old best move gets a line that belongs to another move. When that
move comes up, the search plays the line, and the game crashes the same way.
This one depends only on the position, so the same game crashes every time.

**The repetition rule.** After each move the game shows "GAME IS A DRAW / 3
REPETITION RULE" when the position has now occurred three times, and the game
is over. It compares only where the pieces stand. So it ends games where the
same placement came back with the other side to move, or after a king or rook
had moved and lost its castling rights. FIDE counts those as different
positions. It also misses real repetitions: it never counts the starting
position or the position right after a pawn move, it treats the two knights of
a side as different pieces, and it can announce a draw when a piece is picked
up and put back.

## What the patch changes

| Where | Stock | Patched |
|---|---|---|
| Thinking clock, bank 0 `$26EB` (14 bytes) | `ld a,($D02D)` `and $08` `jr z,+2` `ld a,$02` `ld c,a` `ld hl,$D585` `add hl,bc` | `ld a,($D02D)` `and $08` `jr nz,+0` `rrca` `rrca` `add a,$85` `ld l,a` `ld h,$D5` |
| Each search iteration, bank 2 `$41B7` | `call $41F7`, which loads the principal variation as the first line | `call fix_root_order`, which puts the variation's move first in the root list and then jumps to `$41F7` |
| Repetition scan, bank 0 `$1BDC` and `$246B`-`$24C8` | packs the board and counts matching placements since the last capture or pawn move | the new scan, below |
| Calls to the history clear `$2265` at `$0188`, `$0E04` and `$0FC9`, and to the count reset `$2254` at `$1458` and `$1693` | power-on, a board set up or loaded, New Game, Takeback, a pawn move | the same calls, which also mark the position as the start of the count |
| The count reset, bank 0 `$225A` and `$225D` | clears the stored positions from `$C900` | clears from `$C8FF`, one byte more, which holds the scan's state |
| Header `$014E`-`$014F` | global checksum | repaired |

The new clock code forms the address from A alone, so it reaches only the two
clocks at `$D585` and `$D587`. It takes the same cycles as the stock code on
both branches (60 and 64), so the game's timing is unchanged. It leaves B and
C as they were; the interrupt handler reads neither before it restores them.

`fix_root_order` (78 bytes) finds the root node whose move is the principal
variation's first move and moves it to the front of the list, shifting the
entries before it up one, as the search's own reorder does. When the two
already agree, which is almost always, it changes nothing, and it costs a few
hundred cycles once per iteration. It keeps every register but A and the flags,
which `$41F7` sets itself.

The new repetition scan still stores one position per move since the last
capture or pawn move and counts the stored positions that match. A position
matches an earlier one only when:

- the pieces stand on the same squares, with the two knights of a side counted
  as the same piece;
- the same side is to move;
- no castling right was lost between the two;
- the earlier one could not capture en passant: it does not follow a pawn's
  two-square step with an enemy pawn beside it.

It also counts the position the count starts from: the start of a game, the
position after Takeback, a board set up or loaded, and the position after a
pawn move (with its promotion, if any). A piece picked up and put back is not
a move and is not counted. The fifty-move announcement is unchanged.

The new code sits in bytes the game never runs or reads: the unused RST vectors
`$08` to `$30` (`$000C`-`$0037`), the gap between the interrupt vectors and the
header (`$006A`-`$00FF`), the stock scan's own space, and the end of bank 2 after
its last routine (`$7F9D`-`$7FD4`). The en passant test is in bank 2; the scan
maps that bank for it and then maps back the bank the game had. Its two bytes
of state are the last two of the 32 bytes the stock scan used to pack a
position.

## Applying it

Use any IPS patcher on an unmodified copy of the ROM, and save the result under
a new name. The patch only applies to the stock md5 above.

## Building it

Python 3 only:

```
python3 patch.py "Chessmaster, The (USA) (Rev 1).gb" -o "Chessmaster, The (USA) (Rev 1) [Crash and repetition fix by thisJUSTin816 v1.1].gb" --ips Chessmaster-fixes.ips
```

`patch.py` refuses any ROM whose md5 it doesn't know, checks every byte it
replaces and that the space the new code goes into is unused, and rebuilds the
same IPS. The fixes are in `cmfix.asm`, assembled by
[`common/asm.py`](https://github.com/thisjustin816/gb-patch-tools/blob/main/asm.py).

## How it was tested

`python3 verify.py STOCK PATCHED` (needs `pip install pyboy pillow
python-chess`) plays both ROMs in PyBoy from a cold boot with ordinary button
input. All of it passes.

- **Footprint.** The patched ROM is exactly what `patch.py` builds, and the
  committed IPS turns stock into it when applied by a separate IPS reader. All
  378 bytes that differ from stock are the patch's own code, calls and operands,
  and the global checksum. `patch.py` refuses the patched ROM and a stock ROM with
  one byte changed.
- **Unused bytes.** Filling every range the new code goes into with an invalid
  opcode changes none of 3614 frames of menus, move entry and thinking, nor the
  computer's reply. The control, breaking the VBlank vector, changes them. The
  game copies `$7FC0`-`$7FFF` of the mapped bank to VRAM as tiles; in every check
  that copy ran from bank 1.
- **The thinking clock.** With B forced to 2 at a tick, the stock game adds one
  to `$D787`, and the patched game advances its clock and leaves `$D787` alone.
  With B zero at every tick of 1800 frames of thinking, a build with only the new
  clock block matches stock in every frame's work RAM, so it does the same
  thing in the same cycles.
- **The root move order.** In a recorded 126-ply game, the stock game crashes
  while thinking about the last position on Infinite. The patched game thinks
  for the full 3600 frames, Force Move gives a legal move, and the routine has
  reordered the root list.
- **The repetition rule.** Twelve move sequences, entered in two-player mode,
  check each part of the rule: a knight shuffle back to the start, a repetition
  that starts after a pawn move, placements that come back with the other side
  to move, lost castling rights, a rook triangle, en passant possible and not
  possible, knights that change places, a rook that leaves its corner and comes
  back, play after castling, play after a promotion, and a bishop triangle with
  a knight picked up and put back before every move. python-chess says where
  FIDE's threefold falls. The patched game announces the draw on exactly that
  move in all twelve, and nowhere else. The stock game announces it somewhere
  else in eight of the first eleven, and on a put-back in the last.
- **Normal play.** The Settings menu shows the same levels, a timed level
  answers four moves the same as stock, and two-player entry, handing a side to
  the computer and Force Move on Infinite all work.

The v1.0 patch was also played against another engine in a match harness on
Infinite, with Force Move after 3600 frames a move. Three games that crashed or
froze on the stock ROM (two from the clock, one from the root order) complete
on the patched ROM, with the same moves as a stock run with the clock fixed
from outside. A 16-game match completed every game, with the same moves as
that run. Over its 834 computer moves, B was nonzero at 113 ticks, and every
tick of the patched clock wrote to one of the two clocks.

The v1.1 patch was played against the same engine in the same harness: 32
fresh games, 16 with Force Move at 600 frames and 16 at 2700. Every game
completed, with no draw announced by the game and no move it failed to make.
Two games that ended on v1.0 with a repetition announcement FIDE rejects go on
past it on v1.1: one replays move for move and ends in a real threefold, and
the other, entered move for move up to that point, ends under the fifty-move
rule.

The emulator is not the cause. SameBoy 1.0.5, started from the same machine
state as PyBoy, runs the same search and crashes on the same frame.

Known limits of the repetition rule:

- An en passant capture that is possible but illegal, because the capturing
  pawn is pinned or the king stays in check, still makes the position count as
  different. FIDE counts it as the same, so the game can announce such a draw
  later than FIDE allows, never earlier.
- Takeback clears the game's move history, so positions from before it are not
  counted again.
- A pawn picked up and put back restarts the count, as in the stock game.

Not tested on a console or flash cart.
