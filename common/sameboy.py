"""Run ROMs in SameBoy's core."""
import ctypes
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np

RIGHT, LEFT, UP, DOWN, A, B, SELECT, START = (1 << bit for bit in range(8))
RAM, CART, VRAM, OAM, OBJECT_COLORS = 1, 2, 3, 7, 9           # GB_direct_access_t
FRAME = 70224


def compile_core(sameboy, work):
    """Prepare Machine. sameboy is a SameBoy 1.0.5 source folder in which `make bootroms` has run."""
    sameboy = sameboy.resolve()
    flags = ["-std=gnu11", "-D_GNU_SOURCE", "-DGB_INTERNAL", '-DGB_VERSION="1.0.5"', '-DGB_COPYRIGHT_YEAR="2026"', "-O2", "-fPIC", "-w", f"-I{sameboy}"]
    jobs = []
    for source in [Path(__file__).with_name("emulator.c"), *sorted((sameboy / "Core").glob("*.c"))]:
        jobs.append(subprocess.Popen(["clang", *flags, "-c", str(source), "-o", str(work / f"{source.stem}.o")]))
    if any(job.wait() for job in jobs):
        sys.exit("SameBoy's core did not compile")
    objects = [str(path) for path in work.glob("*.o")]
    subprocess.run(["clang", "-shared", *objects, "-lm", "-o", str(work / "core.so")], check=True)
    core = ctypes.CDLL(str(work / "core.so"))
    pointer, number, long = ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint64
    for name, result, *arguments in (
            ("open_machine", pointer, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_int), ("close_machine", None, pointer),
            ("add_hook", ctypes.c_int, pointer, number), ("hook_hits", number, pointer, ctypes.c_int), ("dots", long, pointer),
            ("clock_bank", None, pointer, number), ("restart_div", None, pointer), ("pixels", pointer, pointer), ("run", ctypes.c_int, pointer, ctypes.c_int, number),
            ("press", None, pointer, ctypes.c_int), ("peek", ctypes.c_uint8, pointer, ctypes.c_uint16),
            ("poke", None, pointer, ctypes.c_uint16, ctypes.c_uint8), ("memory", pointer, pointer, ctypes.c_int, pointer), ("take_sound", number, pointer, pointer)):
        function = getattr(core, name)
        function.restype, function.argtypes = result, arguments
    Machine.core = core
    Machine.boot = {color: (sameboy / f"build/bin/BootROMs/{name}_boot{'_fast' * color}.bin").read_bytes() for color, name in ((True, "cgb"), (False, "dmg"))}


class Machine:
    core, boot = None, {}

    def __init__(self, rom, save=b"", at=0, color=True):
        self.handle = self.core.open_machine(rom, len(rom), self.boot[color], len(self.boot[color]), color)
        cart = self.memory(CART)
        cart[:] = 0xFF
        cart[at:at + len(save)] = np.frombuffer(save, np.uint8)
        self.core.restart_div(self.handle)

    def __getattr__(self, name):
        function = getattr(self.core, name)
        return lambda *arguments: function(self.handle, *arguments)

    def memory(self, kind):
        """A live view of one of the machine's memories."""
        size = ctypes.c_size_t()
        address = self.core.memory(self.handle, kind, ctypes.byref(size))
        return np.ctypeslib.as_array(ctypes.cast(address, ctypes.POINTER(ctypes.c_uint8)), (size.value,))

    def sprites(self):
        """The LCD's sprites: Y, X, tile and attribute."""
        return self.memory(OAM)[:160].reshape(-1, 4).tolist()

    def in_order(self):
        """A Game Boy Color puts the first sprite of the list on top, where a Game Boy puts the leftmost. So the list must go from
        left to right, unless a line has more sprites than the LCD draws. Then the game's order decides which ones it drops."""
        listed = [(y, x) for y, x, *_ in self.sprites() if 0 < y < 160]
        lines = Counter(line for y, _ in listed for line in range(y, y + 16))
        across = [x for _, x in listed]
        return across == sorted(across) or max(lines.values()) > 10

    def sound(self):
        out = np.zeros(16384, np.uint32)
        return out[:self.core.take_sound(self.handle, out.ctypes.data)]

    def screen(self):
        return np.ctypeslib.as_array(ctypes.cast(self.core.pixels(self.handle), ctypes.POINTER(ctypes.c_uint32)), (144 * 160,)).copy()

    def hold(self, keys, frames):
        self.press(keys)
        self.run(-1, frames * FRAME)


def buttons(seed):
    """Random play: one choice every 12 frames, with the buttons let go for the last four."""
    choose, keys = random.Random(seed), 0
    while True:
        for frame in range(12):
            if frame == 0:
                keys = choose.choice((LEFT, RIGHT)) if choose.random() < 0.75 else 0
                keys |= A if choose.random() < 0.4 else 0
                keys |= B if choose.random() < 0.5 else 0
                keys |= choose.choice((UP, DOWN)) if choose.random() < 0.1 else 0
            if frame == 8:
                keys &= ~(A | B)
            yield keys


class Pair:
    """Two machines that play the same game with the same buttons and the same random numbers. hooks: ROM offsets for each, which
    run and step can stop at."""

    def __init__(self, own, port, hooks):
        self.own, self.port = self.machines = own, port
        for machine, offsets in zip(self.machines, hooks):
            for offset in offsets:
                machine.add_hook(offset)
            machine.restart_div()

    def run(self, hook=0, frames=300):
        return all([machine.run(hook, frames * FRAME) for machine in self.machines])

    def step(self, keys, count=1, hook=0):
        for _ in range(count):
            for machine in self.machines:
                machine.press(keys)
            if not self.run(hook):
                raise AssertionError("one of the games stopped")

    def differences(self, kind, size=None):
        own, port = (machine.memory(kind)[:size] for machine in self.machines)
        return np.nonzero(own != port)[0]

    def close(self):
        for machine in self.machines:
            machine.close_machine()
