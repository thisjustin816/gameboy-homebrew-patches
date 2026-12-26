# Bubble Bobble: missing tile fix, saved password and color

A patch for Bubble Bobble (Game Boy) that draws the floor tiles the game can
drop while a round scrolls. It also remembers the last round started and offers
its password on the PASSWORD screen. A second patch does the same and adds full
color for the Game Boy Color, and whole bubbles.

- Game: Bubble Bobble (USA, Europe), 128 KB, MBC1
- Stock md5: `11c49d405eef2174d9c14682204bb458`

| Patch | What it does | ROM md5 after patching |
|---|---|---|
| `BubbleBobble-tilefix-savedpassword.ips` | The missing tile fix, and the saved password: each round is saved when it starts, and the PASSWORD screen opens with the saved round's password filled in. The ROM stays 128 KB, and the header says MBC1+RAM+BATTERY with 8 KB of RAM. | `a1fa04fbb40b9a3f9843975266793efc` |
| `BubbleBobble-color-tilefix-savedpassword.ips` | All of the above, full color on a Game Boy Color, and whole bubbles on every console. The ROM is 256 KB. | `76c16dedf27d3b4f7802780d4c5667e8` |

Apply one of them, not both. They use the same save.

## Versions

- **v1.2:** in the color patch, the points you score are light blue. They were purple, which was hard to read in front of purple walls. The drumstick is brown, not purple. The other patch is unchanged. Saves still work.
- **v1.1:** adds the missing tile fix and the color patch. Saves from v1.0 still work.
- **v1.0:** the saved password.

## The missing tile fix

As a round scrolls, the game draws the next column of the level, up to 32
tiles, during VBlank. After one item (effect 37), it starts a full column too
late. The last tiles go out while the picture is being drawn, when the LCD
ignores them. The stock game then shows a gap one tile wide in the floor until
it scrolls away.

With the patch, a column that starts late waits for the LCD before each tile,
so all of it is drawn. Columns that start on time still go through the game's
own code. Nothing else about how the game plays changes.

## The saved password

Every time a round loads, its number and the flags the game's password
carries are written to battery-backed SRAM. When the PASSWORD screen opens,
the password for that round is already in the four slots, the slot marker is
past the last letter and the hand is on END, the way they are after typing it
and moving down to END. A accepts it, and the title reads ROUND n. START then
begins that round. BACK still clears letters to retype.

- The password is for the last round started, so it is there even if the
  console was switched off partway through the round.
- A new game loads round 1, which replaces the saved round. So does a round
  started from any password.
- With nothing saved, or SRAM the patch didn't write, the PASSWORD screen is
  the stock screen. The save is a signature, the round, the flags and a
  checksum.
- The password is made by the game's own encoder, the one that shows the
  password at game over, so it is one the stock game would give for that
  round.

The save needs a cartridge or flash cart that keeps 8 KB of battery RAM. The
save file is named after the ROM, so keep the two names in step to keep a save
across a re-patch.

## Color

On a Game Boy Color, everything is in full color: seven palettes for the
sprites, and up to eight for each screen's background. The colors are the ones
Classic Bubble Bobble uses. The characters and items are the original's drawings,
but solid: their see-through eyes, bellies and highlights get light colors. On a
Game Boy, the game keeps its own art and its four shades.

**Whole bubbles.** The original draws half of each bubble in one frame and the
other half in the next, so every bubble flickers. The color patch draws both
halves. When a line has no room for all of its sprites, whole bubbles take
turns skipping a frame, and characters never skip one because of bubbles. This
works on every console.

The game runs at the same speed as before. On a Game Boy Color, the console's
double speed mode makes up for the extra work.

## What the patch changes

| Where | Stock | Patched |
|---|---|---|
| Round loader `$1848` | `ld hl,$DC80` | `call save_round`, which saves the round and returns with HL = `$DC80` |
| PASSWORD screen setup, bank 3 `$7104` | `ld (SLOT),a` | `call pf_init`, which does that store, then reads the save and runs the encoder |
| PASSWORD screen, every frame, bank 3 `$7129` | `ld a,(PW_FLAGS)` | `call pf_step`, which on the first frame fills the entry and returns that load |
| VBlank handler `$0C78` | `call $0301`, which draws the queued tiles | `call draw_tiles`, which does the same, and waits for the LCD when it starts late |
| Header `$0147`, `$0149` | MBC1, no RAM | MBC1+RAM+BATTERY, 8 KB |

