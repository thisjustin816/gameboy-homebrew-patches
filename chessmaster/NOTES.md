# The Chessmaster: notes

What is known about the game's internals, for the crash and repetition fixes
and anyone who works on it next. Addresses are for The Chessmaster (USA) (Rev 1), md5
`6b6d4a25d3c1e2890b22271c44e62dbf`. The search runs in bank 2. Only the VBlank
interrupt is enabled while it thinks, and the timer is off.

## Board and pieces

- `$D100`: the board, 0x88 style, 16 bytes a rank with rank 8 first. The low
  three bits are the piece (pawn, king, knight, rook, bishop, queen from 0),
  bit 4 is White. Columns 8-15 of each rank (`$D108` + square) hold each
  piece's index in its side's piece list.
- `$D0C0` and `$D0D0`: the two piece lists, one square each, `$FF` for a
  captured piece and `$F7` past the end. Making a move from an empty square
  reads index 0 of a list, which is a square, and uses it as a piece type to
  index a six-entry jump table at bank 2 `$6762`. That is how a bad line ends
  up running VRAM or data.
- `$C000`/`$C001`: the cursor sprite's Y and X.

## The search

- `$D014`: the ply being searched, 1 at the root. Nearly every per-ply table
  is indexed with `add hl,bc` and C = ply, so the search relies on B being
  zero. The evaluation keeps a scratch value in B at bank 2 `$6DE3`.
- `$D013`: the iteration depth. `$41A6`-`$41F4` is the iteration loop, and
  `$41F7` loads the principal variation into the first line to search
  (`$D51D` from-squares and `$D527` to-squares, `$D015` moves left).
- `$D703`: the principal variation, a triangular table with rows at the offsets
  in bank 2 `$55A6` and lengths at `$D501` + ply. `$55B0` updates it. At the
  root, the same routine moves the new best root move to the front of the root
  list (`$5612`).
- `$D700` root moves, `$DACC` the root list (node numbers, best first),
  `$D701` the root moves left in this iteration. Each node has a move at
  `$D75F` and `$D7EC` + node and a stored line chained through `$D879` +
  node. `$5675` stores the searched line under the current root node, which
  `$577B` takes from the list.
- `$4968`: a root move that fails high. It sets the principal variation to that
  move alone and searches it again (`inc ($D701)`). Only a re-search that
  beats the raised bound reaches `$55B0` and its reorder. That is the root
  order bug the patch fixes.
- Stored lines are replayed at the root without a legality check
  (`$4C35`-`$4C79`), which turns either bug into a crash.

## The thinking clock

- `$C7DC` is 1 while the computer thinks after a human move (`$1D3B`). The
  VBlank handler then calls `$26DC` every frame, which counts frames in
  `$DB41` and every 30 frames advances one of the two 16-bit clocks at `$D585`
  and `$D587`, chosen by bit 3 of `$D02D`. The stock code forms the address
  with `add hl,bc` and never sets B.
- A turn handed to the computer from the menu, for example after entering a
  position in two-player mode, does not set `$C7DC`, so its clock never runs.
  That is why a crash that came from this bug did not come back when the same
  game was re-entered by hand.
- On Infinite the search does not read the clock (bank 2 `$7230`, which does,
  never runs), so the patched tick changes nothing the search sees.

## The move commit and the repetition scan

- `$C0A0`: the board the game shows and moves on, 64 bytes, a8 first. The low
  three bits are the kind: king 1, queen 2, rook 3, bishop 4, knight 5 or 7, pawn
  6, with bit 3 for White. Each side's two knights start as 5 (b-file) and 7
  (g-file) and keep their codes as they move. The code a promotion to a knight
  gives was not checked. The start position is a table at `$3A37`. The VBlank
  handler uses this board during move entry: changing it on entry to the handler
  and restoring it before `reti` broke move entry. So code outside the handler
  must not change it even for a moment.
- The move being made: piece `$C7B6`, from-square `$C7BB`, to-square `$C7BA`
  (0-63). `$C7AD` is the side to move (1 Black). `$C7CB` is 1 while setting up
  the board, when moves are not counted.
- The move history: `$C7D2` moves, and for move i the piece at `$C200` + i, the
  piece taken at `$C300` + i, from `$C400` + i and to `$C500` + i. `$1A31` adds a
  move before the board changes. `$1D18` hands `$C7D2` - 1 to the search
  (`$D581`), presumably for its en passant captures. `$2265` clears it: at power-on (`$0188`)
  and when a board is set up or loaded (`$0E04`, `$0FC9`).
