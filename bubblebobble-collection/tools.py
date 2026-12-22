"""What both game builders share: SM83 instruction lengths and running RGBDS."""
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
BANK = 0x4000

LENGTH = [1] * 256
for _op in (0x01, 0x08, 0x11, 0x21, 0x31, 0xC2, 0xC3, 0xC4, 0xCA, 0xCC, 0xCD, 0xD2, 0xD4, 0xDA, 0xDC, 0xEA, 0xFA):
    LENGTH[_op] = 3
for _op in (0x06, 0x0E, 0x10, 0x16, 0x18, 0x1E, 0x20, 0x26, 0x28, 0x2E, 0x30, 0x36, 0x38, 0x3E, 0xC6, 0xCB, 0xCE, 0xD6, 0xDE,
            0xE0, 0xE6, 0xE8, 0xEE, 0xF0, 0xF6, 0xF8, 0xFE):
    LENGTH[_op] = 2


def assemble(work, name, source, pad="0xFF", defines=()):
    """Assemble and link source in the work folder. Return the image and its symbols (addresses without banks)."""
    path = work / name
    path.with_suffix(".asm").write_text(source)
    options = [f"-D{key}={value}" for key, value in dict(defines).items()]
    subprocess.run(["rgbasm", "-I", f"{HERE}/", "-I", f"{work}/", *options, "-o", f"{path}.o", f"{path}.asm"], check=True)
    subprocess.run(["rgblink", "-p", pad, "-m", f"{path}.map", "-n", f"{path}.sym", "-o", f"{path}.bin", f"{path}.o"], check=True)
    symbols = {match[2]: int(match[1], 16)
               for match in re.finditer(r"^[0-9a-f]+:([0-9a-f]+) (\S+)", path.with_suffix(".sym").read_text(), re.M)}
    return path.with_suffix(".bin").read_bytes(), symbols
