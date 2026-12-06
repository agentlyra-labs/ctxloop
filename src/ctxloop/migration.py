"""One-time migration of the local project state."""

import json
import os
import re
import shlex
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def _migrate_guidance(raw: bytes, relative: str, *, user_codex: bool = False) -> bytes:
    toml = user_codex or relative == ".codex/config.toml"
    begin, end = (
        (b"# graphsnip:begin", b"# graphsnip:end")
        if toml else (b"<!-- graphsnip:begin -->", b"<!-- graphsnip:end -->")
    )
    if begin not in raw and end not in raw:
        return raw
    if raw.count(begin) != 1 or raw.count(end) != 1 or raw.index(begin) > raw.index(end):
        raise ValueError(f"Malformed legacy managed block: {relative}")
    before, _, remainder = raw.partition(begin)
    body, _, after = remainder.partition(end)
    outside = before + after
    if begin.replace(b"graphsnip", b"ctxloop") in outside:
        raise ValueError(f"CtxLoop managed block already exists: {relative}")
    if toml:
        if re.search(rb"(?m)^\s*\[(?:mcp_servers\.ctxloop|profiles\.ctxloop-[^\]]+)\]", outside):
            raise ValueError(f"CtxLoop TOML registration already exists: {relative}")
        newline = b"\r\n" if b"\r\n" in body else b"\n"
        def replace_command(match: re.Match[bytes]) -> bytes:
            command, args = (json.loads(value) for value in match.groups())
            _validate_launcher(command, args, relative, user_codex=user_codex)
            migrated_args = ["-m", "ctxloop", "serve", "--root", args[-1]]
            return (
                b"command = " + json.dumps(sys.executable).encode() + newline
                + b"args = " + json.dumps(migrated_args).encode()
            )

        body, count = re.subn(
            rb'(?m)^command = ([^\r\n]+)\r?\nargs = (\[[^\r\n]*\])',
            replace_command,
            body,
        )
        if count != 1 or b"[mcp_servers.graphsnip]" not in body:
            raise ValueError(f"Custom legacy TOML requires manual migration: {relative}")
        managed = body.replace(b"[mcp_servers.graphsnip]", b"[mcp_servers.ctxloop]")
        managed = managed.replace(b"[profiles.graphsnip-", b"[profiles.ctxloop-")
    else:
        managed = body.replace(b"graphsnip", b"ctxloop").replace(b"GraphSnip", b"CtxLoop")
        managed = re.sub(rb"(?<![A-Za-z0-9])gs_", b"ctxloop_", managed)
    return before + begin.replace(b"graphsnip", b"ctxloop") + managed + end.replace(b"graphsnip", b"ctxloop") + after


def _backup_path(path: Path, root: Path, backup_root: Path | None, rollback_changes: bool) -> Path:
    adjacent = path.with_name(path.name + ".ctxloop-migration-backup")
    if backup_root is None:
        return adjacent
    nested = backup_root / path.relative_to(root)
    if rollback_changes and not nested.exists() and not nested.is_symlink():
        return adjacent
    return nested


def _project_backup(root: Path) -> Path:
    return root / ".ctxloop" / "migration-backup"