- `$C7D9`: a bit per castling right lost (a8 1, h8 2, a1 4, h1 8). `$170D` sets
  it for a king or rook move, after the repetition scan has run. Castling sets
  the king's bits itself and resets the count at `$17E5`. Taking a rook on its
  corner sets nothing.
- The move commit (`$1632`-`$16DE`) runs for both players. A capture resets the
  count (`$1676`, or `$191F` for en passant) before the scan; a pawn move resets
  it after (`$1693`). A piece put back, and the promotion choice after a pawn
  reaches the last rank, run the commit again with `$C7BB` = `$C7BA`; `$16AB` then
  takes one off the count. The pawn check runs for a put-back pawn too, so
  putting a pawn back resets the count.
- `$C7B3` counts the moves since the last capture or pawn move. `$2254` clears it
  and the stored positions. At 100 the scan announces the fifty-move draw
  (message `$3E` into `$DF00`, `$C7DE` = 1); a repetition is message `$3F`. Takeback
  runs `$143D`, which calls `$2254` at `$1458` (seen in a trace). New Game probably
  does too, from `$142F` (not traced). Power-on runs neither.
- The stock scan (`$1BDC`, called once from `$1687`) packed the board into
  `$C8E0`, two squares a byte, copied it to `$C900` + 32 * `$C7B3` and counted the
  matching records from index 1. Index 0 was never written.
- By the address arithmetic, the records run past the 50 that `$2254` clears:
  from 56 moves on they land in `$D000`-`$D57F`, the search's work RAM. Stock and
  patched games do the same here. Not tested; uncertain whether it matters.

The patch's scan (`cmfix.asm`) keeps the records and their packing. Its state is
`$C8FE` (`$C7D9` when it last ran) and `$C8FF` (the first record a position may
repeat; `$FF` while record 0 is still to be stored), the last two bytes of the
stock scan's packing buffer, which only the stock scan named. `$2254` clears
`$C8FF` with the records.

- Record 0 is the position the count starts from. After New Game, Takeback, a
  board set up or loaded, or a pawn move, the next real move stores it: the
  position after that move with the moving piece put back. That handles a
  promotion and a Takeback that changes the board after the reset.
- A loss of castling rights shows in `$C7D9` at the next scan, one move late. The
  position it made can't match an earlier one anyway: the king or rook stood on
  its home square in all of them.
- The en passant test reads the history entry before the current move, the way
  the search does, and checks for an enemy pawn on either side of the pawn that
  moved two squares. It doesn't check that the capture is legal.

## Free space

- Bank 0 `$000C`-`$0037`: unused RST vectors. `rst $00` at `$0000` is the game's
  jump-table dispatcher (index in A, table after the call) and ends at `$000B`.
  Nothing runs `rst $08` to `rst $38`. `$0038`-`$003F` stays `$FF`, so a crash that
  runs into `$FF` still loops at `$0038`.
- Bank 0 `$006A`-`$00FF`: the gap before the header. `$0061`-`$0069` are three
  jumps the game uses.
- Bank 2 `$7F9D`-`$7FFF`: after the last routine. `$23AA` copies `$7FC0`-`$7FFF`
  of the mapped bank to VRAM as tiles, from bank 1, where the tiles are.
- `$243E`-`$246A` looks unused but is called, from `$241D`.
- The bank in `$4000`-`$7FFF` is 1 for the menus and 2 for the search. `$C7CF`
  holds it; `$232A` and `$288F` switch, and `$23D2` maps bank 3 (the opening book)
  with interrupts off. No interrupt handler switches banks.

## Testing notes

- The search on Infinite is deterministic for a position and the state the game
  carries, so a crash recurs at the same frame however long the game waits before
  the move that starts it. Crashes from the clock bug depend on exact cycle
  timing and come and go with small changes to the game that led up to them.
- An invalid opcode locks the console. PyBoy 2.8.1's handler for one does not
  advance the clock, so `tick()` never returns: run long PyBoy sessions with
  a timeout.
- A PyBoy hook placed on the operand byte of an instruction replaces that byte
  and breaks the instruction. Hook only instruction starts; with the patch,
  `$26F8` is inside `ld h,$D5`.
- SameBoy 1.0.5 started from a PyBoy state copied into it (work RAM, HRAM,
  VRAM, OAM, I/O, registers and bank, at the start of line 0) runs the same
  search as PyBoy, frame for frame, and crashes on the same frame. Its input
  timing differs, so the two drift apart after a button press.
