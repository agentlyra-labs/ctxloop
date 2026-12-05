import json
import subprocess
import sys
from io import BytesIO, TextIOWrapper

from ctxloop.mcp_server import TOOLS, handle
from ctxloop.engine import Result
from ctxloop.contract import graph_snapshot, report_preview
from ctxloop.project import Project
from ctxloop.cli import main


def test_contract_discovery_works_without_a_project(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "ctxloop", "contract"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )
    contract = json.loads(result.stdout)
    assert contract["name"] == "ctxloop"
    assert contract["contractVersion"] == 1
    assert contract["mcp"]["tools"] == TOOLS
    assert contract["operations"]["index"]["command"] == ["build"]
    assert contract["operations"]["tokenAnalytics"]["command"] == ["stats", "--json"]
    assert not list(tmp_path.iterdir())


def test_snapshot_uses_bounded_graph_data_and_reads_report(tmp_path):
    project = Project(tmp_path)
    assert graph_snapshot(project) == {"contractVersion": 1, "graph": None, "report": None}
    assert report_preview(project) is None

    project.graph_dir.mkdir()
    nodes = [{"id": i} for i in range(110)]
    edges = [{"source": 0, "target": 1}] * 310 + [{"source": 0, "target": 109}]
    project.graph_json.write_text(json.dumps({"nodes": nodes, "links": edges}), encoding="utf-8")
    project.ctxloop_dir.mkdir()
    (project.ctxloop_dir / "dashboard.html").write_text("<h1>Report</h1>", encoding="utf-8")
    snapshot = graph_snapshot(project)
    assert snapshot["graph"]["nodeCount"] == 110
    assert len(snapshot["graph"]["nodes"]) == 100
    assert snapshot["graph"]["edgeCount"] == 311
    assert len(snapshot["graph"]["links"]) == 300
    assert snapshot["report"]["stale"] is False
    assert report_preview(project) == "<h1>Report</h1>"


def test_json_operations_use_the_same_contract_version(tmp_path, capsys, monkeypatch):
    from ctxloop import retrieval

    root = ["--root", str(tmp_path)]
    assert main(["status", "--json", *root]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "contractVersion": 1, "graph": None, "refreshing": False, "stale": None,
    }
    assert main(["stats", "--json", *root]) == 0
    stats = json.loads(capsys.readouterr().out)
    assert stats["contractVersion"] == 1
    assert stats["live"]["calls"] == stats["bench"]["calls"] == 0

    def fake_build(project, force):
        assert force
        return {"nodes": 2, "graph_json": str(project.graph_json)}

    monkeypatch.setattr(Project, "build", fake_build)
    assert main(["build", "--force", "--json", *root]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "contractVersion": 1, "action": "indexed", "graph": {"nodes": 2},
    }
    assert not Project(tmp_path).lock_path.exists()

    monkeypatch.setattr(retrieval, "run_eval", lambda root, tasks: {"tasks": []})
    assert main(["eval", "--json", *root]) == 0
    assert json.loads(capsys.readouterr().out) == {"contractVersion": 1, "evaluation": {"tasks": []}}


def test_mcp_returns_versioned_data_alongside_compatible_text():
    class ContextEngine:
        def pack(self, task, budget):
            assert (task, budget) == ("example", 500)
            return Result(text="code", returned=12, baseline=24, files=["app.py"])

    reply = handle(ContextEngine(), {
        "id": 1, "method": "tools/call",
        "params": {"name": "ctxloop_pack", "arguments": {"task": "example", "budget": 500}},
    })["result"]
    assert reply["content"] == [{"type": "text", "text": "code"}]
    assert reply["structuredContent"] == {
        "contractVersion": 1, "operation": "ctxloop_pack", "trusted": False, "text": "code",
        "data": {"ok": True, "files": ["app.py"], "returnedTokens": 12, "baselineTokens": 24, "deduped": False},
    }


def test_execution_evidence_delegates_to_local_memory_engine(tmp_path, capsys, monkeypatch):
    from ctxloop.memory_client import MemoryClient

    project = Project(tmp_path)
    project.ctxloop_dir.mkdir()
    (project.ctxloop_dir / "config.json").write_text('{"memory":{"enabled":true}}')
    payload = {"contractVersion": 1, "runId": "execution-id", "value": {"title": "Reviewed"}}
    monkeypatch.setattr(sys, "stdin", TextIOWrapper(BytesIO(json.dumps(payload).encode())))

    def record(client, operation, **params):
        assert client.root == tmp_path
        assert operation == "recordExecution"
        assert params == {"runId": payload["runId"], "value": payload["value"]}
        return {"status": "candidate"}

    monkeypatch.setattr(MemoryClient, "request", record)
    assert main(["memory-evidence", "--root", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out) == {"contractVersion": 1, "candidate": {"status": "candidate"}}
