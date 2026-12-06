import json
import sys

import pytest

from ctxloop.cli import main
from ctxloop.migration import migrate, migrate_for_init, migrate_mcp_configs, migrate_prompts, rollback
from ctxloop.project import Project


def test_init_adopts_project_state_and_claude_files(tmp_path):
    source = tmp_path / ".graphsnip"
    source.mkdir()
    (source / "config.json").write_text('{"mode":"strict"}')
    old_prompt = tmp_path / ".claude" / "commands" / "graphsnip.md"
    old_prompt.parent.mkdir(parents=True)
    prompt = b"Use the graphsnip code graph (Graphify under the hood)"
    old_prompt.write_bytes(prompt)
    mcp = tmp_path / ".mcp.json"
    raw = b'{"mcpServers":{"graphsnip":{"command":"graphsnip","args":["serve","--root","."]},"other":{}}}'
    mcp.write_bytes(raw)
    args = ["init", "--root", str(tmp_path), "--clients", "claude", "--no-build", "--no-bench"]

    assert main([*args, "--dry-run"]) == 0
    assert mcp.read_bytes() == raw
    assert source.exists()
    assert old_prompt.exists()
    assert not (tmp_path / ".ctxloop").exists()

    assert main(args) == 0
    assert not source.exists()
    assert not old_prompt.exists()
    assert sorted(path.stem for path in old_prompt.parent.glob("*.md")) == ["ctxloop", "ctxloop-deep"]
    assert set(json.loads(mcp.read_bytes())["mcpServers"]) == {"ctxloop", "other"}
    backup = tmp_path / ".ctxloop" / "migration-backup"
    assert json.loads((backup / "project-state" / "config.json").read_bytes()) == {"mode": "strict"}
    assert (backup / "integrations" / ".mcp.json").read_bytes() == raw
    assert (backup / "integrations" / old_prompt.relative_to(tmp_path)).read_bytes() == prompt
    assert main(args) == 0


def test_init_preflights_conflicts_before_migrating(tmp_path):
    source = tmp_path / ".graphsnip"
    source.mkdir()
    mcp = tmp_path / ".mcp.json"
    raw = b'{"mcpServers":{"graphsnip":{"command":"custom","args":[]},"ctxloop":{}}}'
    mcp.write_bytes(raw)
    assert main(["init", "--root", str(tmp_path), "--clients", "claude", "--no-build"]) == 2
    assert source.is_dir()
    assert not (tmp_path / ".ctxloop").exists()
    assert mcp.read_bytes() == raw


def test_init_archives_previous_migration_backup_and_can_restore_it(tmp_path):
    source = tmp_path / ".graphsnip"
    source.mkdir()
    (source / "config.json").write_text("{}")
    migrate(tmp_path)
    assert source.is_dir()
    migrate_for_init(tmp_path)
    assert not source.exists()
    assert migrate_for_init(tmp_path) is None
    rollback(tmp_path)
    assert (source / "config.json").read_text() == "{}"
    assert (tmp_path / ".ctxloop-migration-rollback" / "config.json").is_file()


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


def test_legacy_benchmark_data_is_upgraded_without_rewriting_questions(tmp_path):
    legacy = tmp_path / ".graphsnip"
    legacy.mkdir()
    data = {
        "tasks": [{"question": "Why was graphsnip used?", "graphsnip_tokens": 10, "graphsnip_hit": True}],
        "totals": {"graphsnip_tokens": 10},
    }
    (legacy / "bench.json").write_text(json.dumps(data))
    migrate(tmp_path)
    target = tmp_path / ".ctxloop" / "bench.json"
    upgraded = json.loads(target.read_bytes())
    assert upgraded == {
        "tasks": [{"question": "Why was graphsnip used?", "ctxloop_tokens": 10, "ctxloop_hit": True}],
        "totals": {"ctxloop_tokens": 10},
    }
    assert json.loads((legacy / "bench.json").read_bytes()) == data
    previous = target.read_bytes()
    migrate(tmp_path)
    assert target.read_bytes() == previous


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


def test_prompt_migration_renames_only_installer_owned_files(tmp_path):
    directory = tmp_path / ".claude" / "commands"
    directory.mkdir(parents=True)
    old = directory / "graphsnip.md"
    custom = directory / "graphsnip-deep.md"
    new = directory / "ctxloop.md"
    raw = b"Use the graphsnip code graph (Graphify under the hood)\nmcp__graphsnip__gs_pack\n"
    old.write_bytes(raw)
    custom.write_text("My custom prompt")
    assert migrate_prompts(tmp_path) == 1
    assert not old.exists()
    assert b"mcp__ctxloop__ctxloop_pack" in new.read_bytes()
    assert custom.read_text() == "My custom prompt"
    assert migrate_prompts(tmp_path) == 0
    assert migrate_prompts(tmp_path, rollback_changes=True) == 1
    assert old.read_bytes() == raw
    assert not new.exists()
    assert migrate_prompts(tmp_path, rollback_changes=True) == 0


def test_prompt_migration_refuses_to_replace_an_existing_prompt(tmp_path):
    directory = tmp_path / ".github" / "prompts"
    directory.mkdir(parents=True)
    old = directory / "graphsnip.prompt.md"
    old.write_text("Use the graphsnip code graph (Graphify under the hood)")
    new = directory / "ctxloop.prompt.md"
    new.write_text("User-authored prompt")
    with pytest.raises(ValueError, match="already exists"):
        migrate_prompts(tmp_path)
    assert old.exists()
    assert new.read_text() == "User-authored prompt"


def test_user_codex_migration_preserves_the_registered_absolute_project(tmp_path):
    path = tmp_path / "config.toml"
    project = str(tmp_path / "graphsnip demo")
    args = json.dumps(["serve", "--root", project])
    original = (
        '# graphsnip:begin\n[mcp_servers.graphsnip]\ncommand = "graphsnip"\n'
        f'args = {args}\n[profiles.graphsnip-light]\nmodel = "graphsnip-demo"\n# graphsnip:end\n'
    ).encode()
    path.write_bytes(original)
    assert migrate_mcp_configs(tmp_path, user_codex=True) == 1
    migrated = path.read_bytes()
    assert json.dumps(sys.executable).encode() in migrated
    assert json.dumps(["-m", "ctxloop", "serve", "--root", project]).encode() in migrated
    assert b'[profiles.ctxloop-light]\nmodel = "graphsnip-demo"' in migrated
    assert migrate_mcp_configs(tmp_path, user_codex=True, rollback_changes=True) == 1
    assert path.read_bytes() == original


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
