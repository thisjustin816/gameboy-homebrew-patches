# Picross 2: English text fixes

A patch for Zed's English translation of Picross 2 (Game Boy). It rewrites the
messages and picture captions that don't say what the Japanese says, fixes the
typos, and gives Quick Picross its Japanese puzzles back.

Zed's translation v1.0 (November 2014) comes from
[its romhacking.net page](https://www.romhacking.net/translations/2303/) and is
not included here. Its credits are hacking by Zed, and translating by Google and
Bing Translate with help from Seihen, with a Quick Picross suggestion from
KingMike. Zed was not involved in this patch.

This patch started at v1.1 because it builds on Zed's v1.0. It is a separate
add-on, not a new version from Zed.

- Game: Picross 2 (Japan) (SGB Enhanced) with Zed's English translation v1.0 applied, 512 KB
- Stock md5: `34bc051c58166d7bd1fc2540870edfdb`
- Stock md5: `6d5ce8847acd4a27190e32207859f467`

| Patch | What it does | ROM md5 after patching |
|---|---|---|
| `Picross2-text-fixes.ips` | Revises 51 messages, 111 of the 210 picture captions, and one line on the CONFIG screen. Restores the Japanese Quick Picross puzzles, which now spell 30 new English phrases, and the shop curtain behind them. | `d3d650e28099bc7c0e078a3f0603efcd` |

Apply Zed's IPS to the Japanese ROM first, then this patch to the result. The
patch does not work on the Japanese ROM. The two md5s are the same translation:
the first is the ROM that Zed's IPS makes, and the second has its global
checksum repaired. The patch writes both checksum bytes, so either copy
gives the same result. I applied Zed's original IPS to the Japanese ROM and tested
both versions of the translation. The patched ROMs matched byte for byte.

This folder has v1.2. Version 1.3, which adds the Super Game Boy's colors on a Game Boy Color, is in
[picross-patches](https://github.com/thisjustin816/picross-patches). It includes these text fixes.

To keep your progress, back up your save and rename a copy to match the new ROM.

## What changes

**Messages.** "Stages 7 anis on are harder" and "Easy Picross is all cleat" are
spelled right, and "o to the next stage" has its G back. Others said something
else than the Japanese:

| Where | Before | After |
|---|---|---|
| How to Play | 3 boxes in a row then 1 box | 3 in a row, skip at least 1, then chisel 1 |
| How to Play | You can mark boxes you think are clear with an "×". | Put an "×" on any box you shouldn't chisel. They make good clues. |
| Hints | The answers for that combination will be shown. | Every answer in that row and column will be shown. |
| Wario's Picross rules | Use all the clues to solve the puzzle. | You'll have to find all the clues on your own. |
| How to Play and Wario's rules | So good luck! | Now, good luck! |
| Extra puzzle | Oh no! One more puzzle! | This stage has... one more puzzle! |
| Stage clear | This stage is clear. | You cleared this stage! |
| Quick Picross unlocked | It's time for Quick Picross. | Next up, the nail-biting Quick Picross. |
| Stage 4 unlocked | you will have 90 minutes in total for each puzzle | you have 90 minutes for all 4 pieces |
| Stage 7 unlocked | There's no celebrating until all 4 pieces are solved. | Solving one of the 4 pieces gets no fanfare. You'll have a bit less to go on |

**Captions.** Some were misspelled or wrong, such as "Pteranadon", "karate" for
kung fu, and "date" for an arranged marriage meeting. Others lost a detail or a
joke: "Game Boy" is now "You, right now!", and the ten captions of Wario stage 6
tell its two comic strips again. Issun-boshi, Kintaro, and Momotaro keep their
Japanese names, as Urashima Taro already did. Pegasus and Cerberus get capitals.
The instrument is an alphorn.

**Quick Picross.** The Japanese phrases are puns that open like a well-known
saying, song, or title and end as something else. The translation replaced the
puzzles with English letters and the phrases with new ones, five of them twice.
Here each puzzle is the original Japanese character, and solving it fills in the
next letters of an English pun built the same way: "Shichinin no samurai"
(Seven Samurai) turning into "samugariya", people who feel the cold, is "Seven
Shiverers". GOT IT! asks for the English letters. The shop curtain behind Mario
is back and reads SOBA, and the GOT IT! button has heavier lettering.

[NOTES.md](NOTES.md) lists every change with the Japanese beside it and what
each one rests on. No native speaker has reviewed them.

## Testing

`verify.py` runs both ROMs in PyBoy 2.8.1. It opens the tutorial, the Wario's
Picross rules, the extra-puzzle messages, and all 20 stage-clear sequences, and
compares the pixels of every changed message with the game's font. It chisels
every puzzle of all 30 phrases and reads the finished lines off the screen. It
draws all 111 changed captions on the reveal screen of one Easy Picross puzzle,
checks that each stays inside its frame, and checks that the other 99 captions
are the same and that the CONFIG screen differs only in one line.

All 341 checks passed on the build above with the checksum-repaired translation.
The script jumps to most screens by writing to the game's memory. A separate
comparison with the Japanese ROM matched all 454 Quick Picross puzzles in order.

I solved the first Easy puzzle in Zed's translation and started the patched game
with a copy of that save. It showed the same picture, caption, and time.

A PyBoy run on an earlier build, before the last tutorial and stage-clear wording
and the Wario 5-09 edit, used button presses to go through How to Play, Easy,
all ten stages each for Mario and Wario, the extra puzzles, and all three
Quick Picross volumes for each character. The script read the puzzle solutions
from memory and used emulator checkpoints to find routes and retry inputs.
Both endings played through the credits. The save slot then read `COMPLETE!!!`.

On the build above I checked startup and menu transitions in PyBoy and Press Any's
SameBoy bridge with a new file, a used file, unreadable save data, and a file
marked complete by editing its save. In PyBoy I also watched How to Play, Wario's rules, and two of the stage-clear
sequences. The screen check reported `READY` after review of 45 transitions across
61,572 frames. Super Game Boy mode and a cartridge remain untested.

## Building

```
python3 patch.py Picross2-English.gb -o "Picross 2 (Japan) (SGB Enhanced) [T-En by Zed v1.0] [Text fixes by thisJUSTin816 v1.2].gb" --ips Picross2-text-fixes.ips
python3 verify.py Picross2-English.gb "Picross 2 (Japan) (SGB Enhanced) [T-En by Zed v1.0] [Text fixes by thisJUSTin816 v1.2].gb"
```

`text.py` holds the old and new wording of everything the patch rewrites.
