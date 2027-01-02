# Piecrust: puzzle completion

Fourteen of Piecrust's 60 grids have more than one solution. This patch
accepts any fill that matches every row and column clue. You still see the
original picture and its name when you finish, even if your fill looks different.
Keep an unmodified copy for [RetroAchievements](https://retroachievements.org/game/16386/hashes).
The set currently recognizes only the original ROM.

[JARVIK7's Piecrust](https://www.gamebrew.org/wiki/Piecrust_GB) is a Game Boy
Color puzzle game. This unofficial patch leaves the pictures and clues alone.

- Game: Piecrust v1.0, 32 KB
- Stock md5: `d076ab5be2ec4972376de685c3705ff2`

| Patch | What it does | ROM md5 after patching |
|---|---|---|
| `Piecrust-completion.ips` | Checks the runs in all 20 lines of a grid. | `7c5e517d9b7d91c56d589f40888ec335` |

Check the md5 of your original game and apply the IPS to a copy with an
[IPS patcher](https://www.marcrobledo.com/RomPatcher.js/). The game still
tracks completed grids only while it's running.

## How it works

The original game compares the filled squares directly with a stored picture.
Grid 06 has two valid answers. Grid 15 has 3,839. The new check gives every
ten-cell line with the same ordered runs the same number. It compares those
numbers across the grid and down it, counting crosses as empty squares.

## Build and verify

Initialize [the shared tools](../README.md#shared-scripts) first. From this
folder, use Python 3, RGBDS and PyBoy. The tested versions were Python 3.12,
RGBDS 0.9.0 and PyBoy 2.8.1. Choose fresh output filenames.

```sh
python3 patch.py Piecrust.gbc -o "Piecrust [Puzzle completion by thisJUSTin816 v1.0].gbc" --ips rebuilt.ips
python3 verify.py Piecrust.gbc "Piecrust [Puzzle completion by thisJUSTin816 v1.0].gbc"
```

The verifier checks the rebuilt IPS, all 1,024 possible lines, solution counts
for every grid and the original and patched responses to four fills on Grid 06.

In PyBoy, all 60 intended fills and one alternate per ambiguous grid cleared
through controller input. A continuous run using those alternates marked all
60 grids complete. A separate test supplied boards in memory at the check
and confirmed that it accepted all 4,722 valid fills and rejected 6,274
invalid cases. Press Any's SameBoy bridge also confirmed the Grid 06 results.
The bridge logged display-mode warnings and the original game needed slower
input in one run. No physical hardware test was performed.
