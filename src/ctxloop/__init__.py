"""CtxLoop engineering intelligence."""

__version__ = "0.3.4"


def main(argv=None):
    from ctxloop.cli import main as run
    return run(argv, prog="ctxloop")
