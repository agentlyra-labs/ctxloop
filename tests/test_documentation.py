"""Guard user documentation against dead relative links and obsolete screenshots."""
from pathlib import Path
import re
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = [ROOT / "README.md", ROOT / "npm/README.md", ROOT / "examples/README.md"]
DOCUMENTS += sorted((ROOT / "docs").glob("*.md"))

def test_documentation_references_exist():
    for doc in DOCUMENTS:
        source = doc.read_text(encoding="utf-8")
        links = re.findall(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+['\"][^)]*['\"])?\)", source)
        links += re.findall(r'<img\s+[^>]*src=["\']([^"\']+)["\']', source)
        for raw in links:
            if raw.startswith(("https:", "http:", "mailto:", "#", "data:")):
                continue
            target = unquote(raw.split("#", 1)[0])
            assert (doc.parent / target).exists(), f"{doc.relative_to(ROOT)}: missing {raw}"

def test_no_legacy_branding_or_demo_screenshots():
    for doc in DOCUMENTS:
        text = doc.read_text(encoding="utf-8").lower()
        assert "codegraf" not in text, str(doc)
    assert not list((ROOT / "docs/img").glob("*.png"))
    assert not (ROOT / "docs/explorer.html").exists()
    assert (ROOT / "assets/lyractx-banner.png").is_file()  # brand artwork, not an obsolete screenshot


def test_readme_shows_banner_centered_at_900px():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert re.match(r'<p align="center">\s*<img src="(?:https://raw\.githubusercontent\.com/agentlyra-labs/lyractx/main/)?assets/lyractx-banner\.png" alt="[^"]{20,}" width="900">\s*</p>', readme)
