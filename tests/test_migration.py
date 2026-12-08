"""Migration safeguards for renamed project data and IDE integrations."""
import json

from ctxloop.installer import _migrate_legacy_install
from ctxloop.project import Project


def test_moves_existing_project_state_without_recreating_legacy_folder(tmp_path):
    old = tmp_path / ".graphsnip"
    old.mkdir()
    (old / "config.json").write_text('{"memory": {"enabled": true}}', encoding="utf-8")
    (old / "ledger.jsonl").write_text('{"kind":"memory"}\n', encoding="utf-8")

    project = Project(tmp_path)

    assert project.ctxloop_dir == tmp_path / ".ctxloop"
    assert not old.exists()
    assert (project.ctxloop_dir / "ledger.jsonl").exists()
    assert project.config()["memory"]["enabled"] is True


def test_keeps_both_state_directories_if_target_already_exists(tmp_path):
    old = tmp_path / ".graphsnip"
    old.mkdir()
    current = tmp_path / ".ctxloop"
    current.mkdir()
    (old / "important.txt").write_text("older data", encoding="utf-8")
    (current / "important.txt").write_text("newer data", encoding="utf-8")

    project = Project(tmp_path)

    assert project.ctxloop_dir == current
    assert (old / "important.txt").read_text(encoding="utf-8") == "older data"
    assert (current / "important.txt").read_text(encoding="utf-8") == "newer data"


def test_legacy_installer_cleanup_preserves_unrelated_integrations(tmp_path):
    (tmp_path / ".mcp.json").write_text(
        json.dumps({"mcpServers": {"graphsnip": {"command": "legacy"}, "my-server": {"command": "my-cli"}}}),
        encoding="utf-8",
    )
    (tmp_path / "CLAUDE.md").write_text(
        "Personal notes\n<!-- graphsnip:begin -->\nlegacy content\n<!-- graphsnip:end -->\n",
        encoding="utf-8",
    )
    settings = tmp_path / ".claude" / "settings.json"
    settings.parent.mkdir()
    settings.write_text(
        json.dumps({
            "hooks": {"PreToolUse": [
                {"hooks": [{"command": "graphsnip hook pretooluse"}]},
                {"hooks": [{"command": "other-cli hook"}]},
            ]},
            "permissions": {"allow": ["mcp__graphsnip", "mcp__other"]},
        }),
        encoding="utf-8",
    )

    removed = _migrate_legacy_install(tmp_path, ["claude"], "project")

    assert removed
    assert json.loads((tmp_path / ".mcp.json").read_text())["mcpServers"] == {
        "my-server": {"command": "my-cli"}
    }
    assert (tmp_path / "CLAUDE.md").read_text().strip() == "Personal notes"
    new_settings = json.loads(settings.read_text())
    assert len(new_settings["hooks"]["PreToolUse"]) == 1
    assert new_settings["permissions"]["allow"] == ["mcp__other"]
