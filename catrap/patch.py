"""Build Catrap's automatic save and editor fixes for the USA release."""
import argparse
import hashlib
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common.checksum import global_checksum, header_checksum
from common.ips import apply_ips
from common.roms import read_rom

MD5 = "5a75fe8de54e4cbd09cae23f050f6965"
STOCK = "e796fd4a0f61733b123332b4ec1bed1955dbd4e63a292d0f7703f11c3d23883a"
OUTPUT = "48688819280e858119dec4255aacec9f684db913af3a508c04d2dbc23c13d111"
IPS_SHA = "4536cde2646d7ea3b9115646586c45f3740dde7ea6c320b6488ce1c78e9f218c"

# Each block: where, and the SHA-256 or the single byte value of the stock
# bytes it may use.
ROOM = {
    "on": (0x0008, 0x0010, 0x00),
    "sum": (0x0038, 0x0040, 0xFF),
    "password": (0x0043, 0x0048, 0x00),
    "start": (0x0049, 0x0050, 0x00),
    "editor_exit": (0x0051, 0x0058, 0x00),
    "next": (0x0059, 0x0060, 0x00),
    "boot": (0x00C1, 0x0100, None),             # 31 bytes of 0, then 32 of $FF
    "write": (0x027E, 0x0298, None),            # a text copier nothing calls
    "save": (0x27EB, 0x27F8, None),             # two tile tests nothing calls
    "title": (0x174A, 0x176E, 0x7B),
    "strict_editor": (0x0FD2, 0x108F, None),      # old unchecked custom password decoder
}
STOCK_HASHES = {
    "strict_editor": "aac59b20a064d90cc7eae418393a61a2c9fd915fdfa2bbf3559902f92554cbb1",
    "boot": "f22e260d7be01f15de1aa70df8437ea8e2ca6eac4dab6614512ad148a17fd9df",
    "write": "cf3cb75b6c75d26a8d3883d4341bab0765b4df2f09c16741ab9dced3f00db163",
    "save": "4ef72e75605809519cea4e5ec82857ebf22f4ee3c2bb11507dd52ef3f0b901db",
}


def hooks(s):
    """(address, stock bytes, new bytes, what)"""
    def w(op, label):
        return bytes([op, s[label] & 255, s[label] >> 8])
    return [
        (0x0147, "000000", bytes([0x03, 0x00, 0x02]), "header: MBC1, RAM, battery; 32 KB ROM; 8 KB RAM"),
        (0x0176, "cd691d", w(0xCD, "Boot"), "power-on"),
        (0x058A, "cd721d", w(0xCD, "EditorEntry"), "clear stale editor password mode when returning to main menu"),
        (0x067E, "cdb617", bytes.fromhex("f0a3f5"), "a round is cleared: keep its number, and mark it first"),
        (0x06A3, "cddd02", w(0xC3, "RoundCleared"), "a round is cleared: save, then the CLEAR scene"),
        (0x0FCC, "e0a3b7", w(0xC3, "PasswordTaken"), "a password is accepted"),
        (0x16F1, "114a17", w(0xCD, "TitleRows"), "title: the two blank rows"),
        (0x16F4, "0e06", bytes.fromhex("0e04"), "title: four rows left to draw"),
    ]


def assemble():
    """The linked bytes by address, and the symbols."""
    images = []
    with tempfile.TemporaryDirectory() as folder:
        f = pathlib.Path(folder)
        subprocess.run(["rgbasm", "-I", str(HERE) + "/", "-o", f / "a.o", HERE / "autosave.asm"], check=True)
        for pad in ("0x00", "0xFF"):
            subprocess.run(["rgblink", "-t", "-p", pad, "-n", f / "a.sym", "-o", f / "a.bin", f / "a.o"], check=True)
            images.append((f / "a.bin").read_bytes().ljust(0x8000, bytes([int(pad, 16)])))
        text = (f / "a.sym").read_text()
    code = {i: a for i, (a, b) in enumerate(zip(*images)) if a == b}
    symbols = {}
    for line in text.splitlines():
        if line and line[0] != ";":
            address, name = line.split()
            symbols[name] = int(address.split(":")[1], 16)
    return code, symbols


def patch(stock):
    if hashlib.sha256(stock).hexdigest() != STOCK:
        raise SystemExit("this is not the Catrap (USA) ROM the patch was made for")
    rom = bytearray(stock)
    code, symbols = assemble()
    for name, (start, end, value) in ROOM.items():
        region = stock[start:end]
        if value is None:
            matches = hashlib.sha256(region).hexdigest() == STOCK_HASHES[name]
        else:
            matches = region == bytes([value]) * (end - start)
        if not matches:
            raise SystemExit(f"{name}: the stock bytes at ${start:04X} are not the expected ones")
    for address, byte in code.items():
        if not any(start <= address < end for start, end, _ in ROOM.values()):
            raise SystemExit(f"${address:04X} is outside the free room")
        rom[address] = byte
    for address, old, new, what in hooks(symbols):
        old = bytes.fromhex(old)
        if stock[address:address + len(old)] != old or len(old) != len(new):
            raise SystemExit(f"{what}: unexpected stock bytes at ${address:04X}")
        rom[address:address + len(new)] = new
    rom[0x14D] = header_checksum(rom)
    rom[0x14E:0x150] = global_checksum(rom).to_bytes(2, "big")
    if hashlib.sha256(rom).hexdigest() != OUTPUT:
        raise ValueError("Unexpected patched ROM hash")
    return bytes(rom)


def ips(old, new):
    """Reproduce the released records, splitting at six unchanged bytes."""
    out, i = bytearray(b"PATCH"), 0
    while i < len(new):
        if old[i] == new[i]:
            i += 1
            continue
        end = i + 1
        while end < len(new) and new[end:end + 6] != old[end:end + 6]:
            end += 1
        while new[end - 1] == old[end - 1]:
            end -= 1
        out += i.to_bytes(3, "big") + (end - i).to_bytes(2, "big") + new[i:end]
        i = end
    return bytes(out + b"EOF")


def build(path):
    stock = read_rom(path, MD5)
    rom = patch(stock)
    diff = ips(stock, rom)
    if hashlib.sha256(diff).hexdigest() != IPS_SHA or apply_ips(stock, diff) != rom:
        raise ValueError("Unexpected IPS output")
    return rom, diff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock")
    parser.add_argument("-o", type=pathlib.Path, required=True)
    parser.add_argument("--ips", type=pathlib.Path, required=True)
    args = parser.parse_args()
    if args.o.exists() or args.ips.exists() or args.o.resolve() == args.ips.resolve():
        parser.error("Choose two distinct new output filenames")
    rom, diff = build(args.stock)
    for path, data in ((args.o, rom), (args.ips, diff)):
        with path.open("xb") as f:
            f.write(data)
        print(hashlib.sha256(data).hexdigest(), path)


if __name__ == "__main__":
    main()
