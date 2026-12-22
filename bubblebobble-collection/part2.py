"""Bubble Bobble Part 2 for the collection: the game's own code, moved to other ROM banks.

The game was written for an MBC1 cartridge with its fixed bank at $0000, which belongs to Classic here. The routines that run
most often go to the free part of $0000-$3FFF. The rest runs at $4000 from a copy of the fixed bank, and calls between the
two switch banks on the way (part2_host.asm). part2_map.py says which routine goes where."""
import re

import bb2color
import part2_map as at
from rgbds import assemble
from tools import BANK, HERE, LENGTH

MD5 = "f2ef3b62b6859cc89bbb8494bb4057b2"
FIRST_BANK = 0x60                   # the game's banks 0-8 are ROM banks $60-$68
ORDER_BANK = FIRST_BANK + 9         # sprite ordering
COLOR_BANK = FIRST_BANK + 11        # palettes
ORIGIN, LIMIT = 0x1F78, 0x3E00      # its part of $0000-$3FFF
BURN = 101                          # see part2_sprites.asm

JUMPS = {0xC3, 0xC2, 0xCA, 0xD2, 0xDA, 0xCD, 0xC4, 0xCC, 0xD4, 0xDC}    # JP and CALL
SHORT_JUMPS = {0x18: "jr", 0x20: "jr nz,", 0x28: "jr z,", 0x30: "jr nc,", 0x38: "jr c,"}
LONG_JUMP = {0x18: 0xC3, 0x20: 0xC2, 0x28: 0xCA, 0x30: 0xD2, 0x38: 0xDA}
RESTARTS = {0xC7, 0xCF, 0xD7, 0xDF, 0xE7, 0xEF, 0xF7, 0xFF}
JP_HL, LD_BANK = 0xE9, 0xEA         # LD_BANK: LD [nn],A, a bank switch when nn is $2100

# Tables in the fixed bank that kept or switched-bank code reads: address, length
TABLES = {0x0687: 16, 0x11B0: 7, 0x0D8A: 0x0DA7 - 0x0D8A, 0x1F06: 20, 0x1F35: 52, 0x1FFF: 4, 0x2158: 16, 0x2322: 4, 0x2396: 2,
          0x2858: 31, 0x2953: 80, 0x303A: 28, 0x324F: 10, 0x3C35: 7, 0x3EBF: 8, 0x3F0D: 10}
TASK_TABLE, POINTER_TABLE = 0x2158, 0x1F35
# Instructions that load the address of such a table, or of a routine; the last kind is read by a switched bank
DATA_POINTERS = {0x0665, 0x08B3, 0x09DF, 0x0D49, 0x1F21, 0x217A, 0x21A7, 0x21F2, 0x223B, 0x227B, 0x22A8, 0x22E0, 0x230D,
                 0x2361, 0x24A6, 0x281C, 0x28CF, 0x28D7, 0x300E, 0x3236, 0x3E42, 0x3F03, 0x214B}
CODE_POINTERS = {0x01FF, 0x1D12, 0x1DAA, 0x1E1A, 0x2147}
SHARED_POINTERS = {0x1EB6, 0x3BCC, 0x117E}
UPPER_CODE_POINTERS = (0x4000 + 0x2515, 0x4000 + 0x2CA1)
STAGE_OBJECT_STARTS = ((0x408E, 0x1D95), (0x4090, 0x1E12))      # the two fixed-bank entries of the table at 1:$4051
# Routines that need more room than they had: placed elsewhere in the copy
MOVED = (0x0839, 0x095F, 0x09BB, 0x0DA7, 0x0DE2, 0x1E3E, 0x1116, 0x329C)

MAP_WRITES = 0x02CF, 0x02F5, 0x0314, 0x031A      # calls to the map writer at $3FB8 in the VBlank handler
STUBS = 0x2E94, 0x2F22              # scene tables: data for the copied code
CALL_JP_HL = 0x020F, 0x2E8B         # JP HL that can go to either bank
LOAD_POINTER = 0x2E76, 0x2E81       # LD A,[HL+] / LD H,[HL] / LD L,A through either bank
BANK_IN_A = 0x01A5, 0x01FC, 0x02AB, 0x023A, 0x038C      # bank switches after which A is not used

