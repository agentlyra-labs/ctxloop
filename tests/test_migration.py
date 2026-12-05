import pytest

from ctxloop.migration import migrate, rollback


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
