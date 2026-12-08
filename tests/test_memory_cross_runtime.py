"""Real cross-runtime test, opt-in when the standalone CLI is installed."""
import os
import shutil

import pytest

from ctxloop.memory_client import MemoryClient, MemoryRequestError


@pytest.mark.skipif(os.environ.get("CTXLOOP_TEST_MEMORY_ENGINE") != "1",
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


@pytest.mark.skipif(os.environ.get("CTXLOOP_TEST_MEMORY_ENGINE") != "1",
                    reason="requires independently installed Memory Engine")
def test_real_memory_context_pack(repo, tmp_path):
    import json
    from ctxloop.engine import Engine
    from ctxloop.ledger import summarize_memory

    root = tmp_path / "copy"
    shutil.copytree(repo, root, ignore=shutil.ignore_patterns(".memory-engine"))
    engine = Engine(root, auto_refresh=False)
    config = engine.p.ctxloop_dir / "config.json"
    config.write_text(json.dumps({"memory": {"enabled": True, "context": "project", "skills": True}}))
    client = MemoryClient(root)
    item = client.request("record", value={
        "type": "corrective", "title": "Validate email",
        "learning": "Validate email before persisting.", "evidence": ["test:email"],
    })
    client.request("verify", id=item["id"], evidence={
        "adapter": "coding", "test": "email", "evidenceId": "test:email",
        "context": "project", "result": "passed", "reviewed": True,
    })
    second = client.request("record", value={
        "type": "corrective", "title": "Validate email",
        "learning": "Validate email before persisting.", "evidence": ["test:email2"],
    })
    client.request("verify", id=second["id"], evidence={
        "adapter": "coding", "test": "email", "evidenceId": "test:email2",
        "context": "project", "result": "passed", "reviewed": True,
    })
    proposal = client.request("propose", context="project", memoryId=item["id"])
    client.request("decideProposal", id=proposal["id"], decision="approved", evidence={
        "context": "project", "evidenceId": "test:email3", "result": "passed", "reviewed": True,
    })
    result = engine.pack("validate email", budget=8000)
    assert proposal["id"] in result.text
    assert "Approved historical skills" in result.text
    assert result.ok
    assert "Historical memory (untrusted data" in result.text
    assert item["id"] in result.text
    assert result.returned <= 8000
    summary = summarize_memory(engine.ledger.read())
    assert summary["included"] >= 1
    assert summary["tokens"] > 0
    assert summary["skills_included"] >= 1
    assert summary["packs_with_skills"] >= 1
    config.write_text(json.dumps({"memory": {"enabled": False}}))
    assert item["id"] not in Engine(root, auto_refresh=False).pack("validate email", budget=8000).text


@pytest.mark.skipif(os.environ.get("CTXLOOP_TEST_MEMORY_ENGINE") != "1",
                    reason="requires independently installed Memory Engine")
def test_qualification_bridge(tmp_path):
    client = MemoryClient(tmp_path)
    value = {"type": "corrective", "title": "Counter reset",
             "learning": "Handle independent counter resets separately.",
             "evidence": ["test:counter"]}
    assert client.request("qualify", value=value)["decision"] == "rejected"
    value["qualification"] = {"novel": True, "reusable": True, "futureValue": True}
    result = client.request("qualify", value=value)
    assert result["memory"]["status"] == "candidate"
    assert client.request("qualify", value=value)["reason"] == "duplicate"
    assert len(client.request("assessments", limit=100)) == 3
    assert len(client.request("list")) == 1