Every round start goes through the round loader: a new game, a password, a
round cleared, the boss rounds, and the skips ahead several rounds at once
(`$3330`), which call it once for each round they skip.

`save_round` and the SRAM switches (52 bytes) sit in bank 0, in the run of
`$FF` bytes between the interrupt vectors and the header (`$0061` to `$00FF`),
which the game never runs or reads. `draw_tiles` (55 bytes) is in the same run
at `$00C6`. When it starts late, it runs the sprite DMA first, then draws the
tiles and goes on after the handler's own DMA call. `pf_init` and `pf_step`
(146 bytes) sit in bank 3 at `$7800`, in the unused `$FF` run after the
password code. Bank 3 is
always mapped when the PASSWORD screen runs. `pf_init` runs the encoder from
there, and the screen's setup then clears the entry, so `pf_step` fills it on
the next frame and queues the four letters through the game's own slot drawing
routine (`$7391`). It also copies the hand's grid column to `$C912`, as the
game does when the hand leaves the grid, so UP from END goes back to the
column it would after typing. `$D780` holds the one flag between the two
routines. The game never uses that part of WRAM, and the boot clears it. The
SRAM is enabled only while `save_round` and `pf_init` use it.

The color patch also changes these:

| Where | Change |
|---|---|
| Banks 8 and 9, new | The colors with the sprite table for a Game Boy Color, and the sprite table for a Game Boy |
| `$0260`-`$02F2` | The code that calls the new banks, in place of the game's two sprite table builders |
| `$0010`-`$0037`, `$0095`-`$00C5`, bank 2 `$7AA9` | More of that code, in unused bytes |
| VBlank handler `$0C78`, `$0CB8` | Draws the queued tiles with their palettes, and puts the sprites in left-to-right order, because the leftmost sprite is in front on a Game Boy |
| 54 writes to the palette registers | `rst` instructions that set the color palettes too |
| Four waits before graphics copies, the general copy routine and five scene calls | Note which palettes the new graphics use |
| Header `$0143`, `$0148` | Game Boy Color supported, 256 KB |

## Applying it

Use any IPS patcher on an unmodified copy of the ROM, and save the result under
a new name. The patch only applies to the stock md5 above.

## Building it

Python 3. The color patch also needs NumPy and RGBDS 0.9.0:

```
python3 patch.py "Bubble Bobble (USA, Europe).gb" -o "Bubble Bobble (USA, Europe) [Tile fix and password save patch by thisJUSTin816 v1.1].gb" --ips BubbleBobble-tilefix-savedpassword.ips
python3 patch.py "Bubble Bobble (USA, Europe).gb" --color -o "Bubble Bobble (color).gbc" --ips BubbleBobble-color-tilefix-savedpassword.ips
```

