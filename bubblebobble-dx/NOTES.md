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
| $6C | Part 1's colors, sprite table and sprite ordering |
| $6D | The title screen's graphics and colors |

| SRAM bank | Holds the saved password of |
|---|---|
| 0 | Classic |
| 1 | Part 1 |
| 2 | Part 2 |

The VBlank vector jumps to $FFD2, three bytes of HRAM that none of the games uses. The menu writes a
jump to the chosen game's handler there.

## Part 1

`part1.py`. The game runs from bank $40 at $4000. A host in $1665-$1ED9 does what needs another
bank: it maps the bank, does the read or makes the call, and maps bank $40 again. `part1.py` follows
the game's code from its entry points to find every call between banks, and patches the places that
read data from a switched bank.

The patched ROM's code for late tile columns ([`bb1tiles.asm`](../bubblebobble/bb1tiles.asm)) starts
the sprite copy itself, so its call goes to the host's sprite copy too.

## Part 2

`part2.py`, `part2_map.py`. Part 2 often uses most of a frame, so a bank switch for each call would
cost too much. The routines that run most, about 7.5 KB, stay in $1F78-$3DFC. The others run from a
copy at $4000. `part2_map.py` lists which is which. The list came from counting calls between
routines in recorded play and picking the set with the fewest bank switches that fits.

The processor runs at double speed. That pays for the bank switches, the colors and the sprite
ordering, and it removes the slowdowns: the original often needs more than one frame for its logic,
and at double speed that fits in one. The game takes its pace from VBlank, so nothing else gets
faster. Two pieces of the game are also faster than the original, with the same results in memory:
the playfield lookup at $2398 and the coordinate loops at 1:$40FE.

## Game Boy behavior on a Game Boy Color

- **Sprite priority.** A Game Boy draws the sprite with the lowest X on top. A Game Boy Color in
  color mode goes by position in the sprite table. The collection sorts the sprites by X for both
  games before each sprite copy.
- **Fades.** In Part 1, writes to the Game Boy palette registers also change the Game Boy Color
  palettes, so fades and flashes work.
- **Part 2 writes through a bad pointer** in one place. On an MBC1 nothing happened. An MBC5 would
  switch its save bank, so the write goes to closed SRAM.

## Part 1's colors

[`bb1color.py`](../bubblebobble/bb1color.py) lists the palettes and what uses them, and
[`bb1color.asm`](../bubblebobble/bb1color.asm) applies them. A sprite's palette goes with its graphics' place in the ROM, and is noted when the game copies them. A background
tile's palette goes with its number. The EXTEND, spirit and ending scenes have tables of their own.

The original's sprites have two shades besides black at most, and holes for eyes and bellies.
[`bb1art.py`](../bubblebobble/bb1art.py) says which color each shade and each hole becomes, and makes a solid
copy of the sprites from the ROM's own. Angry enemies have separate graphics.

Attributes for both background maps are written before the screen goes on, and after each tile queue
in VBlank.

The processor runs at double speed in this game, which makes up for the time that the colors, the
sprite table and the sprite ordering take. The game takes its timing from the LCD, so it plays at the
original's speed. A new screen can load a frame or so faster.

The sixth to eighth object palettes do more than one job. The second object palette of the original
marks angry enemies, which turn pink, the marker on the password screen, and bosses. A boss uses the
palette that the green enemies have in other rounds.

## Part 1's bubbles

The game lists 18 characters and up to 22 bubbles of two sprites each, or 20 and 20 in a boss round.
That is more than the 40 that fit, so the original draws the left half of every bubble in one frame
and the right half in the next. `build` in `bb1color.asm` draws every character, then whole bubbles
while they fit on their lines and in the table. A bubble left out is the first in line for the next
frame. Characters never wait for a bubble. Counting lines exactly takes time, so it is done for up to
10 bubbles in a frame, after a quick count in bands of eight lines.

The empty corners of a boss's rectangle are left out of the table, which leaves room for bubbles.

## Part 2's colors

