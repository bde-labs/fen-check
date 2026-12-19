"""Validate one saved Forsyth-Edwards Notation record."""


def __getattr__(name):
    if name in ("judge", "main"):
        from . import cli
        return getattr(cli, name)
    raise AttributeError(name)


if __name__ == "__main__":
    from .cli import main
    raise SystemExit(main())
