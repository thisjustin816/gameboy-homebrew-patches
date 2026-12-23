"""Play two copies of Bubble Bobble Part 2 together and compare them: the patched ROM, and the same game with colors. On a Game Boy,
the second one has no colors."""
import bb2color
from sameboy import DOWN, FRAME, RAM, START, VRAM, buttons

HOOKS = (0x220, 0x21A)              # the VBlank handler, and the end of a frame's logic, which is where a slow frame ends too
TITLE, PLAYING = 0x387F, 0x390      # the game's current routine

# Times and interrupt state, the main loop's stack, and pointers to routines that Bubble Bobble DX moves
FREE = {0xBCA, 0xBCB, 0x102, 0x111, 0x112, 0x154, *range(0x16A, 0x16D), *range(0x3C2, 0x3EA), *range(0xC00, 0xCA0), *range(0xF00, 0xF80)}


def save(number):
    """The save memory after starting a stage."""
    world, stage = (number - 1) // 20 + 1, (number - 1) % 20 + 1
    left = 0x25 - stage & 0xFF
    password = ((stage >> 3) + world << 2 & 0xFF, world << 3 & 0xFF, stage + (left >> 2) & 0xFF, left)
    return bytes((0xB0, 0xB2, *password, sum(password) & 0xFF ^ 0xA5))


def ram(pair):
    """Differing addresses."""
    found = []
    for at in pair.differences(RAM, 0xF80).tolist():
        own, port = (int(machine.memory(RAM)[at]) for machine in pair.machines)
        attribute = at % 4 == 3 and at < 0xA0 or 0x301 <= at < 0x329
        if at not in FREE and not (attribute and own & 0xF0 == port & 0xF0):      # the low bits are the palette and the video memory bank
            found.append(f"${0xC000 + at:04X}")
    return found


def colored(machine):
    """The game keeps a palette for each background tile. Every cell of its two maps must have its tile's palette."""
    work, video = machine.memory(RAM), machine.memory(VRAM)
    for start, stop, table in ((0x1800, 0x1C00, 0x2100), (0x1C00, 0x1C14, 0x2300), (0x1C20, 0x1C34, 0x2300)):
        if (work[table + video[start:stop].astype(int)] != video[start + 0x2000:stop + 0x2000]).any():
            return False
    return True


def second_copies(pair, rom):
    """Mighta's tiles must have their second copy, and the attributes that show it."""
    art, changed = rom[5 * 0x4000 + bb2color.MIGHTA - 0x4000:], bb2color.mighta_changes(rom)
    drawn = {art[at:at + 16]: bytes(a ^ b for a, b in zip(art[at:at + 16], changed[at:at + 16])) for at in range(0, len(changed), 16)}
    video, entry = pair.port.memory(VRAM), bb2color.NUMBER["blue"] | bb2color.COPY
    for at in range(0x800, 0x1000, 16):
        copy = drawn.get(video[at:at + 16].tobytes())
        if copy and (video[0x2000 + at:0x2010 + at].tobytes() != copy or pair.port.memory(RAM)[0x1A80 + at // 32] != entry):
            return False
    return True


def start(pair, number):
    """Go from power on to a stage, with its password from the save."""
    def state():
        return pair.own.peek(0xC103) | pair.own.peek(0xC104) << 8

    pair.run()
    pair.step(0, 200)
    while state() != TITLE:
        pair.step(0)
    pair.step(0, 30)
    for keys, after in ((START, 40), (DOWN, 30), (START, 100), (START, 200), (START, 1)):
        pair.step(keys, 5)
        pair.step(0, after)
    while state() != PLAYING:
        pair.step(0)
    pair.step(0, 2, hook=1)
    for _ in range(4):
        behind = pair.own.peek(0xC109) - pair.port.peek(0xC109) & 0xFF
        if behind:
            pair.machines[behind < 128].run(1, 9 * FRAME)


def drawn(machine):
    """The sprites on the screen, without their palettes."""
    return sorted((y, x, tile, attribute & 0xF0) for y, x, tile, attribute in machine.sprites() if 0 < y < 160 and 0 < x < 168)


def play(pair, number, frames, rom, in_color=True):
    """Play a stage with random buttons. rom is the first copy's. Return how many frames of logic took each copy more than one VBlank.
    In color the second copy runs at double speed, so it has to be rid of nearly all of them. On a Game Boy it has to slow down where
    the first one does."""
    slow, uneven = [0, 0], 0
    for frame, keys in zip(range(frames), buttons(number - 1)):
        before = [machine.hook_hits(0) for machine in pair.machines]
        pair.step(keys, hook=1)
        taken = [machine.hook_hits(0) - count for machine, count in zip(pair.machines, before)]
        slow, uneven = [count + (blanks > 1) for count, blanks in zip(slow, taken)], uneven + (taken[0] != taken[1])
        for address in range(0xFF8A, 0xFF91):           # the button state, whichever VBlank read it
            pair.port.poke(address, pair.own.peek(address))
        wrong = ram(pair)
        if drawn(pair.own) != drawn(pair.port):
            wrong.append("sprites")
        if in_color and not pair.port.in_order():
            wrong.append("sprites out of order")
        if wrong:
            raise AssertionError(f"stage {number}, frame {frame}: {wrong[:8]}")
    if in_color and slow[1] > frames / 100 or not in_color and uneven > frames / 20:
        raise AssertionError(f"stage {number}: {slow} slow frames, and {uneven} that took a different time")
    if len(pair.differences(VRAM, 0x2000)):
        raise AssertionError(f"stage {number}: video memory differs")
    if in_color and not second_copies(pair, rom):
        raise AssertionError(f"stage {number}: a second copy of the graphics is missing")
    if in_color and not colored(pair.port):
        raise AssertionError(f"stage {number}: wrong palettes")
    return slow
