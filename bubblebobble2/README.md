# Bubble Bobble Part 2: tearing fix, saved password and color

A patch for Bubble Bobble Part 2 (Game Boy) that stops the screen from tearing
while the camera scrolls, and stops pausing from damaging a sprite's graphics.
It also remembers the last stage started and offers its password on the
PASSWORD screen. A second patch does the same and adds full color for the Game
Boy Color.

- Game: Bubble Bobble Part 2 (USA, Europe), 128 KB, MBC1
- Stock md5: `8bbb9ba0d72548706e4e5eba1b3a9fe1`

| Patch | What it does | ROM md5 after patching |
|---|---|---|
| `BubbleBobble2-tearfix-savedpassword.ips` | The tearing fix, the pause fix and the saved password: each stage is saved when it starts, and the PASSWORD screen opens with the saved stage's password filled in. The ROM grows to 256 KB and the header says MBC1+RAM+BATTERY with 8 KB of RAM. | `e63eddf4fe4310050df158dac36a3276` |
| `BubbleBobble2-color-tearfix-savedpassword.ips` | All of the above, and full color on a Game Boy Color. | `6659eba14b6ed6dc66cbc630c53f11df` |

Apply one of them, not both. They use the same save.

## Versions

- **v1.4:** in the color patch, some scenery and food had colors that didn't fit what they show. The treetops of the first 20 stages look like Classic Bubble Bobble's, with yellow and orange flowers, where they were the blue of a sky and hid the bubbles. The castle stands in an evening glow with cream clouds, the cave's spikes have one color, and the bananas, lemon and corn are yellow. The other patch is unchanged. Saves still work.
- **v1.3:** the color patch puts overlapping sprites in the right order in the busiest frames too. The other patch is unchanged. Saves still work.
- **v1.2:** adds the pause fix and the color patch. Saves from v1.0 and v1.1 still work.
- **v1.1:** one patch with the tearing fix and the saved password. The IPS is byte for byte the one v1.0 shipped as the save patch, so a ROM made from it is unchanged. Only the tearing-only patch is gone.
- **v1.0:** the first release, two patches: the tearing fix alone, and the tearing fix with the saved password.

## What was wrong

The game runs its logic right after each VBlank and writes the scroll
registers (SCX, SCY) whenever the logic reaches them. That is usually 40 to 85
lines into the picture. The lines above the write are drawn with the old
scroll and the rest with the new one, so the picture steps by a pixel or two
across the screen whenever the camera moves. In the run below, frame 350 of a
seeded playthrough, SCY changes from 128 to 127 on line 66.

Stock scroll changes that landed on a visible line, over 3000 frames of seeded
random play from the start of level 1:

| Seed | Stock | Patched |
|---|---|---|
| 1 | 49 | 1 |
| 2 | 362 | 0 |
| 3 | 58 | 1 |

The one or two left on the patched side are a one-time reset of the scroll to
0,0 when the game changes state. It lands on a single early line of one frame.
The patch leaves it alone (see below).

## What the patch changes

Every per-frame scroll write now waits for VBlank. The new value goes into a
spare HRAM byte with a pending bit, and the VBlank handler copies it to the
hardware just before its sprite DMA, so a whole frame is drawn with one scroll.
A scroll change shows up one frame later than it did on the bottom half of
stock's torn frame.

| Where | Stock | Patched |
|---|---|---|
| Camera scroll copy (bank 1 `$4129`), every frame | writes SCX and SCY | stores both as pending |
| Scroll-home state `$15D0` (`$1639`, `$1648`) | writes SCY and SCX | `RST $08` and `RST $10` store them as pending |
| Scroll states at `$0B62`, `$0BC8`, `$0BD4` | writes SCY and SCX | the same |
| VBlank handler `$023F` | calls the OAM DMA | applies pending scroll, then runs the DMA |
| Boot `$0156` | calls the WRAM clear | clears the pending bits, then runs the WRAM clear |

While the LCD is off there is no VBlank to wait for, so a write goes straight
to the hardware and cancels any pending value for that axis.

