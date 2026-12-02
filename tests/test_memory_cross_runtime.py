"""Real cross-runtime test, opt-in when the standalone CLI is installed."""
import os
import shutil

import pytest

from graphsnip.memory_client import MemoryClient, MemoryRequestError


@pytest.mark.skipif(os.environ.get("GRAPHSNIP_TEST_MEMORY_ENGINE") != "1",
                    reason="requires independently installed Memory Engine")
def test_real_memory_engine(tmp_path):
    assert shutil.which("memory-engine"), "Memory Engine CLI must be installed"
    root = tmp_path / "project"
    root.mkdir()
    other = tmp_path / "other"
    other.mkdir()
    client = MemoryClient(root)
    item = client.request("record", value={
        "type": "corrective", "title": "Pagination తెలుగు",
        "learning": "Preserve pagination edges.", "evidence": ["test:pagination"],
    })
    assert item["status"] == "candidate"
    assert client.retrieve("pagination", "project") == []
    verified = client.request("verify", id=item["id"], evidence={
        "adapter": "coding", "test": "pagination", "evidenceId": "test:pagination",
        "context": "project", "result": "passed", "reviewed": True,
    })
    assert verified["status"] == "verified"
    assert client.retrieve("pagination", "project")[0]["id"] == item["id"]
    assert client.retrieve("pagination", "other") == []
    assert MemoryClient(other).request("get", id=item["id"]) is None
    assert client.request("get", id=item["id"])["title"] == "Pagination తెలుగు"
    with pytest.raises(MemoryRequestError):
        client.request("syncBase")
    client.request("archive", id=item["id"])
    assert client.retrieve("pagination", "project") == []
