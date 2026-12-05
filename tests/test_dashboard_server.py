import json
import re
import subprocess
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

import pytest

from ctxloop.dashboard import _live_graph
from ctxloop.project import Project


def test_managed_session_requires_token_and_exits_on_parent_close(tmp_path):
    report = tmp_path / ".ctxloop" / "dashboard.html"
    report.parent.mkdir()
    report.write_text("<h1>Local report</h1>", encoding="utf-8")
    origin = "http://127.0.0.1:12345"
    with subprocess.Popen(
        [sys.executable, "-m", "ctxloop", "dashboard", "--parent-origin", origin],
        cwd=tmp_path, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ) as child:
        try:
            session = json.loads(child.stdout.readline())
            url = session["url"]
            assert session["contractVersion"] == 1
            assert session["lifecycle"] == "stdin-eof"
            assert urlsplit(url).hostname == "127.0.0.1"
            with urlopen(url, timeout=5) as response:
                assert b"Local report" in response.read()
                assert response.headers["Cache-Control"] == "no-store"
                assert f"frame-ancestors {origin}" in response.headers["Content-Security-Policy"]
            with pytest.raises(HTTPError, match="404"):
                urlopen(url + "unexpected", timeout=5)
            with pytest.raises(HTTPError, match="404"):
                urlopen(Request(url, headers={"Host": "example.test"}), timeout=5)
            child.stdin.close()
            assert child.wait(timeout=5) == 0
        finally:
            if child.poll() is None:
                child.kill()


def test_dashboard_rejects_non_loopback_parent(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "ctxloop", "dashboard", "--parent-origin", "http://example.test:12345"],
        cwd=tmp_path, capture_output=True, timeout=5,
    )
    assert result.returncode == 1
    assert not result.stdout


def test_live_dashboard_reuses_the_report_renderer_with_nonce(tmp_path):
    with subprocess.Popen(
        [sys.executable, "-m", "ctxloop", "dashboard", "--live"],
        cwd=tmp_path, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ) as child:
        try:
            session = json.loads(child.stdout.readline())
            with urlopen(session["url"], timeout=5) as response:
                html = response.read().decode()
                policy = response.headers["Content-Security-Policy"]
            nonce = re.search(r"'nonce-([^']+)'", policy)[1]
            assert f'<script nonce="{nonce}">' in html
            assert "Dashboard sections" in html
            assert "ctxloop.theme" in html
            assert 'id="dashboard-refresh"' in html
            assert "<iframe" not in html
            assert not (tmp_path / ".ctxloop").exists()
            child.stdin.close()
            assert child.wait(timeout=5) == 0
        finally:
            if child.poll() is None:
                child.kill()


def test_graph_labels_are_encoded_for_the_dashboard(tmp_path):
    project = Project(tmp_path)
    project.graph_dir.mkdir()
    label = '"><img src=x onerror=alert(1)>'
    project.graph_json.write_text(json.dumps({
        "nodes": [{"id": "a", "label": label}, {"id": "b"}],
        "links": [{"source": "a", "target": "b"}],
    }), encoding="utf-8")
    html = _live_graph(project)
    assert 'id="graph-node"' in html
    assert "<img" not in html
    assert "&lt;img" in html