def migrate_mcp_configs(root: Path, *, rollback_changes: bool = False, user_codex: bool = False,
                        automatic: bool = False, preview: bool = False) -> int:
    """Migrate project-local registrations and managed blocks with exact backups."""
    changes = []
    configs = {
        ".mcp.json": "mcpServers",
        ".vscode/mcp.json": "servers",
        ".claude/settings.json": None,
        ".codex/config.toml": None,
        "CLAUDE.md": None,
        "AGENTS.md": None,
        ".github/copilot-instructions.md": None,
    }
    if user_codex:
        configs = {"config.toml": None}
    backup_root = _project_backup(root) / "integrations" if not user_codex and (automatic or rollback_changes) else None
    for relative, group in configs.items():
        path = root / relative
        backup = _backup_path(path, root, backup_root, rollback_changes)
        if path.resolve() != path or backup.resolve() != backup:
            raise ValueError(f"Linked configuration cannot be migrated: {relative}")
        if not path.is_file():
            continue
        original = backup if rollback_changes else path
        if not original.is_file():
            continue
        raw = original.read_bytes()
        if automatic and b"graphsnip" not in raw.lower():
            continue
        if relative == ".claude/settings.json":
            migrated = _migrate_claude_settings(raw)
        elif group is None:
            migrated = _migrate_guidance(raw, relative, user_codex=user_codex)
        else:
            migrated = _migrate_registration(raw, relative, group)
        if migrated == raw:
            continue
        if rollback_changes:
            current = path.read_bytes()
            if current == raw:
                continue
            if current != migrated:
                raise ValueError(f"Configuration changed since migration: {relative}")
        elif backup.exists() and backup.read_bytes() != raw:
            raise ValueError(f"Existing backup differs from source: {relative}")
        changes.append((path, backup, raw, migrated))

    if preview:
        return len(changes)
    for path, backup, raw, migrated in changes:
        if not rollback_changes and not backup.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            with backup.open("xb") as handle:
                handle.write(raw)
        with TemporaryDirectory(prefix=".ctxloop-mcp-", dir=path.parent) as temporary:
            staged = Path(temporary) / path.name
            staged.write_bytes(raw if rollback_changes else migrated)
            staged.replace(path)
    return len(changes)


def _validate_launcher(command, args, relative: str, *, user_codex: bool = False) -> None:
    if user_codex and isinstance(args, list) and args and isinstance(args[-1], str) and Path(args[-1]).is_absolute():
        args = [*args[:-1], "."]
    if not isinstance(command, str) or args not in (
        ["serve", "--root", "."], ["-m", "graphsnip", "serve", "--root", "."],
    ):
        raise ValueError(f"Custom legacy registration requires manual migration: {relative}")
    if args[0] == "serve" and re.split(r"[/\\]", command)[-1].lower() not in ("graphsnip", "graphsnip.exe"):
        raise ValueError(f"Custom legacy command requires manual migration: {relative}")


