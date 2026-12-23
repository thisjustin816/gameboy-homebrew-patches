"""Play two copies of the first Bubble Bobble together and compare them: the patched ROM, and the same game with colors and
whole bubbles. On a Game Boy, the second one has no colors."""
from collections import Counter, deque

import numpy as np

import bb1art
import bb1color
from palettes import color
from sameboy import DOWN, OBJECT_COLORS, RAM, START, VRAM, A, buttons

HOOKS = (0xCB8, 0xC78)              # the end of the VBlank handler, and where it draws the queued tiles
COLOR_HOOKS = (0xCB9, 0xC78)        # the same in the color patch, which has one more call at the end


def ram(pair):
    """Differing addresses, without the game's stack, its saved bank numbers and the sprites being drawn."""
    found = []
    for at in pair.differences(RAM, 0x2000).tolist():
        own, port = (int(machine.memory(RAM)[at]) for machine in pair.machines)
        # The sprite table and its colors, the stacks and a time stamp are the port's own
        if at < 0xA0 or 0xC00 <= at < 0xD00 or at >= 0x1E00 or at in (0xA8, 0xA9) or port == own | 0x40 and 1 <= own < 0x40:
            continue
        found.append(f"${0xC000 + at:04X}")
    return found


# Round 26 loads two tiles from $FF41 on, so they hold hardware registers: the LCD's mode and line, the sprite copy's address, and
# two that a Game Boy lacks.
REGISTER_TILES = {0x700, 0x703, 0x705, 0x70C, 0x715}
BOSS_CHARACTERS = 20
TILES = bytes(bb1color.tile_palettes())
OBJECTS = [[color(rgb) for rgb in palette] for palette in bb1color.OBJECTS.values()]


def redrawn(rom):
    """{a sprite tile of the game's own: what bb1art.py makes of it, which depends on where it is}"""
    drawn, tiles = bb1art.redraw(rom, bb1color.SPRITES), {}
    listed = [(start, start + size) for start, size, *_ in bb1color.SPRITES]
    for start, end in (*bb1art.REGIONS, *listed):
        for at in range(start, end, 16):
            tiles.setdefault(rom[at:at + 16], set()).add(drawn[at:at + 16])
    return tiles


def wrong_tiles(pair, tiles):
    """Places in video memory that differ from the first copy's, apart from the sprites that are redrawn. A redrawn sprite must not
    have the original graphics, and the background must not use a redrawn one."""
    own, port = (machine.memory(VRAM)[:0x2000] for machine in pair.machines)
    wrong = set((np.nonzero(own[0x1800:] != port[0x1800:])[0] + 0x1800).tolist())
    shown = {tile * 16 if tile > 127 or pair.own.peek(0xFF40) & 16 else 0x1000 + tile * 16 for tile in set(own[0x1800:].tolist())}
    own, port = own[:0x1800].tobytes(), port[:0x1800].tobytes()
    for at in range(0, 0x1800, 16):
        before, after = own[at:at + 16], port[at:at + 16]
        if after != before and at in shown or after not in tiles.get(before, {before}) and at < 0x1000:
            wrong |= {at + byte for byte in range(16) if before[byte] != after[byte]} - REGISTER_TILES if after != before else {at}
        elif after != before and after not in tiles.get(before, ()):
            wrong.add(at)
    return wrong


def visible(table):
    return [tuple(sprite) for sprite in table if 0 < sprite[0] < 160 and 0 < sprite[1] < 168]


def sprite_problem(pair, listed, characters):
    """The game lists its characters, then the two halves of each bubble. Every character must be drawn, and every bubble whole
    unless there is no place for it. Returns what is wrong and how many bubbles were left out."""
    drawn = Counter((y, x, tile, attribute & 0xF0) for y, x, tile, attribute in visible(pair.port.sprites()))
    placed = [sprite for sprite in listed[:characters] if characters != BOSS_CHARACTERS or sprite[2] != bb1color.BLANK]
    drawn.subtract(visible(placed))
    if min(drawn.values(), default=0) < 0:
        return "a character is missing", 0
    missing = []
    for at in range(characters, len(listed), 2):
        halves = listed[at:at + 2]
        if all(drawn[half] > 0 for half in visible(halves)):
            drawn.subtract(visible(halves))
            placed += halves
        else:
            missing.append([half for half in halves if 0 < half[0] < 160])
    placed = [y for y, *_ in placed if 0 < y < 160]
    lines = Counter(line for y in placed for line in range(y, y + 16))
    for halves in missing:
        full = any(lines[line] + len(halves) > 10 for y, *_ in halves for line in range(y, y + 16))
        if not full and len(placed) + len(halves) <= 40:
            return "a bubble is missing for no reason", len(missing)
    return "half a bubble" if sum(drawn.values()) else "", len(missing)


