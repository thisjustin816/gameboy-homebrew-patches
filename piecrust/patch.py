"""Build the completion patch for Piecrust v1.0."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.rgbds import assemble
from nonograms import patch_cli, runs, table

MD5 = "d076ab5be2ec4972376de685c3705ff2"
IPS = Path(__file__).with_name("Piecrust-completion.ips")
IPS_SHA = "6e5978d30f992b4abb34f170228ceae82a7ac02d6c89e0a469518adc0fe764bc"


def edits(stock):
    with TemporaryDirectory() as tmp:
        image, symbols = assemble(Path(tmp), "validator", IPS.with_name("validator.asm").read_text())
    start, end = symbols["Check"], symbols["ValidatorEnd"]
    if not 0x7900 == start < end <= 0x7C00:
        raise ValueError("Validator overlaps the lookup table or moved")
    # The CPU shifts a one into the index for a blank or crossed cell.
    keys = list(table(10))
    lut = bytes(keys.index(runs(map(int, format(i ^ 1023, "010b")))) for i in range(1024))
    yield 0xDB6, bytes.fromhex("cd0220"), b"\xcd" + start.to_bytes(2, "little")
    yield start, None, image[start:end]
    yield 0x7C00, None, lut


if __name__ == "__main__":
    patch_cli(sys.modules[__name__])