def _migrate_claude_settings(raw: bytes) -> bytes:
    settings = json.loads(raw)
    if not isinstance(settings, dict):
        raise ValueError("Claude settings must be a JSON object.")
    changed = False
    for rule in settings.get("hooks", {}).get("PreToolUse", []):
        for hook in rule.get("hooks", []):
            command = hook.get("command")
            if hook.get("type") != "command" or not isinstance(command, str):
                continue
            suffix = " hook pretooluse"
            if not command.endswith(suffix):
                continue
            launcher = command.removesuffix(suffix)
            executable = launcher.removesuffix(" -m graphsnip")
            basename = re.split(r"[/\\]", executable)[-1].lower()
            generated = basename in (
                ("python", "python.exe", "python3") if launcher != executable
                else ("graphsnip", "graphsnip.exe")
            )
            if not generated or any(character in launcher for character in "&|;<>\r\n"):
                continue
            if rule.get("matcher") != "Read|Grep|Bash":
                raise ValueError("Custom legacy hook requires manual migration.")
            if os.name == "nt" and any(character in sys.executable for character in '%!"'):
                raise ValueError("Python executable path requires manual hook migration.")
            python = f'"{sys.executable}"' if os.name == "nt" else shlex.quote(sys.executable)
            hook["command"] = f"{python} -m ctxloop hook pretooluse"
            changed = True
    for key in ("allow", "deny", "ask"):
        entries = settings.get("permissions", {}).get(key, [])
        for index, permission in enumerate(entries):
            if isinstance(permission, str) and (
                permission == "mcp__graphsnip" or permission.startswith("mcp__graphsnip__")
            ):
                entries[index] = re.sub(r"^mcp__graphsnip(__gs_)?", lambda match: (
                    "mcp__ctxloop__ctxloop_" if match[1] else "mcp__ctxloop"
                ), permission)
                changed = True
    if not changed:
        return raw
    return (json.dumps(settings, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _migrate_registration(raw: bytes, relative: str, group: str) -> bytes:
    config = json.loads(raw)
    servers = config.get(group) if isinstance(config, dict) else None
    if not isinstance(servers, dict) or "graphsnip" not in servers:
        return raw
    if "ctxloop" in servers:
        raise ValueError(f"CtxLoop registration already exists: {relative}")
    old = servers["graphsnip"]
    if not isinstance(old, dict):
        raise ValueError(f"Invalid legacy registration: {relative}")
    _validate_launcher(old.get("command"), old.get("args"), relative)
    servers["ctxloop"] = {
        **servers.pop("graphsnip"),
        "command": sys.executable,
        "args": ["-m", "ctxloop", "serve", "--root", "."],
    }
    return (json.dumps(config, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


_PROMPTS = (
    ".claude/commands/graphsnip.md",
    ".claude/commands/graphsnip-deep.md",
    ".claude/agents/graphsnip-explorer.md",
    ".claude/agents/graphsnip-standard.md",
    ".claude/agents/graphsnip-heavy.md",
    ".github/prompts/graphsnip.prompt.md",
    ".github/prompts/graphsnip-deep.prompt.md",
)


def migrate_prompts(root: Path, *, rollback_changes: bool = False, user_codex: bool = False,
                    automatic: bool = False, preview: bool = False) -> int:
    """Rename installer-owned project prompts, retaining the original bytes."""
    changes = []
    backup_root = _project_backup(root) / "integrations" if not user_codex and (automatic or rollback_changes) else None
    for relative in (("graphsnip.md",) if user_codex else _PROMPTS):
        old = root / relative
        new = old.with_name(old.name.replace("graphsnip", "ctxloop"))
        backup = _backup_path(old, root, backup_root, rollback_changes)
        if any(path.resolve() != path for path in (old, new, backup)):
            raise ValueError(f"Linked prompt requires manual migration: {relative}")
        source = backup if rollback_changes else old
        if not source.is_file():
            continue
        raw = source.read_bytes()
        owned = b"Use the graphsnip code graph (Graphify under the hood)" in raw
        if old.name == "graphsnip-explorer.md":
            owned = b"name: graphsnip-explorer" in raw and b"You explore a codebase through the graphsnip tools" in raw
        if not owned:
            continue
        migrated = raw.replace(b"graphsnip", b"ctxloop").replace(b"GraphSnip", b"CtxLoop")
        migrated = re.sub(rb"(?<![A-Za-z0-9])gs_", b"ctxloop_", migrated)
        if rollback_changes:
            if not new.exists() and old.is_file() and old.read_bytes() == raw:
                continue
            if not new.is_file() or new.read_bytes() != migrated:
                raise ValueError(f"Migrated prompt changed or is missing: {relative}")
            if old.exists() and (not old.is_file() or old.read_bytes() != raw):
                raise ValueError(f"Original prompt path has been reused: {relative}")
        else:
            existing_backup = backup.is_file() and backup.read_bytes() == raw
            if backup.exists() and not existing_backup:
                raise ValueError(f"Existing backup differs from source: {relative}")
            if new.exists() and not (existing_backup and new.is_file() and new.read_bytes() == migrated):
                raise ValueError(f"CtxLoop prompt already exists: {relative}")
        changes.append((old, new, backup, raw, migrated))

    if preview:
        return len(changes)
    for old, new, backup, raw, migrated in changes:
        if rollback_changes:
            if not old.exists():
                with old.open("xb") as handle:
                    handle.write(raw)
            new.unlink()
        else:
            if not backup.exists():
                backup.parent.mkdir(parents=True, exist_ok=True)
                with backup.open("xb") as handle:
                    handle.write(raw)
            if not new.exists():
                with new.open("xb") as handle:
                    handle.write(migrated)
            old.unlink()
    return len(changes)


def _upgrade_artifacts(folder: Path) -> None:
    bench = folder / "bench.json"
    if bench.is_file():
        if bench.is_symlink():
            raise ValueError("Linked benchmark data cannot be migrated.")
        document = json.loads(bench.read_bytes())
        if not isinstance(document, dict) or not isinstance(document.get("tasks"), list) or not isinstance(document.get("totals"), dict):
            raise ValueError("Invalid legacy benchmark data.")
        changed = False
        for row in [*document["tasks"], document["totals"]]:
            if not isinstance(row, dict):
                raise ValueError("Invalid legacy benchmark entry.")
            for key in ("tokens", "hit", "has_code"):
                old, new = "graphsnip_" + key, "ctxloop_" + key
                if old not in row:
                    continue
                if new in row and row[new] != row[old]:
                    raise ValueError("Conflicting benchmark values require manual migration.")
                row[new] = row.pop(old)
                changed = True
        if changed:
            with TemporaryDirectory(prefix=".ctxloop-bench-", dir=folder) as temporary:
                target = Path(temporary) / bench.name
                target.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                target.replace(bench)


def migrate(root: Path) -> str:
    legacy = root / ".graphsnip"
    active = root / ".ctxloop"
    marker = ".namespace-migration-v1"
    if active.exists() or active.is_symlink():
        if not active.is_symlink() and (active / marker).is_file():
            _upgrade_artifacts(active)
            return "Project state already migrated."
        raise ValueError("The destination already exists. Resolve the conflict before migrating.")
    if not legacy.exists() and not legacy.is_symlink():
        return "No legacy project state found."
    if legacy.is_symlink() or not legacy.is_dir():
        raise ValueError("The source must be a real project directory.")
    for path in legacy.rglob("*"):
        if path.is_symlink() or path.resolve() != legacy / path.relative_to(legacy):
            raise ValueError("Linked project state cannot be migrated.")
        if not path.is_dir() and not path.is_file():
            raise ValueError("Project state contains a special file.")
    if (legacy / "refresh.lock").exists():
        raise ValueError("Stop refreshes and clear the refresh lock before migrating.")
    with TemporaryDirectory(prefix=".ctxloop-migrate-", dir=root) as temporary:
        staged = Path(temporary) / "state"
        shutil.copytree(legacy, staged)
        for name in ("config.json", "manifest.json"):
            path = staged / name
            if path.exists() and not isinstance(json.loads(path.read_text(encoding="utf-8")), dict):
                raise ValueError(f"{name} must contain a JSON object.")
        _upgrade_artifacts(staged)
        (staged / marker).touch(exist_ok=False)
        staged.rename(active)
    return "Project state migrated. The original directory is the rollback backup."


def migrate_for_init(root: Path) -> str | None:
    """Adopt known project-local state and registrations before building or installing."""
    legacy = root / ".graphsnip"
    active = root / ".ctxloop"
    backup = _project_backup(root) / "project-state"
    has_legacy_state = legacy.exists() or legacy.is_symlink()
    if has_legacy_state:
        if legacy.is_symlink() or not legacy.is_dir() or legacy.resolve() != legacy:
            raise ValueError("Legacy project state must be a local directory.")
        if backup.resolve() != backup or backup.exists():
            raise ValueError("A migration backup already exists. Resolve the conflict before migrating.")
        if (legacy / "refresh.lock").exists():
            raise ValueError("Stop the legacy refresh before migrating project state.")
    configs = migrate_mcp_configs(root, automatic=True, preview=True)
    prompts = migrate_prompts(root, automatic=True, preview=True)
    if has_legacy_state:
        migrate(root)
    if configs:
        migrate_mcp_configs(root, automatic=True)
    if prompts:
        migrate_prompts(root, automatic=True)
    if has_legacy_state:
        backup.parent.mkdir(parents=True, exist_ok=True)
        legacy.rename(backup)
    if has_legacy_state or configs or prompts:
        return "Migrated legacy project files. Backups are in .ctxloop/migration-backup."
    return None


def rollback(root: Path) -> str:
    active = root / ".ctxloop"
    archive = root / ".ctxloop-migration-rollback"
    legacy = root / ".graphsnip"
    nested = _project_backup(root) / "project-state"
    restore_nested = not legacy.exists()
    backup = nested if restore_nested else legacy
    if active.is_symlink() or legacy.is_symlink() or backup.resolve() != backup or not backup.is_dir():
        raise ValueError("The original backup must be present and both paths must be local.")
    if not (active / ".namespace-migration-v1").is_file():
        return "No migrated project state to roll back."
    if archive.exists() or archive.is_symlink():
        raise ValueError("The rollback archive already exists.")
    active.rename(archive)
    if restore_nested:
        try:
            (archive / nested.relative_to(active)).rename(legacy)
        except OSError:
            archive.rename(active)
            raise
    return "Original backup preserved. Migrated state moved to .ctxloop-migration-rollback."