def colored(machine):
    """Every cell of the two background maps must have its tile's palette, and the object palettes must be the ones listed."""
    video, scene = machine.memory(VRAM), int(machine.memory(RAM)[bb1color.SCENE - 0xC000])
    table = np.frombuffer(TILES, np.uint8)[scene * 256:][:256]
    if (table[video[0x1800:0x2000]] != video[0x3800:0x4000]).any():
        return False
    if machine.peek(0xFF48) != 0xE4 or machine.peek(0xFF49) not in (0xE4, 0xD8):        # fading
        return True
    objects = machine.memory(OBJECT_COLORS)[:64].view("<u2").reshape(8, 4)[:, 1:].tolist()
    last = objects[7]
    if machine.peek(0xFF49) == 0xD8 and last != OBJECTS[7]:                 # a boss, with two shades swapped
        last = [last[1], last[0], last[2]]
    return objects[:7] == OBJECTS[:7] and last in OBJECTS[7:]


def save(number):
    """The save memory after starting a round."""
    return bytes((0xB0, 0xB1, number - 1, 0, number - 1 ^ 0xA5))


def start(pair, number):
    """Go from power on to a round, with its password from the save."""
    pair.run()
    for keys, frames in (*((0, 55), (START, 5)) * 11, (0, 55), (DOWN, 5), (0, 30), (START, 5), (0, 490), (A, 4), (0, 150), (START, 5), (0, 150)):
        pair.step(keys, frames)
    if [machine.peek(0xC200) for machine in pair.machines] != [number - 1] * 2:
        raise AssertionError(f"round {number} did not start")


def length(number, frames):
    """How long to play a round: a boss takes more than 300 frames to come."""
    return frames if number % 25 else max(frames, 600)


def play(pair, number, frames, tiles=None):
    """Play a round with random buttons. tiles is from redrawn, or None on a Game Boy. Return how many bubbles were left out of a
    frame."""
    in_color = tiles is not None
    for machine in pair.machines:
        machine.sound()
    lists, waited, characters = deque(maxlen=4), 0, 18 if number % 25 else BOSS_CHARACTERS
    for frame, keys in zip(range(frames), buttons(number)):
        pair.step(keys)
        wrong = ram(pair)
        if frame and wrong_tiles(pair, tiles or {}):
            wrong.append("video memory")
        lists.append(pair.own.memory(RAM)[0x100:0x1F8].reshape(-1, 4).tolist())
        # The picture comes from the list of two frames before, or an older one after a slow frame: the one that the game used
        used = [listed for listed in lists if {*visible(pair.own.sprites())} <= {*visible(listed)}] if frame > 2 else []
        results = [sprite_problem(pair, listed, characters) for listed in used]
        if frame > 2 and not any(not problem for problem, _ in results):
            wrong += [problem for problem, _ in results] or ["no list for the sprites"]
        waited += min((left_out for _, left_out in results), default=0)
        if in_color and not colored(pair.port):
            wrong.append("wrong palettes")
        if in_color and not pair.port.in_order():
            wrong.append("sprites out of order")
        if not np.array_equal(pair.own.sound(), pair.port.sound()):
            wrong.append("sound")
        if wrong:
            raise AssertionError(f"round {number}, frame {frame}: {wrong[:8]}")
    return waited


def queued_tiles(machine):
    """What the game is about to write to video memory: {address: tile}."""
    queue, at, tiles = machine.memory(RAM)[0x1D00:0x1E00].tolist(), 0, {}
    while queue[at]:
        count, target = queue[at], queue[at + 1] | queue[at + 2] << 8
        for tile in queue[at + 3:at + 3 + count]:
            tiles[target] = tile
            target += 1
        at += 3 + count
    return tiles


def columns(pair, redrawn_tiles=None):
    """Item effect 37 makes the game draw a full column of tiles late in VBlank. Every tile must reach video memory. Returns how
    many full columns the first copy draws late."""
    late = 0
    for frame, keys in zip(range(300), buttons(37)):
        if frame == 60:
            for machine in pair.machines:
                machine.poke(0xC881, 37)
                machine.poke(0xC880, machine.peek(0xC880) | 1)
        pair.step(keys, hook=1)
        tiles, line = queued_tiles(pair.port), pair.own.peek(0xFF44)
        late += len(tiles) == 32 and line not in range(144, 148)
        pair.run()
        video = pair.port.memory(VRAM)
        if any(video[address - 0x8000] != tile for address, tile in tiles.items()) or wrong_tiles(pair, redrawn_tiles or {}):
            raise AssertionError(f"frame {frame}: tiles are missing")
    if not late:
        raise AssertionError("no column was drawn late, so this checked nothing")
    return late
