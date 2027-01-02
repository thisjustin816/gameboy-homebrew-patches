"""Accept the other clue-valid solution in The Corpse of Miriam Oliver."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nonograms import patch_cli, solutions

MD5 = "ddb643736022ede21f2f18760030a60c"
IPS = Path(__file__).with_name("TheCorpseOfMiriamOliver-completion.ips")
IPS_SHA = "fa7f13b4e47ef831c268f5fa612b385db57fb23b72b7e7a8c97d4ee4c3643dcb"


def story_boards(data):
    # Five literal row masks precede the five pushes at each puzzle setup.
    for address in (0x218BE, 0x228B5, 0x22E22, 0x21E2B):
        if data[address:address+4] != bytes.fromhex("0a559e08"):
            raise ValueError("Unexpected puzzle setup")
        masks = [data[address-offset] for offset in (38, 33, 28, 23, 18)]
        yield [tuple((mask >> x) & 1 for x in range(5)) for mask in masks]


def edits(stock):
    target = list(story_boards(stock))[1]
    alternate, = (board for board in solutions(target) if board != target)
    # Preserve the original GBVM local and return slot.
    code = bytearray([0x12, 1])
    for var, row in zip(range(15, 10, -1), alternate):
        mask = sum(v << x for x, v in enumerate(row))
        # VM_IF_CONST .NE jumps to the original comparisons on any mismatch.
        code.extend([0x1A, 0, 0x72, 0x6A, 0, mask, 0, var, 6])
    code.extend([9, 0x72, 0xD3])  # All five rows matched. Use the existing success path.
    yield 0x2387E, bytes.fromhex("0a726808"), bytes.fromhex("0a7e4408")
    yield 0x23E44, None, code


if __name__ == "__main__":
    patch_cli(sys.modules[__name__])
