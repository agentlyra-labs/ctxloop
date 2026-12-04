"""CtxLoop public package; legacy implementation remains in graphsnip."""
from graphsnip import __version__


def main(argv=None):
    from graphsnip.cli import main as run
    return run(argv, prog="ctxloop")
