"""Command line and byte-level record validation."""

import os
import stat
import sys
from typing import Optional, Sequence, Tuple

USAGE = "usage: fen-check <file>\n"
HELP = "fen-check <file>\nCheck one saved Forsyth-Edwards Notation record.\n"
ALLOWED = set(b" /-0123456789BKNPQRabcdefghknpqrw")
PIECES = set(b"PNBRQKpnbrqk")
CASTLING = {b"-", b"K", b"Q", b"k", b"q", b"KQ", b"Kk", b"Kq", b"Qk", b"Qq", b"kq", b"KQk", b"KQq", b"Kkq", b"Qkq", b"KQkq"}


def _placement_valid(field: bytes) -> bool:
    ranks = field.split(b"/")
    if len(ranks) != 8:
        return False
    for rank in ranks:
        squares = 0
        previous_digit = False
        for char in rank:
            if char in PIECES:
                squares += 1
                previous_digit = False
            elif ord("1") <= char <= ord("8") and not previous_digit:
                squares += char - ord("0")
                previous_digit = True
            else:
                return False
            if squares > 8:
                return False
        if squares != 8:
            return False
    return True


def _number_valid(field: bytes, allow_zero: bool) -> bool:
    if allow_zero and field == b"0":
        return True
    return (1 <= len(field) <= 10 and field[0] != ord("0")
            and all(ord("0") <= char <= ord("9") for char in field))


def judge(raw: bytes) -> Tuple[int, str]:
    """Return an exit code and a fixed output line for raw file bytes."""
    def error(code: str) -> Tuple[int, str]:
        return 1, "error " + code + "\n"

    if len(raw) >= 105:
        return error("too-large")
    if raw.endswith(b"\n"):
        raw = raw[:-1]
    if any(char not in ALLOWED for char in raw):
        return error("bad-char")
    fields = raw.split(b" ")
    if len(fields) != 6 or any(not field for field in fields):
        return error("bad-line")
    placement, color, castling, en_passant, halfmove, fullmove = fields
    if not _placement_valid(placement):
        return error("bad-placement")
    if color not in (b"w", b"b"):
        return error("bad-color")
    if castling not in CASTLING:
        return error("bad-castling")
    if en_passant != b"-" and not (len(en_passant) == 2 and en_passant[0] in b"abcdefgh" and en_passant[1:] == (b"3" if color == b"b" else b"6")):
        return error("bad-en-passant")
    if not _number_valid(halfmove, True):
        return error("bad-halfmove")
    if not _number_valid(fullmove, False):
        return error("bad-fullmove")
    return 0, "fen ok\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) == 1 and args[0] in ("-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    if len(args) != 1 or (args[0].startswith("-") and args[0] != "-"):
        sys.stderr.write(USAGE)
        return 2
    try:
        mode = os.lstat(args[0]).st_mode
        if stat.S_ISLNK(mode):
            sys.stdout.write("error symlink\n")
            return 1
        if not stat.S_ISREG(mode):
            raise OSError("not a regular file")
        with open(args[0], "rb") as source:
            raw = source.read(105)
    except OSError:
        sys.stdout.write("error unreadable\n")
        return 1
    code, line = judge(raw)
    sys.stdout.write(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