The code sits in bank 0 in the two RST vectors and the run of junk bytes
between the joypad vector and the header (`$0068` to `$00FF`). The game never
runs or reads either. It borrows HRAM `$FFA2` to `$FFA4`, which the game never
touches. HRAM is random at power-on on a console, so the boot clears the flag
byte first.

The one-time scroll resets at state changes (`$2BB6`, `$29D5`, `$2AF0`,
`$18BEB` and others) and the scroll-rounding writes (`$15D4`, `$0A6A`) are left
as stock. Some of them read the register back in the same frame, so deferring
them would change behavior.

## The pause fix

The game changes the background by leaving a packet for its VBlank handler: an
address, a count and the tiles, with a zero after the last packet. Some of the
packets of a pause have no zero. The handler then reads the bytes left over
from older packets and writes to the addresses they happen to hold. Some of
those writes reach the sprite graphics at `$8200`, and part of a sprite is
blank until the game loads those tiles again. A few lines of the story and the
symbols typed on the PASSWORD screen have the same fault.

In the patched game, every packet ends with a zero.

| Where | Change |
|---|---|
| Packet copy `$2C97` | Adds the zero after the bytes it copies |
| The other two copies, bank 2 `$7C24` and bank 7 `$750F` | End in that code |
| Password symbol, bank 7 `$79ED` | Adds the zero |
| Six texts in bank 7, `$7688` to `$7813` | Their lengths counted one byte too many |

## The saved password

Every time a stage loads, the game's password for that stage is written to
battery-backed SRAM. When the PASSWORD screen opens, those four symbols are
already in the slots, drawn the way the game draws typed ones. START accepts
them, the title reads START ROUND n, and START again begins that stage. Any
slot can still be retyped first with A.

- The password is for the last stage started, so it is there even if the
  console was switched off partway through the stage.
- Starting a new game loads stage 1, which replaces the saved stage.
- With nothing saved, or SRAM the patch didn't write, the PASSWORD screen is
  the stock screen. The save is a signature, the four symbols and a checksum.
- The START and PASSWORD menu and the stock password entry are unchanged. The
  password itself is built by the game's own encoder, so the symbols are ones
  the stock game would show for that stage.

The save needs a cartridge or flash cart that keeps 8 KB of battery RAM. The
save file is named after the ROM, so keep the two names in step to keep a save
across a re-patch.

How it works: the game's encoder (bank 6 `$7EDC`) is copied unchanged to the
start of a new bank 8, followed by three new routines. `save_stage` runs from a
hook in the stage-load routine (`$09D7`). `pf_begin` runs when the PASSWORD
screen finishes setting up (`$35E3`), copies the saved symbols into the game's
entry buffer at `$CE6C` and moves the cursor to where it sits after four
symbols. `pf_step` runs each frame of the entry handler (`$35E7`) and draws one
symbol per frame through the game's own VBlank tile queue. Small trampolines in
the junk bytes of the RST `$18` to `$30` vectors, and after the tearing fix's
code, switch to bank 8 the way the game does (`$CE73` always names the mapped
bank). The SRAM is enabled only while `save_stage` and `pf_begin` use it.

## Color

On a Game Boy Color, everything is in full color: eight palettes for the
sprites, and eight for each world's background. The colors are the ones Classic
Bubble Bobble uses. The art is the original's, apart from Mighta's dark face. On
a Game Boy, the game stays in its four shades.

**Speed.** The original slows down when a lot is going on, because its logic then
needs more than one frame. The color patch runs the processor at double speed,
so the logic fits in one frame and the colors take no time from the game. The
game takes its pace from VBlank, so nothing else gets faster. A Game Boy has no
double speed and slows down as before.

In the busiest frames that still left too little time to order the sprites. The
largest single cost was the check for enemies that touch each other (`$2653`).
At double speed a new version runs from work RAM. It gives the same results, but
compares the columns first, which rules out nearly every pair.

