"""TTY-only presentation helpers; never decorate machine-readable output.

Palette (dark terminals): accent #A78BFA, secondary #38BDF8, success #34D399, warning #FBBF24,
error #F87171, muted #94A3B8. Light terminals (detected through COLORFGBG) get darker variants of the
same hues so contrast holds. Primary text keeps the terminal's own foreground colour. Colour is off
for NO_COLOR, TERM=dumb, CI and non-TTY streams; terminals without truecolor get basic ANSI colours.
"""
import os
import re
import sys

# role -> (dark-terminal RGB, light-terminal RGB, basic ANSI code)
PALETTE = {
    "heading": ((0xA7, 0x8B, 0xFA), (0x6D, 0x28, 0xD9), "1;35"),
    "accent": ((0xA7, 0x8B, 0xFA), (0x6D, 0x28, 0xD9), "35"),
    "info": ((0x38, 0xBD, 0xF8), (0x03, 0x69, 0xA1), "36"),
    "success": ((0x34, 0xD3, 0x99), (0x04, 0x78, 0x57), "32"),
    "warning": ((0xFB, 0xBF, 0x24), (0xB4, 0x53, 0x09), "33"),
    "error": ((0xF8, 0x71, 0x71), (0xB9, 0x1C, 0x1C), "31"),
    "muted": ((0x94, 0xA3, 0xB8), (0x47, 0x55, 0x69), "2"),
}
COLORS = {role: spec[2] for role, spec in PALETTE.items()}  # basic ANSI fallbacks
RULE_WIDTH = 36
TAGLINE = "Less context. More intelligence."


def color_enabled(stream) -> bool:
    return not ("NO_COLOR" in os.environ or os.environ.get("TERM") == "dumb"
                or os.environ.get("CI") or not getattr(stream, "isatty", lambda: False)())


def _light_background() -> bool:
    """COLORFGBG is 'fg;bg' (set by many terminals); bg 7 or 9-15 means a light background."""
    try:
        bg = int(os.environ.get("COLORFGBG", "").rsplit(";", 1)[-1])
    except ValueError:
        return False
    return bg == 7 or 9 <= bg <= 15


def _sgr(role: str) -> str:
    dark, light, basic = PALETTE[role]
    if os.environ.get("COLORTERM", "").lower() in ("truecolor", "24bit"):
        r, g, b = light if _light_background() else dark
        return f"{'1;' if role == 'heading' else ''}38;2;{r};{g};{b}"
    return basic


def paint(text, role, stream=None):
    stream = sys.stdout if stream is None else stream
    if not color_enabled(stream):
        return text
    return "\x1b[" + _sgr(role) + "m" + text + "\x1b[0m"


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


def section(title, stream=None):
    """Rule-framed section heading: compact, no decoration beyond two hairlines."""
    stream = sys.stdout if stream is None else stream
    rule = paint("─" * RULE_WIDTH, "muted", stream)
    print(f"{rule}\n {paint(title, 'heading', stream)}\n{rule}", file=stream)


def kv(label, value, *, role=None, width=18, stream=None):
    """One aligned ` label   value` row; the value is coloured only when a role is given."""
    stream = sys.stdout if stream is None else stream
    shown = paint(str(value), role, stream) if role else str(value)
    print(f" {paint(f'{label:<{width}}', 'muted', stream)}{shown}", file=stream)


def welcome(version, stream=None):
    """Render the LyraCtx banner only on interactive terminals."""
    stream = sys.stdout if stream is None else stream
    if not getattr(stream, "isatty", lambda: False)() or os.environ.get("CI"):
        return
    print("lyra" + paint("ctx", "accent", stream) + "  " + paint("v" + version, "muted", stream), file=stream)
    print(paint("LLM OPTIMIZATION ENGINE", "info", stream), file=stream)
    print(paint(TAGLINE, "muted", stream) + "\n", file=stream)
