# Catrap: automatic save and editor fixes

Catrap saves your campaign progress when you clear a round or enter a valid
campaign password. You can still read and enter passwords. The patch also
fixes two bugs that could overwrite a custom level in the editor.

- Game: Catrap (USA), 32 KB
- Stock md5: `5a75fe8de54e4cbd09cae23f050f6965`
- Patch: `Catrap-autosave.ips`

Apply the IPS to a copy of the original USA Game Boy release with
[Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) or Floating IPS.
The ROM stays 32 KB. Use a cartridge or emulator that supports MBC1 with
8 KB of battery-backed RAM and keeps the save between sessions.

## What gets saved

The game loads your cleared rounds and next round when it starts. Opening
a round in ROUND SELECT, restarting it or leaving it unfinished won't replace
your saved progress. Entering a campaign password **does** replace it.
Enter `0000` on the campaign password screen to start over.

The game writes two copies in turn and checks them on startup. If one copy
is damaged, it restores the other. Keep using editor passwords for custom
levels. Those levels aren't part of the campaign save.

## Editor passwords

- After you cancel password entry and leave the editor, the main menu accepts
  campaign passwords again. The original game could send them to an editor slot.
- The editor checks the entire level before replacing a slot. Malformed or
  truncated codes could pass the original checksum and overwrite a level.
  The original 60-character input limit still applies.

## Build and test

Initialize the [shared scripts](../README.md#shared-scripts) and put RGBDS
on your PATH. The builder uses Python 3 and RGBDS 0.9.0. Run these commands
from this folder with fresh output names.

```sh
python3 patch.py "Catrap (USA).gb" -o "Catrap (USA) [Automatic save and editor fixes by thisJUSTin816 v1.0].gb" --ips rebuilt.ips
python3 verify.py
```

The second command checks the assembly and hooks against the released IPS.
With PyBoy installed, pass the two ROMs to check the full rebuild, play the
editor cases and restart with a disposable save.

```sh
python3 verify.py "Catrap (USA).gb" "Catrap (USA) [Automatic save and editor fixes by thisJUSTin816 v1.0].gb"
```

The patch was tested in PyBoy and the SameBoy bridge used by Press Any.
Tests covered 742 cold restarts during saves, 127 malformed editor codes and
126 valid codes from the original game. The tests entered 123 valid codes
through the controls. Three synthetic codes exceeded the input limit and
were tested directly in the input buffer.

The corrected startup check has only run in emulation.
A player tested an earlier build on an EverDrive. Testing did not cover a
full 100-round playthrough

Catrap is the USA Game Boy release of Pitman, published by Asmik.
This unofficial patch is by thisJUSTin816.