| Where | Change |
|---|---|
| Bank 9 | The colors and the sprite order, in an unused bank |
| VBlank handler `$0242`-`$0274` | The same jobs in shorter code, then the palettes |
| `$02BB`, `$02CF`, `$02F5`, `$0314`, `$031A` | After a graphics copy or a map write, sets the palettes of the same tiles |
| End of the logic `$0211` | Copies the sprites in left-to-right order with their palettes, because the leftmost sprite is in front on a Game Boy |
| Bank 1 `$6D22` | Calls the new check for enemies that touch |
| Boot `$015C` | Sets up the colors and double speed, and copies the check to work RAM |
| `$1A0B`-`$1A45`, `$3F17`-`$3F75` | The calls to bank 9, over two pieces of code that the game never runs |
| Header `$0143` | Game Boy Color supported |

## Applying it

Use any IPS patcher on an unmodified copy of the ROM, and save the result under
a new name. The patch only applies to the stock md5 above.

## Building it

Python 3. The color patch also needs RGBDS 0.9.0:

```
python3 patch.py "Bubble Bobble Part 2 (USA, Europe).gb" -o "Bubble Bobble Part 2 (USA, Europe) [Tearing fix & save patch by thisJUSTin816 v1.1].gb" --ips BubbleBobble2-tearfix-savedpassword.ips
python3 patch.py "Bubble Bobble Part 2 (USA, Europe).gb" --color -o "Bubble Bobble Part 2 (color).gbc" --ips BubbleBobble2-color-tearfix-savedpassword.ips
```

