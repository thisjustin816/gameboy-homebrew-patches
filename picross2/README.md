# Picross 2: English text fixes

A patch for Zed's English translation of Picross 2 (Game Boy). It fixes typos,
lines that don't say what the Japanese says, captions that don't match their
pictures, a message that lost its first letter, and Quick Picross phrases that
appeared twice.

The translation is Zed's work (v1.0, November 2014) and is not included here.
Zed was not involved in this patch.

- Game: Picross 2 (Japan) (SGB Enhanced) with Zed's English translation v1.0 applied, 512 KB
- Stock md5: `6d5ce8847acd4a27190e32207859f467`

| Patch | What it does | ROM md5 after patching |
|---|---|---|
| `Picross2-text-fixes.ips` | Revises 20 messages, 36 picture captions, 5 Quick Picross phrases and one line on the CONFIG screen, and shows the first letter of the last stage-clear message. | `81fa1fce41ebe1e110b974b0673c461a` |

Apply the English translation to the Japanese ROM first, then this patch to the
result. The patch does not work on the Japanese ROM. Puzzles, saves and
everything else in the game are unchanged, so an existing save keeps working:
rename it to match the new ROM.

## What changes

**Messages.** "Stages 7 anis on are harder" and "Easy Picross is all cleat" are
spelled right, and "o to the next stage" has its G back. Some messages said
something else than the Japanese:

| Where | Before | After | The Japanese says |
|---|---|---|---|
| Stage 4 unlocked | you will have 90 minutes in total for each puzzle | you have 90 minutes for all 4 pieces | one limit covers the four pieces of a picture |
| Stage 7 unlocked | There's no celebrating until all 4 pieces are solved | Solving one of the 4 pieces gets no fanfare. Fewer clues, but good luck! | the fanfare after each piece is gone, which leaves fewer clues |
| Quick Picross unlocked | Think fast and... | It's a little different! | this mode differs from the ones before it |
| Extra puzzle | Oh no! | But wait! | this stage has one more puzzle |
| Last extra puzzle | Only one more! | One for an ace! | one more for someone as good as you |
| Wario's Picross rules, and CONFIG | playing carefully | solve at your own pace | take your time, with no limit |
| How to Play | 3 boxes in a row then 1 box | 3 boxes in a row, a gap, then 1 box | the second group is apart from the first |

**Captions.** 36 of the 210 picture captions change. Some were misspelled or
wrong, such as "Pteranadon", "karate" for kung fu and "date" for an arranged
marriage meeting. Others lost a detail or a joke. Issun-boshi, Kintaro and
Momotaro keep their Japanese names, the way the translation already treats
Urashima Taro.

**Quick Picross.** Five of the 30 phrases were repeats of other phrases in the
same volume. The Japanese has 30 different ones, each a proverb or song that
turns into something else halfway. The new five are English jokes in that style
and not translations:

| Volume and phrase | Repeated | Now |
|---|---|---|
| 2-4 | A Lynx To The Past | Win some Lose sum |
| 2-5 | The Legend of Zed | The Wizard of Ahs |
| 2-6 | Thresher Island | Oh my gourd Merci |
| 3-5 | Alibaba in Wonderland | Newton saw the ape fall |
| 3-7 | A will is a dead giveaway | Is Mister Turtle at home |

[NOTES.md](NOTES.md) lists every change with the Japanese beside it, says what
each one rests on, and names the lines that are still uncertain. No native
speaker has reviewed them.

## Left as it was

- Wario 10-07 reads "Tylosteus", a rejected older name for Pachycephalosaurus. The
  right name is 105 pixels wide and the caption box holds 88.
- The ten captions of Wario stage 5 form one English sentence. In Japanese each
  is the reading of the kanji in its picture.

## How it was tested

`verify.py` runs both ROMs in PyBoy 2.8.1. It opens the tutorial, the Wario's
Picross rules, the extra-puzzle messages and all 20 stage-clear sequences, and
compares the pixels of every changed message with the game's font. It chisels
every letter of the five new phrases, and it draws all 36 changed captions on
the reveal screen of one Easy Picross puzzle. It also checks that the other 174 captions are the same, and
that the CONFIG screen differs only in that one line. Run with the unpatched
translation in both places, the checks for changed text fail.

The script jumps to most of these screens by writing to the game's memory, and
nobody has played the patched game from start to finish. It has not been
tested in Super Game Boy mode or on a cartridge.

## Building

```
python3 patch.py Picross2-English.gb -o "Picross 2 (Japan) (SGB Enhanced) [T-En by Zed v1.0] [Text fixes by thisJUSTin816 v1.0].gb" --ips Picross2-text-fixes.ips
python3 verify.py Picross2-English.gb "Picross 2 (Japan) (SGB Enhanced) [T-En by Zed v1.0] [Text fixes by thisJUSTin816 v1.0].gb"
```

`text.py` holds the old and new wording of everything the patch rewrites.
