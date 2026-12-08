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
        elif clean.startswith(("warning:", "!", "no graph", "another ctxloop", "skipped")) or "[dry-run]" in clean:
            role = "warning"
        elif clean.startswith(("✓", "done.", "all good.", "graph ready", "graph is up to date", "dashboard written", "semantic index ready")):
            role = "success"
        elif re.match(r"^\d+/\d+ ", clean):
            role = "heading"
        else:
            role = "info"
    print(paint(text, role, stream), file=stream, **kwargs)
