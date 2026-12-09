from types import SimpleNamespace

from lyractx.ledger import Ledger, summarize, summarize_memory
from lyractx.mcp_server import handle


def test_memory_ledger_is_separate_from_savings(tmp_path):
    ledger = Ledger(tmp_path)
    ledger.record(kind="call", source="agent", returned=200, baseline=500)
    ledger.record(kind="memory", source="agent", outcome="success",
                  retrieved=3, included=2, tokens=50)
    ledger.record(kind="memory", source="agent", outcome="unavailable")
    ledger.record(kind="memory", source="bench", outcome="rejected")
    rows = ledger.read()
    assert summarize(rows)["saved"] == 300
    assert summarize(rows)["calls"] == 1
    assert summarize_memory(rows, {"agent"}) == {
        "attempts": 2, "successful": 1, "unavailable": 1, "rejected": 0,
        "retrieved": 3, "included": 2, "packs_with_memory": 1, "skills_included": 0, "packs_with_skills": 0, "tokens": 50,
    }


def test_mcp_memory_disabled(tmp_path):
    engine = SimpleNamespace(p=SimpleNamespace(root=tmp_path, lyractx_dir=tmp_path / '.lyractx', config=lambda: {}))
    response = handle(engine, {"id": 1, "method": "tools/call",
                              "params": {"name": "lyractx_memory_stats"}})
    assert response["result"]["isError"] is True
    assert "disabled" in response["result"]["content"][0]["text"]


def test_mcp_does_not_expose_review_operations():
    response = handle(None, {"id": 1, "method": "tools/list"})
    names = {tool["name"] for tool in response["result"]["tools"]}
    assert {"lyractx_memory_record", "lyractx_memory_search", "lyractx_skill_propose"} <= names
    assert not {"lyractx_memory_verify", "lyractx_skill_approve", "lyractx_skill_decide"} & names
