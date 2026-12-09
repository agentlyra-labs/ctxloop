from lyractx.dashboard import build_html
from lyractx.ledger import Ledger
from lyractx.project import Project


def test_benchmark_only_dashboard(tmp_path):
    project = Project(tmp_path)
    Ledger(project.lyractx_dir).record(kind="call", source="bench", tool="pack",
                                      returned=100, baseline=1000)
    html = build_html(project, "graph.html")
    overview = html.split('id="top">', 1)[1].split('</main>', 1)[0].split('id="tokens"', 1)[0]
    assert "No live usage recorded yet" in html
    assert "Estimated context tokens avoided" in overview
    assert '<div class="k-v">0</div>' in overview
    assert "900" not in overview
    assert "Benchmark estimates" in html


def test_live_usage_excludes_benchmark(tmp_path):
    project = Project(tmp_path)
    ledger = Ledger(project.lyractx_dir)
    ledger.record(kind="call", source="bench", tool="pack", returned=100, baseline=1000)
    ledger.record(kind="call", source="agent", tool="pack", returned=10, baseline=30)
    html = build_html(project, "graph.html")
    overview = html.split('id="top">', 1)[1].split('id="tokens"', 1)[0]
    assert '<div class="k-v">20</div>' in overview
    assert "1 agent · 0 CLI/shell" in overview


def test_dashboard_sections_only_report_recorded_metrics(tmp_path):
    project = Project(tmp_path)
    html = build_html(project, "graph.html")
    assert 'id="context"' in html and 'id="decision"' in html
    assert "No decision-model runs recorded" in html
    assert "Optimization overhead" in html and "Estimated cost savings" in html
    for stale in ("#63e58e", "#090f0d"):
        assert stale not in html
    Ledger(project.lyractx_dir).record(kind="context_route", source="agent", strategy="native",
                                      reason="model_unavailable", latency_ms=12)
    html = build_html(project, "graph.html")
    assert "Fallback to native" in html and "12 ms" in html
