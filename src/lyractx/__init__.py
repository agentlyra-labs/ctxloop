"""lyractx: LLM optimization engine built on Graphify."""

__version__ = "0.3.12"


def main(argv=None):
    from lyractx.cli import main as run
    return run(argv, prog="lyractx")