PLAYFIELD_LOOKUP = """    ld a,[$C634]
    ld e,a
    and 7
    ld [$C637],a
    ld a,e
    and $F8
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    ld a,[$C635]
    rrca
    rrca
    rrca
    and $1F
    add l
    ld l,a
    ld [$C625],a
    ld a,h
    ld [$C626],a
    ld de,$C67C
    add hl,de
    ld a,[hl]
    ld [$C636],a
    ret"""
# On the original cartridge a write through a bad pointer below $8000 did nothing here. An MBC5 would change its banks.
SAFE_VRAM = """    ld b,a
    res 7,b
    res 6,b
    inc b
    bit 7,h
    jr nz,.vram
    ld h,$A0             ; closed SRAM
.vram:"""


def expect(rom, address, original):
    original = bytes.fromhex(original)
    if rom[address:address + len(original)] != original:
        raise ValueError(f"unexpected bytes at ${address:05X}")


def word(data, address):
    return data[address] | data[address + 1] << 8


def set_word(data, address, value):
    data[address:address + 2] = value.to_bytes(2, "little")


def db(data):
    return "    db " + ",".join(f"${value:02X}" for value in data)


def object_attributes(rom):
    """Leave room for a Game Boy Color palette number in the sprite lists' attributes."""
    rom = bytearray(rom)
    # The sprite table builder ORs these four lists' attributes in unmasked: drop the low bits the original masks off.
    for address in (0x5A26, 0x5A30, 0x5A3A, 0x5A44):
        for offset in (5, 9):
            entry = 6 * BANK + address - 0x4000 + offset
            if rom[entry] not in (0x10, 0x30):
                raise ValueError(f"unexpected sprite attribute at ${entry:05X}")
            rom[entry] &= 0xE0
    return bytes(rom)


