# Bubble Bobble DX

Builds one Game Boy Color ROM holding a title screen, a menu and three games:

| Menu | Game | Built from |
|---|---|---|
| PART 1 | Bubble Bobble with the missing tile fix and saved password | [`bubblebobble/`](../bubblebobble/) |
| PART 2 | Bubble Bobble Part 2 with the tearing fix and saved password | [`bubblebobble2/`](../bubblebobble2/) |
| CLASSIC | Classic Bubble Bobble with the physics and saved password patch | [`classicbubblebobble/`](../classicbubblebobble/) |

Each game runs its own code, not Classic's engine, so each plays as its patched ROM does, but
Part 2 does not slow down.
START or A leaves the title screen. Up and down pick a game, and A or START starts it. To get back to the menu, power cycle.
Each game keeps its saved password in its own part of the cartridge's save memory.

Part 1 and Part 2 are in full color, with Classic's colors on their own art. Part 1's characters and items
are solid and have light parts, where the original's are see-through.

The original Part 2 slows down when a lot is going on, because its logic then needs more than one frame.
Here it runs at double speed and fits.

Part 1 draws whole bubbles. The original draws half of each bubble in one frame and the other half in
the next. Here bubbles take turns only when too many sprites are on one line.

No ROMs are included. Patch each game first, then check it against this table:

| Patched ROM | md5 |
|---|---|
| Classic Bubble Bobble v1.0 | `2c4c0b9cc0c106051fb195e4ed3365d9` |
| Bubble Bobble v1.1 | `a1fa04fbb40b9a3f9843975266793efc` |
| Bubble Bobble Part 2 v1.1 | `f2ef3b62b6859cc89bbb8494bb4057b2` |

## Build

Needs Python 3 with NumPy, and RGBDS 0.9.0.

```
python3 build.py classic.gbc bubble1.gb bubble2.gb -o "Bubble Bobble DX.gbc"
```

The script refuses any other input. The result is 2 MiB with md5 `4e33312d4f8faf8d4846fa2d494e890c`,
for an ordinary MBC5 cartridge with 32 KiB of battery-backed RAM. It is for the Game Boy Color
and compatible consoles only: a Game Boy shows a message instead.

## Tested

In SameBoy 1.0.5 as a Game Boy Color. **It has not been run on real hardware.** `verify.py` plays a
game from the collection beside its patched ROM, with the same buttons and random numbers, and
compares the two every frame:

```
git clone --branch v1.0.5 https://github.com/LIJI32/SameBoy
make -C SameBoy bootroms
python3 verify.py SameBoy classic.gbc bubble1.gb bubble2.gb
```

It also needs clang. Name `classic`, `part1`, `columns`, `part2` or `saves` to run one check, and use
`--rounds 1-20` or `--frames 300` to change how much of it is played.

| Check | Compared |
|---|---|
| `classic` | All memory, the picture, sound writes and the save |
| `part1`, all 100 rounds | Work memory, video memory, sound writes and the save, that every character is drawn and every bubble is whole or has no room, and the palettes |
| `columns` | That Part 1 draws every tile of a column that starts late |
| `part2`, all 80 stages | Work memory at the end of each frame's logic, the sprites, then video memory, the save, the order of the sprites, that each background tile has its own palette, and that at most 1% of the frames are slow |
| `saves` | That a game changes its own save memory only |

[NOTES.md](NOTES.md) covers how it works and what differs from the originals.
