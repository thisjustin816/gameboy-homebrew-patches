# Bubble Bobble Part 2: notes on the game's internals

Found by reading the ROM (stock md5 `8bbb9ba0d72548706e4e5eba1b3a9fe1`, 128 KB,
MBC1) and tracing it in PyBoy. Addresses are for that release. The README covers
what the patch changes.

## Passwords

- A password is the world (`$C10A`), stage (`$C10B`) and extra bits (`$CE5D`)
  in four symbols at `$CE6C`-`$CE6F`. `$C10D` is `(world - 1) * 20 + stage`.
- The encoder is at bank 6 `$7EDC`, 89 bytes. The patch copies it verbatim to
  the start of bank 8.
- The password screen draws a symbol by queueing a tile at `$9886 + 2 * slot`
  through `$C111`-`$C114` and `$C102` bit 1. Slot 0 is at `$9886` because the
  game adds 3 to the slot number.
- After START accepts a password, the game returns to the title, which reads
  START ROUND n. One more START begins the stage. The password screen is not
  set up again in between.

## Timing

- The main loop is `$01A9`-`$021D`. `$CE72` is set during the logic. A VBlank
  handler that comes then only plays sound, so that frame is a slow one.
- Otherwise the handler (`$0220`) copies the sprites, does the jobs in `$C102`,
  one for each bit, and reads the buttons. All writes to tiles and maps are
  jobs. Graphics copies are described at `$C15C`, and the map writer is `$3FB8`.
- A map write is a packet at `$C111`: address (high, low), count - 1 with the kind
  in bits 6 and 7, then the tiles. The writer reads packets until a zero. The
  copiers don't add one, so a packet's data has to end in it; not all of it does.
- The game never uses `$DA7E`-`$DDFF`, and `$CC00`-`$CCFF` only gets
  cleared at boot. The color patch uses them.
- `$1A0B`-`$1A45` and `$3F17`-`$3F75` are code that nothing calls.
- With LCDC bit 0 off, a Game Boy shows white. In color mode that bit only
  changes priority, so the color patch loads white palettes.

## Objects

- Up to 20 enemies and items, one byte each in tables: kind at `$C185` (0 is
  none), state at `$C24D`, column at `$C2C5`, line at `$C2ED`. The loop over them
  is at bank 1 `$6CF2`, with the current one's number in `$C5EE`.
- In frames with bits 1 and 2 of `$C109` clear, the loop calls `$2653` for each
  one. It looks for a later object within 7 pixels both ways, and leaves the side
  in `$C61E` and 3 in `$C5F3`.

## The patch

- `far8`, the switch to bank 8, clobbers A and F, as the game's own bank
  switches do.
