"""Play two copies of Bubble Bobble Part 2 together and compare them: the patched ROM, and the same game with colors. On a Game Boy,
the second one has no colors."""
from sameboy import DOWN, FRAME, RAM, START, VRAM, buttons

HOOKS = (0x220, 0x21A)              # the VBlank handler, and the end of a frame's logic, which is where a slow frame ends too
TITLE, PLAYING = 0x387F, 0x390      # the game's current routine

# Times and interrupt state, the main loop's stack, and pointers to routines that the collection moves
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
        if at not in FREE and not (attribute and own & 0xF8 == port & 0xF8):      # the low bits are the color palette
            found.append(f"${0xC000 + at:04X}")
    return found


def colored(machine):
    """The game keeps a palette for each background tile. Every cell of its two maps must have its tile's palette."""
    work, video = machine.memory(RAM), machine.memory(VRAM)
    for start, stop, table in ((0x1800, 0x1C00, 0x2100), (0x1C00, 0x1C14, 0x2300), (0x1C20, 0x1C34, 0x2300)):
        if (work[table + video[start:stop].astype(int)] != video[start + 0x2000:stop + 0x2000]).any():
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


def play(pair, number, frames, in_color=True, ordered=True):
    """Play a stage with random buttons. Return how many frames of logic took the second copy a VBlank less, and one more. ordered:
    check the order of its sprites."""
    faster = slower = 0
    for frame, keys in zip(range(frames), buttons(number - 1)):
        before = [machine.hook_hits(0) for machine in pair.machines]
        pair.step(keys, hook=1)
        own, port = (machine.hook_hits(0) - count for machine, count in zip(pair.machines, before))
        faster, slower = faster + (port < own), slower + (port > own)
        for address in range(0xFF8A, 0xFF91):           # the button state, whichever VBlank read it
            pair.port.poke(address, pair.own.peek(address))
        wrong = ram(pair)
        if drawn(pair.own) != drawn(pair.port):
            wrong.append("sprites")
        if in_color and ordered and not pair.port.in_order():
            wrong.append("sprites out of order")
        if wrong:
            raise AssertionError(f"stage {number}, frame {frame}: {wrong[:8]}")
    if faster + slower > frames / 20:
        raise AssertionError(f"stage {number}: the speed differs in {faster + slower} frames")
    if len(pair.differences(VRAM, 0x2000)):
        raise AssertionError(f"stage {number}: video memory differs")
    if in_color and not colored(pair.port):
        raise AssertionError(f"stage {number}: wrong palettes")
    return faster, slower
