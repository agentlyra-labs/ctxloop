import json
import subprocess

import pytest

from graphsnip.memory_client import MemoryClient, MemoryUnavailable, MemoryRequestError


def test_retrieve_protocol_and_project_scope(tmp_path, monkeypatch):
    monkeypatch.setattr("shutil.which", lambda _: "/mock/memory-engine")
    def run(command, **kwargs):
        assert command == ["/mock/memory-engine"]
        assert kwargs["cwd"] == tmp_path.resolve()
        assert kwargs["timeout"] == 2
        assert json.loads(kwargs["input"]) == {
            "version": 1, "operation": "retrieve",
            "params": {"query": "pagination", "context": "project", "adapter": "coding"},
        }
        return subprocess.CompletedProcess(command, 0, b'{"version":1,"ok":true,"result":[]}', b"")
    monkeypatch.setattr("subprocess.run", run)
    assert MemoryClient(tmp_path, timeout=2).retrieve("pagination", "project") == []


def test_missing_engine_fails_open_only_when_requested(tmp_path, monkeypatch):
    monkeypatch.setattr("shutil.which", lambda _: None)
    client = MemoryClient(tmp_path)
    with pytest.raises(MemoryUnavailable):
        client.retrieve("pagination", "project")
    assert client.retrieve_optional("pagination", "project") == []


def test_rejected_request_is_not_silenced(tmp_path, monkeypatch):
    monkeypatch.setattr("shutil.which", lambda _: "/mock/memory-engine")
    monkeypatch.setattr("subprocess.run", lambda *a, **k:
        subprocess.CompletedProcess(a[0], 1, b'{"version":1,"ok":false,"error":"rejected"}', b""))
    with pytest.raises(MemoryRequestError):
        MemoryClient(tmp_path).retrieve_optional("pagination", "project")


def test_timeout(tmp_path, monkeypatch):
    monkeypatch.setattr("shutil.which", lambda _: "/mock/memory-engine")
    def run(*a, **k):
        raise subprocess.TimeoutExpired(a[0], k["timeout"])
    monkeypatch.setattr("subprocess.run", run)
    assert MemoryClient(tmp_path).retrieve_optional("pagination", "project") == []
