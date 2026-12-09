from lyractx.terminal import paint
import io

class TTY(io.StringIO):
    def isatty(self):
        return True

def test_color_only_on_tty(monkeypatch):
    for key in ("NO_COLOR", "CI", "TERM"):
        monkeypatch.delenv(key, raising=False)
    assert paint("ready", "success", TTY()) == "\x1b[32mready\x1b[0m"
    assert paint("ready", "success", io.StringIO()) == "ready"
    monkeypatch.setenv("NO_COLOR", "")
    assert paint("ready", "success", TTY()) == "ready"
