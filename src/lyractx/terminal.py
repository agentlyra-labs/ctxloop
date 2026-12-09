"""TTY-only presentation helpers; never decorate machine-readable output."""
import os
import sys
import re

COLORS = {"heading": "1;36", "success": "32", "warning": "33", "error": "31", "info": "36", "muted": "2"}

def paint(text, role, stream=None):
    stream = sys.stdout if stream is None else stream
    if ("NO_COLOR" in os.environ or os.environ.get("TERM") == "dumb"
            or os.environ.get("CI") or not getattr(stream, "isatty", lambda: False)()):
        return text
    return "\x1b[" + COLORS[role] + "m" + text + "\x1b[0m"

def message(text, role=None, *, file=None, **kwargs):
    stream = sys.stdout if file is None else file
    if role is None:
        clean = text.strip().lower()
        if clean.startswith(("error:", "✗", "could not", "some checks failed")):
            role = "error"
        elif clean.startswith(("warning:", "!", "no graph", "another lyractx", "skipped")) or "[dry-run]" in clean:
            role = "warning"
        elif clean.startswith(("✓", "done.", "all good.", "graph ready", "graph is up to date", "dashboard written", "semantic index ready")):
            role = "success"
        elif re.match(r"^\d+/\d+ ", clean):
            role = "heading"
        else:
            role = "info"
    print(paint(text, role, stream), file=stream, **kwargs)


def welcome(version, stream=None):
    """Render the LyraCtx wordmark only on interactive, compatible terminals."""
    import shutil
    stream = sys.stdout if stream is None else stream
    if not getattr(stream, "isatty", lambda: False)() or os.environ.get("CI"):
        return
    width = shutil.get_terminal_size((80, 24)).columns
    glyphs = {
        "C": (" ███ ", "█    ", "█    ", "█    ", " ███ "),
        "t": ("  █  ", "████ ", "  █  ", "  █  ", "   ██"),
        "x": ("     ", "█   █", " █ █ ", "  █  ", "█   █"),
        "l": (" ██  ", "  █  ", "  █  ", "  █  ", " ███ "),
        "p": ("     ", "████ ", "█   █", "████ ", "█    "),
    }
    loop = (" ██     ██ ", "█  █   █  █", "█   ███   █", "█  █   █  █", " ██     ██ ")
    left = [" ".join(glyphs[c][i] for c in "Ctxl") for i in range(5)]
    right = glyphs["p"]
    def out(line):
        print(line, file=stream)
    if width < 58 or os.environ.get("TERM") == "dumb":
        out(paint(">_ LyraCtx", "success", stream) + "  v" + version)
        return
    try:
        "█╭─╮╰╯∞".encode(getattr(stream, "encoding", None) or "utf-8")
    except (UnicodeError, LookupError):
        out(" >_ LyraCtx  v" + version)
        return
    out("")
    out(paint("╭" + "─" * 54 + "╮", "success", stream))
    out("  " + paint("▪ ▪ ▪", "warning", stream))
    for i in range(5):
        prefix = " >_ " if i == 2 else "    "
        out(paint(prefix + left[i] + " ", "success", stream)
            + paint(loop[i], "warning", stream)
            + paint(" " + right[i], "success", stream))
    out("    Context that builds. Knowledge that stays.")
    out("    v" + version + "  ·  Local context intelligence")
    out(paint("╰" + "─" * 54 + "╯", "success", stream))
    out("")
