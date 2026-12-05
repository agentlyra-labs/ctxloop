import json
import os
import re
import subprocess
import sys
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from html import escape
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

import pytest

from ctxloop.dashboard import _live_graph
from ctxloop.dashboard_server import _memory_action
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


def test_dashboard_sessions_do_not_share_project_artifacts(tmp_path):
    with ExitStack() as stack:
        children = []
        sessions = []
        try:
            for name in ("project-one", "project-two"):
                root = tmp_path / name
                output = root / ".ctxloop" / "dashboard.html"
                output.parent.mkdir(parents=True)
                output.write_text(f"<h1>{name}</h1>", encoding="utf-8")
                child = stack.enter_context(subprocess.Popen(
                    [sys.executable, "-m", "ctxloop", "dashboard"],
                    cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                ))
                children.append(child)
                sessions.append(urlsplit(json.loads(child.stdout.readline())["url"]))
            first, second = sessions
            for authorized, unrelated, expected in (
                (first, second, b"project-one"), (second, first, b"project-two"),
            ):
                with urlopen(authorized.geturl(), timeout=5) as response:
                    assert expected in response.read()
                with pytest.raises(HTTPError, match="404"):
                    urlopen(authorized._replace(path=unrelated.path).geturl(), timeout=5)
        finally:
            for child in children:
                child.stdin.close()
                child.wait(timeout=5)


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


def test_dashboard_actions_only_search_and_propose(tmp_path, monkeypatch):
    from ctxloop import dashboard_server

    project = Project(tmp_path)
    project.ctxloop_dir.mkdir()
    (project.ctxloop_dir / "config.json").write_text('{"memory":{"enabled":true,"context":"test"}}')
    calls = []

    class Memory:
        def __init__(self, root):
            assert root == project.root

        def request(self, operation, **params):
            calls.append((operation, params))
            return {"id": "candidate", "status": "pending"}

    monkeypatch.setattr(dashboard_server, "MemoryClient", Memory)
    assert "candidate" in _memory_action(project, "search", "context")
    assert "pending" in _memory_action(project, "propose", "memory-id")
    assert calls == [
        ("search", {"query": "context", "limit": 10}),
        ("propose", {"memoryId": "memory-id", "context": "test"}),
    ]
    with pytest.raises(ValueError):
        _memory_action(project, "decideProposal", "memory-id")


def test_live_action_rejects_wrong_origin_and_csrf(tmp_path):
    project = Project(tmp_path)
    project.ctxloop_dir.mkdir()
    (project.ctxloop_dir / "config.json").write_text('{"memory":{"enabled":true}}')
    with subprocess.Popen(
        [sys.executable, "-m", "ctxloop", "dashboard", "--live"],
        cwd=tmp_path, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ) as child:
        try:
            url = json.loads(child.stdout.readline())["url"]
            payload = urlencode({"token": "wrong", "operation": "search", "value": "example"}).encode()
            for origin in ("https://example.test", "null"):
                request = Request(url, data=payload, headers={"Origin": origin})
                with pytest.raises(HTTPError, match="403"):
                    urlopen(request, timeout=5)
            browser = os.environ.get("CTXLOOP_TEST_BROWSER")
            playwright = os.environ.get("CTXLOOP_TEST_PLAYWRIGHT")
            if browser and playwright:
                script = """
                    const { chromium } = require(process.argv[1]);
                    (async () => {
                      const browser = await chromium.launch({executablePath: process.argv[2], headless: true});
                      try {
                        const page = await browser.newPage();
                        page.setDefaultTimeout(5000);
                        await page.goto(process.argv[3] + '#skills');
                        await page.waitForSelector('a[href="#skills"][aria-current="page"]');
                        await page.getByRole('button', {name: 'Light mode'}).click();
                        await page.waitForSelector('html[data-color-theme="light"]', {state:'attached'});
                        await page.getByRole('link', {name: /Memory & Learnings/}).click();
                        await page.getByLabel('Search memories').fill('example');
                        await page.getByRole('button', {name: 'Search memories'}).click();
                        await page.waitForSelector('#memory [role="status"]');
                      } finally { await browser.close(); }
                    })().catch(error => { console.error(error); process.exitCode = 1; });
                """
                result = subprocess.run(
                    ["node", "-e", script, playwright, browser, url], capture_output=True, timeout=30,
                )
                assert result.returncode == 0, result.stderr.decode(errors="replace")
        finally:
            if child.poll() is None:
                child.stdin.close()
                child.wait(timeout=5)


def test_embedded_dashboard_accepts_theme_from_its_parent(tmp_path):
    browser = os.environ.get("CTXLOOP_TEST_BROWSER")
    playwright = os.environ.get("CTXLOOP_TEST_PLAYWRIGHT")
    if not browser or not playwright:
        pytest.skip("Set CTXLOOP_TEST_BROWSER and CTXLOOP_TEST_PLAYWRIGHT to run the browser test.")

    class Parent(BaseHTTPRequestHandler):
        def do_GET(self):
            body = f'<iframe sandbox="allow-scripts allow-forms" src="{escape(url, quote=True)}"></iframe>'.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Parent) as parent:
        origin = f"http://127.0.0.1:{parent.server_port}"
        with subprocess.Popen(
            [sys.executable, "-m", "ctxloop", "dashboard", "--live", "--parent-origin", origin],
            cwd=tmp_path, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ) as child:
            url = json.loads(child.stdout.readline())["url"]
            worker = Thread(target=parent.serve_forever, daemon=True)
            worker.start()
            try:
                script = """
                    const { chromium } = require(process.argv[1]);
                    (async () => {
                      const browser = await chromium.launch({executablePath: process.argv[2], headless: true});
                      try {
                        const page = await browser.newPage();
                        page.setDefaultTimeout(5000);
                        await page.goto(process.argv[3]);
                        const frame = page.frameLocator('iframe');
                        await frame.getByRole('button', {name:'Light mode'}).waitFor();
                        await page.locator('iframe').evaluate(node => node.contentWindow.postMessage({
                          contractVersion: 1, type: 'ctxloop.theme', theme: 'light',
                        }, '*'));
                        await frame.getByRole('button', {name:'Dark mode'}).waitFor();
                        await frame.getByRole('link', {name:'Skills Library'}).click();
                        await frame.locator('a[href="#skills"][aria-current="page"]').waitFor();
                      } finally { await browser.close(); }
                    })().catch(error => { console.error(error); process.exitCode = 1; });
                """
                result = subprocess.run(
                    ["node", "-e", script, playwright, browser, origin], capture_output=True, timeout=30,
                )
                assert result.returncode == 0, result.stderr.decode(errors="replace")
            finally:
                parent.shutdown()
                worker.join()
                child.stdin.close()
                child.wait(timeout=5)
