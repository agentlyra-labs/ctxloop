"""lyractx: a token-saving layer on top of Graphify."""

__version__ = "0.3.12"


def main(argv=None):
    from lyractx.cli import main as run
    return run(argv, prog="lyractx")
