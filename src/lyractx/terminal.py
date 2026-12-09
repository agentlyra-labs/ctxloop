"""TTY-only presentation helpers; never decorate machine-readable output.

Palette (dark terminals): accent #A78BFA, secondary #38BDF8, success #34D399, warning #FBBF24,
error #F87171, muted #94A3B8. Light terminals (detected through COLORFGBG) get darker variants of the
same hues so contrast holds. Primary text keeps the terminal's own foreground colour. Colour is off
for NO_COLOR, TERM=dumb, CI and non-TTY streams; terminals without truecolor get basic ANSI colours.
"""
import os
import re
import shutil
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
    "copper": ((0xD9, 0x8B, 0x5F), (0xA3, 0x51, 0x2A), "33"),  # LyraMemo accent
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


# Wordmarks in the classic "standard" lettering, embedded so no font library is needed. Every row is
# padded to the same width; columns before _SPLIT are "lyra" (terminal foreground colour) and the
# rest is the product accent (LyraCtx violet, LyraMemo copper).
_LYRACTX_ART = (
    ' _                      _        ',
    '| |_   _ _ __ __ _  ___| |___  __',
    "| | | | | '__/ _` |/ __| __\\ \\/ /",
    '| | |_| | | | (_| | (__| |_ >  < ',
    '|_|\\__, |_|  \\__,_|\\___|\\__/_/\\_\\',
    '   |___/                         ',
)
_LYRAMEMO_ART = (
    ' _                                                ',
    '| |_   _ _ __ __ _ _ __ ___   ___ _ __ ___   ___  ',
    "| | | | | '__/ _` | '_ ` _ \\ / _ \\ '_ ` _ \\ / _ \\ ",
    '| | |_| | | | (_| | | | | | |  __/ | | | | | (_) |',
    '|_|\\__, |_|  \\__,_|_| |_| |_|\\___|_| |_| |_|\\___/ ',
    '   |___/                                          ',
)
_SPLIT = 19
_LYRACTX_WIDTH = 33
_LYRAMEMO_WIDTH = 50


def _can_draw(stream, width_needed: int) -> bool:
    if not getattr(stream, "isatty", lambda: False)() or os.environ.get("CI") or os.environ.get("TERM") == "dumb":
        return False
    if shutil.get_terminal_size((80, 24)).columns < width_needed:
        return False
    try:
        "|_\\/`".encode(getattr(stream, "encoding", None) or "utf-8")
    except (UnicodeError, LookupError):
        return False
    return True


def _draw(art, width, accent, stream):
    print(file=stream)
    for row in art:
        print("  " + row[:_SPLIT] + paint(row[_SPLIT:].rstrip(), accent, stream), file=stream)
    print(file=stream)


def welcome(version, stream=None):
    """LyraCtx banner: "lyra" in the terminal's colour and "ctx" in violet, then product line and tagline.

    Printed only on interactive terminals; never in CI or pipes. Narrow terminals get one line.
    """
    stream = sys.stdout if stream is None else stream
    if not getattr(stream, "isatty", lambda: False)() or os.environ.get("CI"):
        return
    if _can_draw(stream, _LYRACTX_WIDTH + 4):
        _draw(_LYRACTX_ART, _LYRACTX_WIDTH, "accent", stream)
        print("  " + paint("LLM OPTIMIZATION ENGINE", "info", stream) + "  " + paint("v" + version, "muted", stream), file=stream)
        print("  " + paint(TAGLINE, "muted", stream) + "\n", file=stream)
        return
    print("lyra" + paint("ctx", "accent", stream) + "  " + paint("v" + version, "muted", stream), file=stream)
    print(paint("LLM OPTIMIZATION ENGINE", "info", stream), file=stream)
    print(paint(TAGLINE, "muted", stream) + "\n", file=stream)


def memo_welcome(stream=None):
    """LyraMemo banner ("memo" in copper), shown when LyraCtx initializes LyraMemo."""
    stream = sys.stdout if stream is None else stream
    if not getattr(stream, "isatty", lambda: False)() or os.environ.get("CI"):
        return
    if _can_draw(stream, _LYRAMEMO_WIDTH + 4):
        _draw(_LYRAMEMO_ART, _LYRAMEMO_WIDTH, "copper", stream)
        print("  " + paint("AGENT MEMORY ENGINE", "copper", stream), file=stream)
        print("  " + paint("Persistent memory for smarter agents.", "muted", stream) + "\n", file=stream)
        return
    print("lyra" + paint("memo", "copper", stream), file=stream)
    print(paint("Persistent memory for smarter agents.", "muted", stream) + "\n", file=stream)
