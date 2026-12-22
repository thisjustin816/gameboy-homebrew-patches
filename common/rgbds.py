"""Run RGBDS."""
import re
import subprocess
from pathlib import Path


def assemble(work, name, source, pad="0xFF", defines=(), include=()):
    """Assemble and link source in the work folder. Return the image and its symbols (addresses without banks). Source can include
    files from this folder, the work folder and the ones in include."""
    path = work / name
    path.with_suffix(".asm").write_text(source)
    options = [f"-D{key}={value}" for key, value in dict(defines).items()]
    folders = [option for folder in (*include, Path(__file__).resolve().parent, work) for option in ("-I", f"{folder}/")]
    subprocess.run(["rgbasm", *folders, *options, "-o", f"{path}.o", f"{path}.asm"], check=True)
    subprocess.run(["rgblink", "-p", pad, "-m", f"{path}.map", "-n", f"{path}.sym", "-o", f"{path}.bin", f"{path}.o"], check=True)
    symbols = {match[2]: int(match[1], 16)
               for match in re.finditer(r"^[0-9a-f]+:([0-9a-f]+) (\S+)", path.with_suffix(".sym").read_text(), re.M)}
    return path.with_suffix(".bin").read_bytes(), symbols
