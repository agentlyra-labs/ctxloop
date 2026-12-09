import json
from lyractx.project import Project
from lyractx.memory_client import initialize_memory, MemoryClient


def test_init_memory_preserves_config(tmp_path, monkeypatch):
    project = Project(tmp_path)
    path = project.write_default_config()
    path.write_text(json.dumps({"mode": "strict", "memory": {"context": "team"}}))
    calls = []
    monkeypatch.setattr(MemoryClient, "request", lambda self, op, **params: calls.append(op))
    initialize_memory(project)
    cfg = json.loads(path.read_text())
    assert cfg["mode"] == "strict"
    assert cfg["memory"] == {"enabled": True, "context": "team", "skills": True}
    assert calls == ["assessments"]


def test_init_memory_respects_opt_out(tmp_path, monkeypatch):
    project = Project(tmp_path)
    path = project.write_default_config()
    path.write_text('{"memory":{"enabled":false}}')
    monkeypatch.setattr(MemoryClient, "request", lambda *args: (_ for _ in ()).throw(AssertionError("unexpected request")))
    assert "disabled" in initialize_memory(project)
    assert json.loads(path.read_text())["memory"]["enabled"] is False
