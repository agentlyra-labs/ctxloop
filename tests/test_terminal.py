import io

from lyractx.terminal import kv, paint, section, welcome


class TTY(io.StringIO):
    def isatty(self):
        return True


def _clean(monkeypatch):
    for key in ("NO_COLOR", "CI", "TERM", "COLORTERM", "COLORFGBG"):
        monkeypatch.delenv(key, raising=False)


def test_basic_ansi_without_truecolor(monkeypatch):
    _clean(monkeypatch)
    assert paint("ready", "success", TTY()) == "\x1b[32mready\x1b[0m"
    assert paint("ready", "success", io.StringIO()) == "ready"


def test_no_color_and_ci_disable_styling(monkeypatch):
    _clean(monkeypatch)
    monkeypatch.setenv("NO_COLOR", "")
    assert paint("ready", "success", TTY()) == "ready"
    monkeypatch.delenv("NO_COLOR")
    monkeypatch.setenv("CI", "1")
    assert paint("ready", "success", TTY()) == "ready"


def test_truecolor_uses_brand_palette_and_light_variant(monkeypatch):
    _clean(monkeypatch)
    monkeypatch.setenv("COLORTERM", "truecolor")
    assert paint("x", "accent", TTY()) == "\x1b[38;2;167;139;250mx\x1b[0m"      # #A78BFA
    assert paint("x", "info", TTY()) == "\x1b[38;2;56;189;248mx\x1b[0m"          # #38BDF8
    monkeypatch.setenv("COLORFGBG", "0;15")
    assert paint("x", "accent", TTY()) == "\x1b[38;2;109;40;217mx\x1b[0m"        # darker violet for light terminals


def test_section_and_rows_are_plain_text_off_tty(monkeypatch):
    _clean(monkeypatch)
    out = io.StringIO()
    section("Optimization Summary", out)
    kv("Tokens saved", "1,234", stream=out)
    text = out.getvalue()
    assert "\x1b" not in text
    assert "Optimization Summary" in text and "Tokens saved" in text and "1,234" in text


def test_banner_only_on_interactive_terminals(monkeypatch):
    _clean(monkeypatch)
    plain = io.StringIO()
    welcome("1.0", plain)
    assert plain.getvalue() == ""
    tty = TTY()
    welcome("1.0", tty)
    text = tty.getvalue()
    assert "LLM OPTIMIZATION ENGINE" in text and "Less context. More intelligence." in text
