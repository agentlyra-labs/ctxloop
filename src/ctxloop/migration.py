"""One-time migration of the local project state."""

import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory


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
