# The Corpse of Miriam Oliver: puzzle completion

The second puzzle in The Corpse of Miriam Oliver has two correct solutions.
This patch lets you continue the story with either one. The grid keeps the
picture you drew while the game confirms your answer.
Use the Game Boy download with the exact md5 below. The Pocket file is unsupported.

[Ubersmake's original game](https://ubersmake.itch.io/the-corpse-of-miriam-oliver)
contains four puzzles. This unofficial patch leaves the story, clues and other
three puzzles unchanged. Press **A** to mark a square, **Start** to check the
answer and **Select** to reset the grid. You still can't erase a single mark.

- Game: The Corpse of Miriam Oliver (Game Boy download), 256 KB
- Stock md5: `ddb643736022ede21f2f18760030a60c`

| Patch | What it does | ROM md5 after patching |
|---|---|---|
| `TheCorpseOfMiriamOliver-completion.ips` | Accepts both solutions to puzzle two. | `e99953ef4aa95aba4c1bb3c902ff254c` |

Check the md5 of your original game and apply the IPS to a copy with an
[IPS patcher](https://www.marcrobledo.com/RomPatcher.js/).

## How it works

The builder reads the puzzle from your copy and finds the one other fill
that matches all ten clues. The new script checks all five rows against that
answer. If any row differs, the original check runs. Both answers use the
game's existing success message and story path.

## Build and verify

Initialize [the shared tools](../README.md#shared-scripts) first. From this
folder, use Python 3 and install PyBoy for verification. The tested versions
were Python 3.12 and PyBoy 2.8.1. Choose fresh output filenames.

```sh
python3 patch.py Miriam.gbc -o "The Corpse of Miriam Oliver [Puzzle completion by thisJUSTin816 v1.0].gbc" --ips rebuilt.ips
python3 verify.py Miriam.gbc "The Corpse of Miriam Oliver [Puzzle completion by thisJUSTin816 v1.0].gbc"
```

The verifier compares the rebuilt IPS with the committed file, counts
solutions to all four puzzles and checks intended, alternate, incomplete and
incorrect fills on the original and patched games. It continues through the
last two puzzles after the alternate solution.

PyBoy and Press Any's SameBoy bridge both confirmed the fix. The original
route and the patched alternate route both returned to the title after the
ending in the bridge. A separate PyBoy test changed one square at a time in
both answers. All 50 incorrect fills failed. Physical hardware and existing
saves were not tested.
