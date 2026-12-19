A Forsyth-Edwards Notation record is easy to mistype, and the six fields disagree across unofficial texts.

![Checks](https://github.com/bde-labs/fen-check/actions/workflows/checks.yml/badge.svg) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/fen-check fen-check samples/clean.txt
pipx install git+https://github.com/bde-labs/fen-check
python3 -B -m fen_check samples/clean.txt
```

The last command prints `fen ok`.

The six fields are piece placement, active color, castling availability, en passant target, halfmove clock, and fullmove number.

The checker uses no network and reads no second record. It does not prove a legal game, test whether a pawn can capture en passant, or test castling squares.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
