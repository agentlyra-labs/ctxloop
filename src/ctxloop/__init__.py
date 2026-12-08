"""ctxloop: a token-saving layer on top of Graphify."""

__version__ = "0.3.10"


def main(argv=None):
    from ctxloop.cli import main as run
    return run(argv, prog="ctxloop")
