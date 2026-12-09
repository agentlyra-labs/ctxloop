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


class WideTTY(TTY):
    encoding = "utf-8"


def _size(monkeypatch, columns):
    import os
    monkeypatch.setattr("shutil.get_terminal_size", lambda fallback=(80, 24): os.terminal_size((columns, 24)))


def test_lyractx_banner_is_block_lettering_with_violet_accent(monkeypatch):
    _clean(monkeypatch)
    monkeypatch.setenv("COLORTERM", "truecolor")
    _size(monkeypatch, 100)
    out = WideTTY()
    welcome("1.2.3", out)
    text = out.getvalue()
    assert "| |_   _ _ __" in text and "\x1b[38;2;167;139;250m" in text   # #A78BFA on "ctx"
    assert "LLM OPTIMIZATION ENGINE" in text and "v1.2.3" in text and "Less context. More intelligence." in text


def test_banner_falls_back_to_one_line_on_narrow_terminals(monkeypatch):
    _clean(monkeypatch)
    _size(monkeypatch, 30)
    out = WideTTY()
    welcome("1.2.3", out)
    import re
    plain = re.sub(r"\x1b\[[0-9;]*m", "", out.getvalue())
    assert "| |_" not in plain and "lyractx  v1.2.3" in plain


def test_lyramemo_banner_uses_copper_and_is_silent_off_tty(monkeypatch):
    from lyractx.terminal import memo_welcome
    _clean(monkeypatch)
    monkeypatch.setenv("COLORTERM", "truecolor")
    _size(monkeypatch, 100)
    out = WideTTY()
    memo_welcome(out)
    assert "\x1b[38;2;217;139;95m" in out.getvalue()                # #D98B5F on "memo"
    assert "AGENT MEMORY ENGINE" in out.getvalue() and "| |_   _ _ __" in out.getvalue()
    quiet = io.StringIO()
    memo_welcome(quiet)
    assert quiet.getvalue() == ""


def test_banners_have_no_escape_codes_with_no_color(monkeypatch):
    from lyractx.terminal import memo_welcome
    _clean(monkeypatch)
    monkeypatch.setenv("NO_COLOR", "1")
    _size(monkeypatch, 100)
    out = WideTTY()
    welcome("1", out)
    memo_welcome(out)
    assert "\x1b" not in out.getvalue() and "| |_   _ _ __" in out.getvalue()
