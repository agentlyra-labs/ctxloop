"""CtxLoop engineering intelligence."""

__version__ = "0.3.5"


def main(argv=None):
    from ctxloop.cli import main as run
    return run(argv, prog="ctxloop")
