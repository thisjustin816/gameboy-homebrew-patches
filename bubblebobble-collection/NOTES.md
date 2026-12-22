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
| $6B | Part 2's colors |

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

The patched ROM's code for late tile columns ([`bb1tiles.asm`](../bubblebobble/bb1tiles.asm)) starts
the sprite copy itself, so its call goes to the host's sprite copy too.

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
- **Palettes in Part 1.** Writes to the Game Boy palette registers also set the Game Boy Color
  palettes, so fades work. Sprites on the second object palette get attribute bit 0 as well as bit 4.
  That is the only difference `verify.py` allows in sprite attributes.
- **Part 2 writes through a bad pointer** in one place. On an MBC1 nothing happened. An MBC5 would
  switch its save bank, so the write goes to closed SRAM.

## Part 2's colors

`part2_color.py` lists the palettes, and which of them each tile's graphics use. The key is where the
graphics are in the ROM, because the game puts different graphics at one tile number.

The game writes graphics and background maps only in its VBlank handler. `part2_color.asm` runs after
each of those writes. After a graphics copy it notes the new tiles' palettes. After a map write it
gives the same places those palettes. The sprite table builder looks up a palette for each sprite.
The second object palette marks only a boss that was hit, and gives it a palette of its own.

This takes time, so a few cases are cut short: up to 32 tiles are written without waiting for the LCD
when VBlank has just begun, and animated blocks that stay in place are not colored again.

`verify.py` ignores the palette bits in Part 2's sprite attributes.

## The menu

`menu.asm` and `menu_art.py`. The logos, backgrounds and font are read from the three ROMs when the
collection is built. `menu_map.py` holds their addresses and colors, and no game data.

## Measurements

SameBoy 1.0.5, Game Boy Color E, with `verify.py` and longer scripted runs. The
Classic and Part 1 runs used gray builds that run the same code for those games as the ROM with md5
`15e61190b709fcfeca48e03c5bb211cf`. The `columns` check and Part 1's 100 rounds were compared with v1.1
of its patch, and the other Part 1 runs with v1.0:

| Played | Result |
|---|---|
| Classic, 2 runs of 9,000 frames | Memory, picture, sound and save equal in every frame |
| Part 1, 100 rounds, 300 frames each | Memory, sprites, sound and save equal in every frame, and video memory too except in round 26: the game loads two of its tiles from the hardware registers at $FF41, and three of those bytes differ. The game never shows these tiles |
| Part 1, title, options, password, losing, and rounds 1 to 100 cleared in a row | Memory, sprites, sound and save equal. Some unused tiles hold leftovers from the menu until the game loads its own |
| Part 1, the 38 item effects, 600 frames each | Equal, apart from three tiles after effect 37 that v1.0 of the patch loses |
| Part 2, 80 stages, 300 frames each | Memory and video memory equal in every frame. Of 24,000 frames, 52 took a VBlank less than the original and 42 took one more |
| Part 2, title, password, losing, the story scenes, and 12 stages of each world cleared in a row | Memory, sound and save equal. The sound was a VBlank off for a while after losing once, as in the gray build |

The same runs were searched for writes to video memory that the LCD ignored. Part 1 in the collection
lost none. Part 2 fills some tiles past the end of VBlank in one transition between stages, in the
original too. One byte of video memory differed there for 155 frames, and the picture stayed equal.

"Memory" leaves out what has to differ: stacks, saved bank numbers, pointers to routines that moved,
and the palette bit above.
