import json
import subprocess
import sys

from ctxloop.mcp_server import TOOLS
from ctxloop.contract import graph_snapshot, report_preview
from ctxloop.project import Project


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
