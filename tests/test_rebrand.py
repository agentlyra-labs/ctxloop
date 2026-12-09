"""Regression tests for the Ctxloop/GraphSnip -> LyraCtx rebrand."""
import json
import re
import tomllib
from pathlib import Path

import pytest

import lyractx
from lyractx.cli import main
from lyractx.installer import install
from lyractx.mcp_server import TOOLS
from lyractx.project import Project

ROOT = Path(__file__).resolve().parents[1]
# Old names; "agent memory engine" (the LyraMemo category phrase, any case) is allowed, the old product name is not.
LEGACY = re.compile(r"(?i:ctx[_-]?loop|graphsnip|\bgs_)|Memory Engine|memory-engine|memory_engine|MemoryEngine")
# Only the rebrand report and this audit may spell the old names (including the former Memory Engine name).
ALLOWED = {"REBRAND_REPORT.md", "tests/test_rebrand.py"}


def test_version_and_help_use_new_identity(capsys):
    with pytest.raises(SystemExit):
        main(["--version"])
    assert capsys.readouterr().out.startswith("lyractx ")
    with pytest.raises(SystemExit):
        main(["--help"])
    out = capsys.readouterr().out
    assert "usage: lyractx" in out and not LEGACY.search(out)


def test_python_entry_point_and_metadata():
    meta = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert meta["project"]["name"] == "lyractx"
    assert meta["project"]["scripts"] == {"lyractx": "lyractx:main"}
    assert meta["project"]["license"] == "Apache-2.0"
    assert "agentlyra-labs/lyractx" in meta["project"]["urls"]["Repository"]
    pkg = json.loads((ROOT / "npm/package.json").read_text(encoding="utf-8"))
    assert pkg["name"] == "lyractx" and pkg["bin"] == {"lyractx": "bin/lyractx.js"}
    assert pkg["version"] == meta["project"]["version"] == lyractx.__version__
    assert (ROOT / "npm/bin/lyractx.js").is_file()


def test_project_state_directory_is_lyractx(tmp_path):
    assert Project(tmp_path).lyractx_dir.name == ".lyractx"
    assert not hasattr(Project(tmp_path), "ctxloop_dir")


def test_mcp_tools_are_namespaced_lyractx():
    names = [t["name"] for t in TOOLS]
    assert names and all(n.startswith("lyractx_") for n in names)


def test_generated_integrations_contain_no_legacy_names(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    repo = tmp_path / "repo"
    repo.mkdir()
    install(str(repo), ["all"], portable=True)
    files = [f for f in list(repo.rglob("*")) + list((tmp_path / "home").rglob("*")) if f.is_file()]
    assert files
    assert (repo / ".mcp.json").is_file()
    for f in files:
        assert not LEGACY.search(f.read_text(encoding="utf-8", errors="ignore")), str(f)
    assert json.loads((repo / ".mcp.json").read_text())["mcpServers"].keys() == {"lyractx"}


def test_no_legacy_identifiers_in_tracked_first_party_files():
    import subprocess
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    offenders = []
    for rel in tracked:
        path = ROOT / rel
        if rel in ALLOWED or rel.startswith("LICENSE") or not path.is_file():
            continue
        if LEGACY.search(rel) or (path.suffix not in {".png", ".js"} or rel.startswith("npm")) and LEGACY.search(
                path.read_text(encoding="utf-8", errors="ignore")):
            offenders.append(rel)
    assert not offenders, offenders
