"""Play two copies of the first Bubble Bobble together and compare them: the patched ROM, and the same game with colors and
whole bubbles. On a Game Boy, the second one has no colors."""
from collections import Counter, deque

import numpy as np

import bb1color
from palettes import color
from sameboy import DOWN, OAM, OBJECT_COLORS, RAM, START, VRAM, A, buttons

HOOKS = (0xCB8, 0xC78)              # the end of the VBlank handler, and where it draws the queued tiles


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


def sprites(machine):
    return machine.memory(OAM)[:160].reshape(-1, 4).tolist()


def visible(table):
    return [tuple(sprite) for sprite in table if 0 < sprite[0] < 160 and 0 < sprite[1] < 168]


def sprite_problem(pair, listed, characters):
    """The game lists its characters, then the two halves of each bubble. Every character must be drawn, and every bubble whole
    unless there is no place for it. Returns what is wrong and how many bubbles were left out."""
    drawn = Counter((y, x, tile, attribute & 0xF0) for y, x, tile, attribute in visible(sprites(pair.port)))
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


def in_order(machine):
    """A Game Boy Color puts the first sprite of the list on top, where a Game Boy puts the leftmost. So the list must go from
    left to right, unless a line has more sprites than the LCD draws. Then the game's order decides which ones it drops."""
    listed = [(y, x) for y, x, *_ in sprites(machine) if 0 < y < 160]
    lines = Counter(line for y, _ in listed for line in range(y, y + 16))
    across = [x for _, x in listed]
    return across == sorted(across) or max(lines.values()) > 10


def colored(machine):
    """Every cell of the two background maps must have its tile's palette, and the object palettes must be the ones listed."""
    video, scene = machine.memory(VRAM), int(machine.memory(RAM)[bb1color.SCENE - 0xC000])
    table = np.frombuffer(TILES, np.uint8)[scene * 256:][:256]
    if (table[video[0x1800:0x2000]] != video[0x3800:0x4000]).any():
        return False
    if machine.peek(0xFF48) != 0xE4 or machine.peek(0xFF49) != 0xE4:        # fading
        return True
    objects = machine.memory(OBJECT_COLORS)[:64].view("<u2").reshape(8, 4)[:, 1:].tolist()
    return objects[:7] == OBJECTS[:7] and objects[7] in OBJECTS[7:]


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


def play(pair, number, frames, in_color=True):
    """Play a round with random buttons. Return how many bubbles were left out of a frame."""
    for machine in pair.machines:
        machine.sound()
    lists, waited, characters = deque(maxlen=4), 0, 18 if number % 25 else BOSS_CHARACTERS
    for frame, keys in zip(range(frames), buttons(number)):
        pair.step(keys)
        wrong = ram(pair)
        if frame and set(pair.differences(VRAM, 0x2000).tolist()) - REGISTER_TILES:
            wrong.append("video memory")
        lists.append(pair.own.memory(RAM)[0x100:0x1F8].reshape(-1, 4).tolist())
        # The picture comes from the list of two frames before, or an older one after a slow frame: the one that the game used
        used = [listed for listed in lists if {*visible(sprites(pair.own))} <= {*visible(listed)}] if frame > 2 else []
        results = [sprite_problem(pair, listed, characters) for listed in used]
        if frame > 2 and not any(not problem for problem, _ in results):
            wrong += [problem for problem, _ in results] or ["no list for the sprites"]
        waited += min((left_out for _, left_out in results), default=0)
        if in_color and not colored(pair.port):
            wrong.append("wrong palettes")
        if in_color and not in_order(pair.port):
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


def columns(pair):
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
        if any(video[address - 0x8000] != tile for address, tile in tiles.items()) or len(pair.differences(VRAM, 0x2000)):
            raise AssertionError(f"frame {frame}: tiles are missing")
    if not late:
        raise AssertionError("no column was drawn late, so this checked nothing")
    return late
