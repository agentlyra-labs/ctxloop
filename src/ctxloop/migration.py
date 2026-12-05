"""One-time migration of the local project state."""

import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def migrate_mcp_configs(root: Path, *, rollback_changes: bool = False) -> int:
    """Migrate project-local JSON MCP registrations and retain exact backups."""
    changes = []
    for relative, group in ((".mcp.json", "mcpServers"), (".vscode/mcp.json", "servers")):
        path = root / relative
        backup = path.with_name(path.name + ".ctxloop-migration-backup")
        if path.resolve() != path or backup.resolve() != backup:
            raise ValueError(f"Linked configuration cannot be migrated: {relative}")
        if not path.is_file():
            continue
        original = backup if rollback_changes else path
        if not original.is_file():
            continue
        raw = original.read_bytes()
        config = json.loads(raw)
        servers = config.get(group) if isinstance(config, dict) else None
        if not isinstance(servers, dict) or "graphsnip" not in servers:
            continue
        if "ctxloop" in servers:
            raise ValueError(f"CtxLoop registration already exists: {relative}")
        old = servers["graphsnip"]
        if not isinstance(old, dict):
            raise ValueError(f"Invalid legacy registration: {relative}")
        args = old.get("args")
        if args not in (["serve", "--root", "."], ["-m", "graphsnip", "serve", "--root", "."]):
            raise ValueError(f"Custom legacy registration requires manual migration: {relative}")
        command = old.get("command")
        if not isinstance(command, str):
            raise ValueError(f"Invalid legacy command: {relative}")
        if args[0] == "serve" and Path(command).name.lower() not in ("graphsnip", "graphsnip.exe"):
            raise ValueError(f"Custom legacy command requires manual migration: {relative}")
        servers["ctxloop"] = {
            **servers.pop("graphsnip"),
            "command": sys.executable,
            "args": ["-m", "ctxloop", "serve", "--root", "."],
        }
        migrated = (json.dumps(config, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        if rollback_changes:
            current = path.read_bytes()
            if current == raw:
                continue
            if current != migrated:
                raise ValueError(f"Configuration changed since migration: {relative}")
        elif backup.exists() and backup.read_bytes() != raw:
            raise ValueError(f"Existing backup differs from source: {relative}")
        changes.append((path, backup, raw, migrated))

    for path, backup, raw, migrated in changes:
        if not rollback_changes and not backup.exists():
            with backup.open("xb") as handle:
                handle.write(raw)
        with TemporaryDirectory(prefix=".ctxloop-mcp-", dir=path.parent) as temporary:
            staged = Path(temporary) / path.name
            staged.write_bytes(raw if rollback_changes else migrated)
            staged.replace(path)
    return len(changes)


def migrate(root: Path) -> str:
    legacy = root / ".graphsnip"
    active = root / ".ctxloop"
    marker = ".namespace-migration-v1"
    if active.exists() or active.is_symlink():
        if not active.is_symlink() and (active / marker).is_file():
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
        (staged / marker).touch(exist_ok=False)
        staged.rename(active)
    return "Project state migrated. The original directory is the rollback backup."


def rollback(root: Path) -> str:
    active = root / ".ctxloop"
    archive = root / ".ctxloop-migration-rollback"
    legacy = root / ".graphsnip"
    if active.is_symlink() or legacy.is_symlink() or not legacy.is_dir():
        raise ValueError("The original backup must be present and both paths must be local.")
    if not (active / ".namespace-migration-v1").is_file():
        return "No migrated project state to roll back."
    if archive.exists() or archive.is_symlink():
        raise ValueError("The rollback archive already exists.")
    active.rename(archive)
    return "Original backup preserved. Migrated state moved to .ctxloop-migration-rollback."
