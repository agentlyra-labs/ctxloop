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
        if doc.name == "migration.md":  # the migration guide must name the old identifiers
            continue
        text = doc.read_text(encoding="utf-8").lower()
        assert "graphsnip" not in text and "ctxloop" not in text, str(doc)
        assert "codegraf" not in text, str(doc)
    assert not list((ROOT / "docs/img").glob("*.png"))
    assert not (ROOT / "docs/explorer.html").exists()
    assert (ROOT / "assets/lyractx-banner.svg").is_file()  # brand artwork, not an obsolete screenshot