`patch.py` refuses any ROM whose md5 it doesn't know, checks every byte it
replaces and that the space the code goes into is unused, and rebuilds the
same IPS. The save is `bb1save.asm` and the tile fix is `bb1tiles.asm`, both
assembled by [`common/asm.py`](https://github.com/thisjustin816/gb-patch-tools/blob/main/asm.py). The colors are `bb1color.py`
and `bb1color.asm`, with the solid sprites made by `bb1art.py`, which [Bubble Bobble DX](https://github.com/thisjustin816/bubblebobbledx) shares,
and `bb1colorhome.asm` ties them into this ROM.

## How it was tested

`python3 verify.py STOCK PATCHED` (needs `pip install stable-retro pyboy
pillow`). The game crashes in PyBoy as soon as a round starts, the stock ROM
too: it jumps into cartridge RAM after "GO!". So every check that plays the
game runs in Gambatte, through stable-retro, from a cold boot. PyBoy runs only
the routine checks, from the title screen. All of it passes.

- **Footprint.** The patched ROM is exactly what `patch.py` builds, and the IPS
  turns stock into it when applied by a separate IPS reader. Of the 268 bytes
  that differ from stock, all are the patch's code, its four hooks, the two
  cartridge bytes in the header and the checksums.
- **Filler.** Filling both places the code goes with zeros changes none of
  6300 frames of password entry and play. The control, breaking the VBlank
  vector, changes all of them. The stock game leaves `$D780` at 0 through three
  seeded runs of play, and nothing in the ROM names an address near it.
- **Routines.** In PyBoy, each routine runs on its own. `save_round` writes the
  right five bytes, returns HL = `$DC80` and keeps every other register and
  flag. `pf_init` runs the encoder with a good save and does nothing with a bad
  checksum. `pf_step` fills the entry once and otherwise changes nothing. Both
  return the A the instruction they replace would, keep B, C, D, E and HL, and
  leave the SRAM disabled.
- **No usable save is stock.** A fresh cartridge, SRAM full of `$FF`, random
  SRAM, a bad checksum, a bad signature and a round past 100 all open the
  PASSWORD screen empty. Every frame and the screen's state match stock's, and
  so does typing on it.
- **Saving.** A new game saves round 1, `b0 b1 00 00 a5`, and its first 1500
  frames match stock's. Seeded play that clears each round (by setting the
  game's count of enemies left, `$FFC3`, to 0) keeps the save on the round
  being played, and all 8100 frames match stock's.
- **Round trip.** KLL1 typed on the patched game starts round 3 and saves it.
  After a power cycle KLL1 is on the PASSWORD screen, and A takes the game to
  round 3.
- **Looks typed.** For the known passwords VGL1, VLT1 and KLL1 and seven more
  rounds with a mix of flags, including boss rounds 25 and 100, the pre-filled
  letters are ones the stock game accepts for the same round and flags. The
  screen's state, the hand, the slot marker and four ways of moving off END
  match typing the letters on the stock game. So does every frame of the
  cursor's blink, except Bub under END: after typing he has walked there, so
  his idle animation is at another point in its cycle. The control, a build
  that doesn't copy the hand's grid column, looks the same, but UP from END
  moves the hand somewhere else.
- **Missing tiles.** With item effect 37 started in round 3, the stock game shows
  the gap for 146 frames. The patched game's floor has no gap in any of them,
  and nothing else in the picture differs.
- **Nothing else changes.** In SameBoy, v1.0 and v1.1 of this patch ran side by
  side through 300 frames of the same seeded play: all 100 rounds as a Game Boy,
  and every third round as a Game Boy Color. Memory, video memory, sprites and
  sound are equal in every frame. So is the picture, except in round 25, where
  up to eight pixels of the top line differ in 11 frames. The game changes tiles
  there while that line is being drawn, so it depends on the exact cycle.

**The color patch** is checked beside the plain one in SameBoy 1.0.5, with the
same buttons and random numbers:

```
git clone --branch v1.0.5 https://github.com/LIJI32/SameBoy
make -C SameBoy bootroms
python3 verify_color.py SameBoy plain.gb color.gbc
python3 verify_color.py SameBoy plain.gb color.gbc --gray
```

It needs NumPy and clang. `--gray` runs both as a Game Boy.

- **Play.** 300 frames of all 100 rounds, or 600 with a boss, on both consoles.
  In every frame, work memory, video memory and sound are equal, every
  character is drawn, and every bubble is whole or has no room. On a Game Boy Color, every background tile has
  its own palette, and the sprites are in left-to-right order wherever no line
  has more than 10. Round 26 shows five tiles that hold hardware registers, and
  they are left out.
- **Longer play.** 1500 frames in each of 20 runs that clear rounds, 600 frames of each of
  the 38 item effects, and four runs that lose the game, on both consoles, are
  equal too.
- **Speed.** On a Game Boy, rounds 9, 27, 51 and 100 have as many slow frames as with the
  plain patch.
- **Missing tiles.** `--columns` starts item effect 37. The plain patch draws four
  full columns late, and the color patch draws every tile.
- **Controls.** The checks fail on a build without the sprite order and on one
  without the missing tile fix.
- **IPS.** A separate IPS reader turns stock into the ROM with the md5 above.

Neither patch has been tested on a console or flash cart. The header change, an MBC1 cartridge
with battery RAM, is the part most worth trying on hardware.
