# How the collection works

Addresses are in the patched ROMs. `bank:address` is a ROM bank and a CPU address.

## The problem

Classic Bubble Bobble is an MBC5 game. The other two are MBC1 games that each expect their own fixed
bank at $0000-$3FFF. An MBC5 always shows ROM bank 0 there, and that bank is Classic's. Classic
leaves $1665-$3DFF of it unused, and the start-up code at $0068-$00FF.

| ROM banks | Holds |
|---|---|
| $00-$3F | Classic, unchanged apart from bank 0's free space, entry point and VBlank vector |
| $40-$47 | Part 1, with a copy of its fixed bank in $40 |
| $58 | Part 1's fixed bank unchanged, because the game reads some of its code as graphics |
| $60-$68 | Part 2, with a copy of its fixed bank in $60 |
| $69 | Part 2's sprite ordering |
| $6A | The menu |

| SRAM bank | Holds the saved password of |
|---|---|
| 0 | Classic |
| 1 | Part 1 |
| 2 | Part 2 |

The VBlank vector jumps to $FFD2, three bytes of HRAM that none of the games uses. The menu writes a
jump to the chosen game's handler there.

## Part 1

`part1.py`. The game runs from bank $40 at $4000. A host in $1665-$1F77 does what needs another
bank: it maps the bank, does the read or makes the call, and maps bank $40 again. `part1.py` follows
the game's code from its entry points to find every call between banks, and patches the places that
read data from a switched bank.

`part1_columns.asm` fixes a fault in the original. The VBlank handler draws up to 32 queued tiles
from $0301. When it starts late in VBlank, a full column runs into the picture, where the LCD ignores
writes to video memory. Item effect 37 causes this and leaves a gap one tile wide in the floor until
the screen has scrolled past. In late frames, the collection does the sprite copy first and then
waits for the LCD before each tile.

## Part 2

`part2.py`, `part2_map.py`. Part 2 often uses most of a frame, so a bank switch for each call would
slow it down. The routines that run most, about 7.5 KB, stay in $1F78-$3DFC. The others run from a
copy at $4000. `part2_map.py` lists which is which. The list came from counting calls between
routines in recorded play and picking the set with the fewest bank switches that fits.

Two pieces of the game are faster than the original, to pay for bank switches and sprite ordering:
the playfield lookup at $2398 and the coordinate loops at 1:$40FE. Both leave the same results in
memory. `BURN` and `EVEN` in `part2.py` even out the remaining difference.

## Game Boy behavior on a Game Boy Color

- **Sprite priority.** A Game Boy draws the sprite with the lowest X on top. A Game Boy Color in
  color mode goes by position in the sprite table. The collection sorts the sprites by X for both
  games before each sprite copy.
- **Palettes.** Writes to the Game Boy palette registers also set the Game Boy Color palettes, so
  fades work. Sprites on the second object palette get attribute bit 0 as well as bit 4. That is the
  only difference `verify.py` allows in sprite attributes.
- **Part 2 writes through a bad pointer** in one place. On an MBC1 nothing happened. An MBC5 would
  switch its save bank, so the write goes to closed SRAM.

## The menu

`menu.asm` and `menu_art.py`. The logos, backgrounds and font are read from the three ROMs when the
collection is built. `menu_map.py` holds their addresses and colors, and no game data.

## Measurements

SameBoy 1.0.5, Game Boy Color E. `verify.py` and longer scripted runs were used on the ROM with md5
`54c33bfe44d8b6a0a0e7d6cc14589100`. The runs of Classic and of Part 2's 80 stages used a build that
differs only in the tile column fix in Part 1's bank $40:

| Played | Result |
|---|---|
| Classic, 2 runs of 9,000 frames | Memory, picture, sound and save equal in every frame |
| Part 1, 100 rounds, 300 frames each | Memory, sprites, sound and save equal in every frame, and video memory too except in round 26: the game loads two of its tiles from the hardware registers at $FF41, and three of those bytes differ. The game never shows these tiles |
| Part 1, title, options, password, losing, and rounds 1 to 100 cleared in a row | Memory, sprites, sound and save equal. Some unused tiles hold leftovers from the menu until the game loads its own |
| Part 1, the 38 item effects, 600 frames each | Equal, apart from three tiles after effect 37 that the original loses and the collection draws |
| Part 2, 80 stages, 600 frames each | Memory equal in every frame. Of 48,000 frames, 254 took a VBlank less than the original and 248 took one more |
| Part 2, title, password, losing, story scenes, and stages 1 to 80 cleared in a row to the ending | Memory, sound and save equal |

The same runs were searched for writes to video memory that the LCD ignored. Part 1 in the collection
lost none. Part 2 fills some tiles past the end of VBlank in one transition between stages, in the
original too. One byte of video memory differed there for 155 frames, and the picture stayed equal.

"Memory" leaves out what has to differ: stacks, saved bank numbers, pointers to routines that moved,
and the palette bit above.