[`bb2color.py`](../bubblebobble2/bb2color.py) lists the palettes, and which of them each tile's graphics use. The key is where the
graphics are in the ROM, because the game puts different graphics at one tile number.

The game writes graphics and background maps only in its VBlank handler. [`bb2color.asm`](../bubblebobble2/bb2color.asm) runs after
each of those writes. After a graphics copy it notes the new tiles' palettes. After a map write it
gives the same places those palettes. The sprite table builder looks up a palette for each sprite.
The second object palette marks only a boss that was hit, and gives it a palette of its own.

Mighta is a white ghost in the original. Its tiles have a second copy in video memory bank 1, with
Classic's colors: a blue hood and a dark face with white eyes.

This takes time, so a few cases are cut short: up to 32 tiles are written without waiting for the LCD
when VBlank has just begun, and animated blocks that stay in place are not colored again.

On the title screen, the letters and the characters share one of the art's three shades. Video memory
bank 1 gets a second copy of the logo's tiles, each redrawn for the palette that fits it best.
[`bb2title.py`](../bubblebobble2/bb2title.py) works out the palettes and the changes.

The game clears the map for a page of text before it loads the letters, so the blank places keep the
palette of the last stage's blank tile. The letters' copy gives them the text's palette.

`verify.py` ignores the palette bits in Part 2's sprite attributes.

## The title screen and the menu

`menu.asm` and `menu_art.py`. The logos, backgrounds and font are read from the three ROMs when the
collection is built. `menu_map.py` holds their addresses and colors, and no game data. Part 2's logo is in
[`bb2title.py`](../bubblebobble2/bb2title.py), which its title screen uses too.

`title_art.py` puts the title screen together from Part 1's logo and the green dragon on Classic's title
screen. The blue dragon is its mirror image with other colors. The script draws the rays, DX and its bubble,
and shades everything.

That takes more colors than eight palettes have, so `title_frame` in `menu.asm` writes four palettes after each
line, at double speed. Each palette keeps its colors for two lines. [`hicolor.py`](hicolor.py) chooses the palette of each
tile and the colors for every line. The graphics and colors are in a bank of their own, and the code that uses them
runs from work memory. The menu runs at normal speed again.

## Measurements

SameBoy 1.0.5, Game Boy Color E, with `verify.py` and longer scripted runs. The 80 stages
of Part 2 used the ROM in the README, and the others used earlier builds that run the same code for
those games:

| Played | Result |
|---|---|
| Classic, 2 runs of 13,000 frames | Memory, picture, sound and save equal in every frame. Shortly after that, three bytes of a fade differ for half a second in one run: Classic reads palette memory back while the LCD may be using it, and the result depends on the exact cycle the game started on |
| Part 1, 100 rounds, 300 frames each | Work memory, video memory, sound and save equal in every frame, all characters drawn, every bubble whole or without room, and the palettes right. Bubbles waited a frame in 20 of the rounds. Round 26 loads two tiles from the hardware registers at $FF41, so a few of their bytes differ. The game never shows these tiles |
| Part 1, rounds 1 to 100 cleared in a row, in 20 parts | Memory, video memory and sound equal in every frame |
| Part 1, losing, the bad ending and the title, 4 runs of 6,000 frames | The same |
| Part 1, the 38 item effects, 600 frames each | The same |
| Part 2, 80 stages, 300 frames each | Memory, sprites and video memory equal in every frame. The original slowed down in 264 of 24,000 frames, and this in none |
| Part 2, title, menus, losing, four story scenes, and runs that clear about 24 stages in a row from stages 1, 16, 38 and 58, and from stage 77 through the ending | Memory, video memory, sound and save equal, apart from zeros written to volume registers. Until the title screen loads, video memory lacks the boot logo's tiles, which the menu clears |

The same runs were searched for writes to video memory that the LCD ignored. Part 1 in the collection
lost none.

"Memory" leaves out what has to differ: stacks, saved bank numbers, pointers to routines that moved,
sprite tables and palettes.