`patch.py` refuses any ROM whose md5 it doesn't know, checks every byte it
replaces, confirms nothing else jumps into the retired scroll routine, and
rebuilds the same IPS. The tearing fix is `bb2scroll.asm` and the save is
`bb2save.asm`, both assembled by [`common/asm.py`](https://github.com/thisjustin816/gb-patch-tools/blob/main/asm.py). The colors
are `bb2color.py`, `bb2title.py` for the title's logo, and `bb2color.asm`,
which [Bubble Bobble DX](https://github.com/thisjustin816/bubblebobbledx) shares. `bb2colorhome.asm` ties
them into this ROM.

## How it was tested

`python3 verify.py STOCK PATCHED` (needs `pip install pyboy pillow`) runs both
ROMs in PyBoy headless, from a cold boot or from one saved state at the start
of level 1. All of it passes.

- **Footprint.** The patched ROM is exactly what `patch.py` builds, and the IPS
  turns stock into it when applied by a separate IPS reader. It differs from
  stock only at the patch's own bytes. The header changes only in
  its three cartridge bytes and both checksums, and the new banks are `$FF`
  apart from the patch's code.
- **Filler.** Filling the RST vectors and the junk area with `$FF` changes
  nothing over 1500 frames of play. The control, filling the VBlank vector,
  does change the frames. The stock game never writes `$FFA2` to `$FFA4`.
- **Routines.** Each routine runs on its own with a known register and flag
  pattern. `RST $08`, `RST $10` and the scroll copy (LCD on and off) store or
  write the right values, and hand back every register and flag and the stack
  unchanged; the scroll copy returns A as the SCY shadow, as the original did.
  The VBlank copy is checked for all four combinations of pending bits.
- **Tearing.** Stock changes the scroll on a visible line 49, 362 and 58 times
  over three seeds. The patched ROM does it 1, 0 and 1 times, all from the
  one-time resets.
- **Transitions.** The five states above were forced by setting the game's
  state pointer in seven scenarios. In each, stock and patched walk through the
  same states and the same scroll values every frame. Stock tears 56 to 116
  times per 100 frames and the patched ROM never does.
- **Everything else is stock.** From the same starting state, the game's memory
  (outside the stack page and the packet buffer) and its sprites are identical
  at each VBlank for the first 681 to 1300 frames on four seeds. Over those
  frames, every picture that differs is on or next to a frame stock tore. A
  control patch that never applies the scroll differs from stock on 90 other
  frames.
- **No stale overwrite.** Over 18000 frames, none of the direct scroll writes
  left in place ran while a deferred value was pending, which would have let
  VBlank overwrite it with an old value.
- **Power-on.** With `$FF` in the borrowed HRAM bytes when the game starts,
  the patched title never leaves scroll 0,0. Without the boot clear, one frame
  gets 255,255.
- **Pausing.** Of the background writes in a run that pauses six times, 216 of
  387 go to a wrong address in the stock game, and none of 171 in the patched
  one. Typing a password has 4 of 8 and none of 4. All 68 texts now end where
  the handler stops reading; 7 did not.

The save checks:

- **No usable save is stock.** A fresh cartridge, SRAM full of `$FF`, random
  SRAM, and a valid signature with a bad checksum all open the PASSWORD screen
  empty, and every frame matches stock's, with random HRAM at power-on.
- **Saving.** A new game writes stage 1's password, `b0 b2 04 08 0a 24 9f`,
  which matches a hand-worked encoder. The game leaves the SRAM disabled, and
  the emulator writes an 8 KB battery file.
- **Round trip.** A password for world 2, stage 19 typed into the game starts
  stage 39, and that stage's password is saved. After a power cycle it is in
  the PASSWORD screen's buffer, and START on that screen continues from stage
  39.
- **Looks typed.** After a power cycle the buffer, the four tiles and every
  frame over the cursor's blink cycle match typing the same symbols by hand on
  the stock game. The control, a build that draws slot 0 at `$9880` instead of
  `$9886`, fills the buffer but puts the symbols in the wrong place. Pressing
  A retypes the last slot and leaves the others.
- **The copied encoder.** The game's own encoder, the copy in bank 8 and a
  hand-worked one agree on 40 random worlds, stages and extra bits.
- **Routines.** `pf_begin`, `pf_step` (drawing slot 0, drawing slot 3, waiting
  on a busy tile queue, nothing to draw) and `save_stage` each run on their own
  and keep every register, flag and the stack. `far8` and the stage-load
  trampoline put the mapped bank and `$CE73` back.

Runs drift apart after roughly 700 to 1500 frames in busy scenes. The patch
adds a few dozen cycles to a frame, so a logic pass that ended just inside a
frame can end just outside it, or the other way around. From then on the two
ROMs are a frame out of step. Stock already drops frames in busy scenes
(the logic runs long on about 0.3 to 6.6 percent of frames in the seeded runs),
and the count is the same with the patch on the runs that stay in step.

**The color patch** is checked beside the plain one in SameBoy 1.0.5, with the
same buttons and random numbers:

```
git clone --branch v1.0.5 https://github.com/LIJI32/SameBoy
make -C SameBoy bootroms
python3 verify_color.py SameBoy plain.gb color.gbc
python3 verify_color.py SameBoy plain.gb color.gbc --gray
python3 verify_color.py SameBoy plain.gb color.gbc --touch
```

It needs NumPy and clang. `--gray` runs both as a Game Boy.

- **Play.** 300 frames of all 80 stages, on both consoles. Work memory at the end
  of each frame's logic, the sprites, video memory and the save are equal. On a
  Game Boy Color, every background tile has its own palette, and the sprites are
  in left-to-right order wherever no line has more than 10.
- **Speed.** Of 24,000 frames as a Game Boy Color, the plain patch slows down in
  264 and the color patch in none. As a Game Boy, 264 and 275. Two runs of 1500
  frames of every stage in color, 240,000 in all, had 8799 slow frames with the
  plain patch and none with the color patch, and the sprites were in order in
  every frame.
- **Enemies that touch.** `--touch` puts random enemies in the game. The new
  check and the original gave the same answer each of 11,068 times, 1280 of them
  with a touch.
- **Longer play.** The title, the menus, losing, four story scenes, and runs that
  clear about 24 stages in a row from stages 1, 16, 38 and 58, and from stage 77
  through the ending: memory, sound and the save are equal, on both consoles.
  Zeros written to a channel's volume register are left out of the sound,
  because one is lost in some frames of the plain patch in the emulator.
- **Another emulator.** The title, the story and stage 1 also look right in PyBoy
  2.8.1, in color and in gray.
- **Controls.** The checks fail on a build without the
  background palettes and on one without the sprite order.
- **IPS.** A separate IPS reader turns stock into the ROM with the md5 above.

Neither patch has been tested on a console or flash cart. The header change, an
MBC1 cartridge with battery RAM, is the part most worth trying on hardware.
