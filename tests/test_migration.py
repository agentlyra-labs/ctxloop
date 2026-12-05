import pytest

from ctxloop.migration import migrate, rollback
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
