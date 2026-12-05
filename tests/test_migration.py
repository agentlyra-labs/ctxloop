import json

import pytest

from ctxloop.migration import migrate, migrate_mcp_configs, rollback
from ctxloop.project import Project


def test_migration_preserves_backup_and_rollback_preserves_new_state(tmp_path):
    source = tmp_path / ".graphsnip"
    source.mkdir()
    (source / "config.json").write_text('{"mode":"strict"}')
    migrate(tmp_path)
    active = tmp_path / ".ctxloop"
    assert (active / "config.json").read_bytes() == (source / "config.json").read_bytes()
    (active / "new.txt").write_text("new state")
    assert "already migrated" in migrate(tmp_path)
    rollback(tmp_path)
    assert not active.exists()
    assert (tmp_path / ".ctxloop-migration-rollback" / "new.txt").exists()
    assert source.is_dir()


def test_migration_rejects_invalid_json_without_creating_destination(tmp_path):
    source = tmp_path / ".graphsnip"
    source.mkdir()
    (source / "config.json").write_text("[]")
    with pytest.raises(ValueError):
        migrate(tmp_path)
    assert not (tmp_path / ".ctxloop").exists()


def test_mcp_registration_migration_preserves_other_entries_and_rolls_back(tmp_path):
    path = tmp_path / ".mcp.json"
    raw = b'{"mcpServers":{"graphsnip":{"command":"graphsnip","args":["serve","--root","."]},"other":{"command":"other"}}}'
    path.write_bytes(raw)
    assert migrate_mcp_configs(tmp_path) == 1
    servers = json.loads(path.read_bytes())["mcpServers"]
    assert set(servers) == {"ctxloop", "other"}
    assert servers["other"] == {"command": "other"}
    assert servers["ctxloop"]["args"] == ["-m", "ctxloop", "serve", "--root", "."]
    assert migrate_mcp_configs(tmp_path) == 0
    assert migrate_mcp_configs(tmp_path, rollback_changes=True) == 1
    assert path.read_bytes() == raw
    assert migrate_mcp_configs(tmp_path, rollback_changes=True) == 0


def test_mcp_rollback_refuses_to_overwrite_later_edits(tmp_path):
    path = tmp_path / ".mcp.json"
    path.write_text('{"mcpServers":{"graphsnip":{"command":"graphsnip","args":["serve","--root","."]}}}')
    migrate_mcp_configs(tmp_path)
    path.write_text("{}")
    with pytest.raises(ValueError, match="changed since migration"):
        migrate_mcp_configs(tmp_path, rollback_changes=True)
    assert path.read_text() == "{}"


def test_managed_blocks_preserve_surrounding_content_and_rollback(tmp_path):
    instructions = tmp_path / "AGENTS.md"
    original = b"Keep graphsnip in this history note.\r\n<!-- graphsnip:begin -->\r\nUse gs_pack.\r\n<!-- graphsnip:end -->\r\n"
    instructions.write_bytes(original)
    config = tmp_path / ".codex" / "config.toml"
    config.parent.mkdir()
    original_config = (
        b'model = "custom"\n# graphsnip:begin\n[mcp_servers.graphsnip]\n'
        b'command = "graphsnip"\nargs = ["serve", "--root", "."]\n# graphsnip:end\n'
    )
    config.write_bytes(original_config)
    assert migrate_mcp_configs(tmp_path) == 2
    assert instructions.read_bytes() == original.replace(
        b"<!-- graphsnip:", b"<!-- ctxloop:"
    ).replace(b"gs_pack", b"ctxloop_pack")
    assert b'[mcp_servers.ctxloop]' in config.read_bytes()
    assert b'args = ["-m", "ctxloop", "serve", "--root", "."]' in config.read_bytes()
    assert migrate_mcp_configs(tmp_path, rollback_changes=True) == 2
    assert instructions.read_bytes() == original
    assert config.read_bytes() == original_config


def test_claude_migration_preserves_unrelated_hooks_and_permissions(tmp_path):
    path = tmp_path / ".claude" / "settings.json"
    path.parent.mkdir()
    raw = json.dumps({
        "hooks": {"PreToolUse": [{"matcher": "Read|Grep|Bash", "hooks": [
            {"type": "command", "command": "graphsnip hook pretooluse"},
            {"type": "command", "command": "another hook pretooluse"},
        ]}]},
        "permissions": {"allow": ["mcp__graphsnip", "Read"]},
    })
    path.write_text(raw)
    assert migrate_mcp_configs(tmp_path) == 1
    settings = json.loads(path.read_bytes())
    hooks = settings["hooks"]["PreToolUse"][0]["hooks"]
    assert hooks[0]["command"].endswith(" -m ctxloop hook pretooluse")
    assert hooks[1]["command"] == "another hook pretooluse"
    assert settings["permissions"]["allow"] == ["mcp__ctxloop", "Read"]
    assert migrate_mcp_configs(tmp_path, rollback_changes=True) == 1
    assert path.read_text() == raw


def test_project_reads_are_confined_to_the_project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    secret = tmp_path / "outside.py"
    secret.write_text("outside", encoding="utf-8")
    (root / "inside.py").write_text("inside", encoding="utf-8")
    project = Project(root)
    assert project.read("inside.py") == "inside"
    assert project.read("../outside.py") is None
    assert project.read(str(secret)) is None


def test_project_reads_reject_links_to_files_outside_the_project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    secret = tmp_path / "outside.py"
    secret.write_text("outside", encoding="utf-8")
    try:
        (root / "link.py").symlink_to(secret)
    except OSError:
        pytest.skip("Platform policy does not permit creating symbolic links")
    assert Project(root).read("link.py") is None