class Port:
    def __init__(self, rom, color):
        self.rom, self.color = object_attributes(rom), color
        self.routines, self.kept, self.hot = [], set(), set()
        for group, kept, hot in ((at.KEPT_HOT, 1, 1), (at.KEPT_COLD, 1, 0), (at.COPIED, 0, 0)):
            self.add([(run,) for run in group], kept, hot)
        self.add(at.KEPT_HOT_SPLIT, 1, 1)
        self.add(at.COPIED_SPLIT, 0, 0)
        self.routines.sort()
        self.owner = {address: routine[0] for routine in self.routines for address in routine}
        self.code = {routine[0]: routine for routine in self.routines}
        self.moved = {self.owner[address] for address in MOVED}
        self.long_jumps = set()     # short jumps that no longer reach

    def add(self, routines, kept, hot):
        for runs in routines:
            code = []
            for start, end in runs:
                while start < end:
                    code.append(start)
                    start += LENGTH[self.rom[start]]
            self.routines.append(code)
            if kept:
                self.kept.add(code[0])
            if hot:
                self.hot.add(code[0])

    def is_kept(self, address):
        return self.owner[address] in self.kept

    def decode(self, address):
        """(opcode, length, absolute operand or target)"""
        op = self.rom[address]
        length = LENGTH[op]
        operand = None
        if length == 3:
            operand = word(self.rom, address + 1)
        elif op in SHORT_JUMPS:
            place = address if address < BANK else BANK + address % BANK
            operand = place + 2 + (self.rom[address + 1] ^ 0x80) - 0x80 & 0xFFFF
        return op, length, operand

    # Names for fixed-bank code and data as kept or switched-bank code sees them

    def routine(self, address):
        if self.is_kept(address):
            return f"R_{address:04X}"
        self.to_copy.add(address)
        return f"T_{address:04X}"

    def table(self, address):
        for start, length in TABLES.items():
            if start <= address < start + length:
                self.tables.add(start)
                return f"D_{start:04X}+{address - start}"
        raise ValueError(f"no table at ${address:04X}")

    def bank_switch(self, address, routine):
        """LD [$2100],A: the game's bank number plus FIRST_BANK."""
        rom, lines = self.rom, []
        number = None
        if address - 2 in routine and rom[address - 2] == 0x3E:
            number = rom[address - 1]
        elif address - 3 in routine and address - 5 in routine and rom[address - 3:address] == b"\xea\x73\xce" and rom[address - 5] == 0x3E:
            number = rom[address - 4]
        if address in BANK_IN_A:
            lines.append("    set 5,a\n    set 6,a\n    ld [ROMB],a")
        elif number is not None and routine[0] in self.hot:
            lines.append(f"    ld a,V0|{number}\n    ld [ROMB],a")
            if rom[address + 3] not in (0x3E, 0xFA, 0xF0, 0xAF, 0x7E, 0x2A, 0x1A):      # the next instruction does not load A
                lines.append(f"    ld a,{number}")
        else:
            lines.append("    call bb2_setb")
        return lines

    def replaced(self, address):
        """(source, first original address after it) where kept code differs from the original, or None."""
        rom = self.rom
        if address == 0x02BB:
            return "    call bb2_graphics", address + self.decode(address)[1]
        if address in MAP_WRITES:
            expect(rom, address, "cdb83f")
            return "    call bb2_packet", address + 3
        if address == 0x035C:       # the end of the routine that draws blocks of 2x2 tiles
            expect(rom, address, "c9")
            return "    jp bb2_blocks", address + 1
        if address == 0x3F7C:
            expect(rom, address, "f044fe9120fa")
            return "    call bb2_wait_off", address + 6
        if address == 0x3FBE:
            expect(rom, address, "f5e63f4704f1")
            return SAFE_VRAM, address + 6
        if address == 0x2398:       # about 16 times a frame: the same results, 10 cycles less each
            expect(rom, address, "2600fa34c6e6f8cb27cb14cb27cb146ffa35c6cb3fcb3fcb3f856fea25c67cea26c63e7c5f3ec657197eea36c6fa34c6e607ea37c6c9")
            return PLAYFIELD_LOOKUP, 0x23CE
        if address == 0x0211:
            expect(rom, address, "ea72ce")
            return "    call bb2_logic_done", address + 3
        if address in LOAD_POINTER:
            return "    call bb2_peekw", address + 3
        return None

    def kept_source(self, routine):
        """RGBDS source of one routine in $0000-$3FFF."""
        lines, follows, resume = [], None, 0
        for address in routine:
            if address < resume:
                continue
            op, length, operand = self.decode(address)
            if address != follows:
                lines.append(f"; ${address:04X}")
            lines.append(f"R_{address:04X}:")
            follows = address + length
            if address == 0x01A9:
                lines.append("    call bb2_frame\n    ld a,EVEN\n.even:\n    dec a\n    jr nz,.even    ; evens the frame time out with the original")
            if address == 0x0279:
                lines.append("    ldh a,[MODE]\n    and a\n    jr z,.nomode\n    ld [ROMB],a\n.nomode:")
            change = self.replaced(address)
            if change:
                source, resume = change
                lines.append(source)
                follows = resume
            elif op in SHORT_JUMPS and address in self.long_jumps:
                lines.append(f"    db ${LONG_JUMP[op]:02X}\n    dw R_{operand:04X}")
            elif op in SHORT_JUMPS:
                lines.append(f"    db ${op:02X},R_{operand:04X}-@-1 ; JR {address:04X} {operand:04X}")
            elif op in JUMPS and operand < BANK:
                lines.append(f"    db ${op:02X}\n    dw {self.routine(operand)}")
            elif op in RESTARTS:
                lines.append(f"    call {self.routine(op & 0x38)}")
            elif op == LD_BANK and operand == 0x2100:
                lines += self.bank_switch(address, routine)
            elif address in CALL_JP_HL:
                lines.append("    jp bb2_jphl")
            elif address in DATA_POINTERS or address in SHARED_POINTERS:
                lines.append(f"    db ${op:02X}\n    dw {self.table(operand)}")
            elif address in CODE_POINTERS:
                lines.append(f"    db ${op:02X}\n    dw {self.routine(operand)}")
            else:
                lines.append(db(self.rom[address:address + length]))
        return lines

    # The copy of the fixed bank at $4000

    def from_copy(self, address):
        """What copied code calls for this address: a number, or the kind and address of a small piece that gets it there."""
        if address >= BANK:
            kind = "X"              # the game's own switched bank
        elif self.owner[address] in self.moved:
            return "M", address
        elif self.is_kept(address):
            kind = "W"
        else:
            return address + BANK
        self.from_copy_pieces.add((kind, address))
        return kind, address

    def moved_source(self, routine):
        lines = []
        for address in routine:
            op, length, operand = self.decode(address)
            lines.append(f"M_{address:04X}:")
            if op in SHORT_JUMPS:
                lines.append(f"    {SHORT_JUMPS[op]} M_{operand:04X}")
            elif op in JUMPS and operand < 2 * BANK:
                target = self.from_copy(operand)
                target = f"{target[0]}_{target[1]:04X}" if isinstance(target, tuple) else f"${target:04X}"
                lines.append(f"    db ${op:02X}\n    dw {target}")
            elif op == LD_BANK and operand == 0x2100:
                pass
            elif address in at.UPPER_READS and op == 0x1A:
                lines.append("    call bb2_peek_de")
            elif address in at.UPPER_READS:
                lines.append("    call bb2_peek_hl" + {0x2A: "\n    inc hl", 0x7E: "", 0x56: "\n    ld d,a", 0x5E: "\n    ld e,a"}[op])
            elif address in DATA_POINTERS:
                lines.append(f"    db ${op:02X}\n    dw ${operand + BANK:04X}")
            elif op in RESTARTS or op == JP_HL or address in CODE_POINTERS or address in SHARED_POINTERS:
                raise ValueError(f"cannot move ${address:04X}")
            else:
                lines.append(db(self.rom[address:address + length]))
        return "\n".join(lines)

    def generate(self):
        """Fill in self.source (kept code), self.copy (the copied bank) and the references to fix once addresses are known."""
        rom = self.rom
        self.to_copy, self.from_copy_pieces, self.tables = set(), set(), set()
        self.copy, self.copy_fixes, self.moved_sources = bytearray(rom[:BANK]), [], {}
        lines = [f"DEF EVEN EQU 1\nDEF BURN EQU {BURN}"]
        lines += [f"DEF {name} EQU ${self.color[name]:04X}" for name in ("color_graphics", "color_map", "color_blocks", "color_frame")]
        lines.append((HERE / "part2_host.asm").read_text())
        for routine in self.routines:
            if routine[0] in self.kept:
                lines += self.kept_source(routine)
        self.upper_fixes = [(address, self.routine(self.decode(address)[2])) for address in at.UPPER_REFERENCES]
        self.upper_fixes += [(address, self.routine(word(rom, address + 1))) for address in UPPER_CODE_POINTERS]
        for address, target in STAGE_OBJECT_STARTS:
            if word(rom, address + 1) != target:
                raise ValueError(f"unexpected stage-object start at ${address:04X}")
            self.upper_fixes.append((address, self.routine(target)))

        for routine in self.routines:
            if routine[0] in self.moved:
                self.moved_sources[routine[0]] = self.moved_source(routine)
            if routine[0] in self.kept or routine[0] in self.moved:
                continue
            for address in routine:
                op, _, operand = self.decode(address)
                if op in RESTARTS or op == JP_HL:
                    raise ValueError(f"cannot copy ${address:04X}")
                if op in JUMPS and operand < 2 * BANK:
                    self.copy_fixes.append((address, self.from_copy(operand)))
                elif op == LD_BANK and operand == 0x2100:
                    self.copy[address:address + 3] = b"\xe0\xa8\x00"        # LDH [$A8],A / NOP: the same time, no effect
                elif address in DATA_POINTERS:
                    self.copy_fixes.append((address, operand + BANK))
                elif address in SHARED_POINTERS:
                    self.copy_fixes.append((address, self.table(operand)))
                elif address in CODE_POINTERS:      # stored or pushed, so it must work from the kept code
                    self.copy_fixes.append((address, self.routine(operand)))
        for entry in range(TASK_TABLE, TASK_TABLE + 16, 2):
            self.routine(word(rom, entry))

        for address in sorted(self.to_copy):
            target = f"M_{address:04X}" if self.owner[address] in self.moved else f"${address + BANK:04X}"
            lines.append(f"T_{address:04X}:\n    call bb2_r2v\n    dw {target}")
        for start in sorted(self.tables):
            lines.append(f"D_{start:04X}:")
            data = rom[start:start + TABLES[start]]
            if start == TASK_TABLE:
                lines += [f"    dw {self.routine(word(data, entry))}" for entry in range(0, 16, 2)]
            elif start == POINTER_TABLE:
                lines += [f"    dw D_{start:04X}+{word(data, entry) - start}" for entry in range(0, 12, 2)]
                lines.append(db(data[12:]))
            else:
                lines.append(db(data))
        for entry in range(POINTER_TABLE, POINTER_TABLE + 12, 2):
            set_word(self.copy, entry, word(rom, entry) + BANK)
        lines.append("bb2_end::")
        self.source = "\n".join(lines)

    def pieces(self):
        """Source for the pieces that go in the room the kept routines leave in the copy."""
        rom, free = self.rom, [False] * BANK
        for routine in self.routines:
            unused = routine[0] in self.kept or routine[0] in self.moved
            for address in routine:
                for byte in range(address, address + LENGTH[rom[address]]):
                    free[byte] = unused
        for start, length in [*TABLES.items(), (0, 0x150), (STUBS[0], STUBS[1] - STUBS[0])]:
            free[start:start + length] = [False] * length

        def take(start, length):
            if not all(free[start:start + length]):
                raise ValueError(f"no room at ${start:04X}")
            free[start:start + length] = [False] * length

        def allocate(length):
            start = next((a for a in range(0x150, BANK - length + 1) if all(free[a:a + length])), None)
            if start is None:
                raise ValueError("the copied bank is full")
            take(start, length)
            return start + BANK

        def section(name, start, source):
            return f'SECTION "{name}",ROMX[${start:04X}],BANK[1]\n{source}\n'

        stubs = [address for address in at.INDIRECT if self.is_kept(address) or self.owner[address] in self.moved]
        for address in stubs:
            take(address, 5 if self.is_kept(address) else 3)
        source = []
        for first, text in self.moved_sources.items():
            routine = self.code[first]
            size = sum(LENGTH[rom[a]] for a in routine) + 4 * sum(a in at.UPPER_READS for a in routine)
            start = allocate(size)
            source.append(section(f"m{first:04X}", start, f"{text}\nASSERT @-${start:04X}<={size}"))
        for kind, address in sorted(self.from_copy_pieces):
            target = f"R_{address:04X}" if kind == "W" else f"${address:04X}"
            source.append(section(f"{kind}{address:04X}", allocate(5), f"{kind}_{address:04X}:\n    call bb2_v2r\n    dw {target}"))
        for address in stubs:
            jump = f"    call bb2_v2r\n    dw R_{address:04X}" if self.is_kept(address) else f"    jp M_{address:04X}"
            source.append(section(f"s{address:04X}", address + BANK, jump))
        return "".join(source)

    def assemble(self, work):
        """Assemble until every short jump reaches. Return the image and its symbols."""
        while True:
            self.generate()
            image, symbols = assemble(work, "part2", f'SECTION "bb2",ROM0[${ORIGIN:04X}]\n{self.source}\n{self.pieces()}', include=[HERE])
            too_far = {int(address, 16) for address, target in re.findall(r"; JR (\w+) (\w+)", self.source)
                       if not -128 <= symbols["R_" + target] - symbols["R_" + address] - 2 <= 127}
            if not too_far:
                return image, symbols
            self.long_jumps |= too_far

    def build(self, work):
        """Return (kept code, the game's nine banks, symbols)."""
        image, symbols = self.assemble(work)
        end = symbols["bb2_end"]
        if end > LIMIT:
            raise ValueError(f"the kept code ends at ${end:04X}, past ${LIMIT:04X}")

        def resolve(target):
            if isinstance(target, int):
                return target
            if isinstance(target, tuple):
                return symbols[f"{target[0]}_{target[1]:04X}"]
            name, _, offset = target.partition("+")
            return symbols[name] + int(offset or 0)

        copy = bytearray(self.copy)
        listing = (work / "part2.map").read_text()
        for first, last in re.findall(r"SECTION: \$([0-9a-f]{4})(?:-\$([0-9a-f]{4}))?", listing[listing.index("ROMX bank"):]):
            first = int(first, 16)
            last = int(last, 16) if last else first
            copy[first - BANK:last - BANK + 1] = image[first:last + 1]
        for address, target in self.copy_fixes:
            set_word(copy, address + 1, resolve(target))
        banks = bytearray(self.rom)
        for address, target in self.upper_fixes:
            set_word(banks, address + 1, resolve(target))
        self.patch_banks(banks, symbols, work)
        banks[:BANK] = copy
        return image[ORIGIN:end], bytes(banks[:9 * BANK]), symbols

    def patch_banks(self, banks, symbols, work):
        def jump(address, target, op=0xC3):
            banks[address] = op
            set_word(banks, address + 1, target)

        # Saving: select this game's SRAM bank each time the SRAM is opened.
        expect(banks, 0x20200, "ff" * 11)
        banks[0x20200:0x2020B] = bytes.fromhex("ea0000" + "3e02ea0040" + "3e0ac9")
        for address in (0x20061, 0x20097):
            expect(banks, address - 2, "3e0aea0000")
            jump(address, 0x4200, 0xCD)
        expect(banks, 0x1922C, "0614")
        jump(0x1922C, symbols["bb2_build"])         # the sprite table builder runs in $0000-$3FFF
        animation, names = assemble(work, "part2_animation", (HERE / "part2_animation.asm").read_text(), "0")
        banks[0x1919C:0x1922C] = animation[0x519C:0x522C].ljust(0x90, b"\0")
        for address, name in ((0x192E6, "anim_low"), (0x19356, "anim_high")):
            expect(banks, address, "21")
            jump(address, names[name])
        # Two loops over 39 coordinates: the same reads and writes, unrolled. This pays for part of the sprite ordering.
        expect(banks, 0x40FE, "21dac21112c20e27fa67c1d608472a9012130d20f921b2c211eac10e27fa68c1d610472a9012130d20f9c9")
        call = b"\xcd" + symbols["bb2_shift39"].to_bytes(2, "little")
        loops = bytes.fromhex("11dac22112c2fa67c1d60847") + call + bytes.fromhex("11b2c221eac1fa68c1d61047") + call + b"\xc9"
        banks[0x40FE:0x40FE + len(loops)] = loops


def build(rom, work):
    """Return (kept code for ORIGIN, the game's banks for FIRST_BANK on, {bank: contents} for the others, symbols)."""
    (work / "bb2color.inc").write_text(bb2color.data())
    color, names = assemble(work, "part2_color", (HERE.parent / "bubblebobble2" / "bb2color.asm").read_text(), defines={"ADDRESS": BANK})
    code, banks, symbols = Port(rom, names).build(work)
    order, _ = assemble(work, "part2_order", (HERE / "part2_order.asm").read_text())
    extra = {bank: image[BANK:2 * BANK].ljust(BANK, b"\xff") for bank, image in ((ORDER_BANK, order), (COLOR_BANK, color))}
    return code, banks, extra, symbols
