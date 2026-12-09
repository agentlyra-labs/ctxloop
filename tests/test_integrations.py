import json
import subprocess
import sys

from lyractx import hooks, installer
from lyractx.dashboard import build_html, write_dashboard
from lyractx.project import Project


def _project_with_cfg(repo, **cfg):
    p = Project(repo)
    p.lyractx_dir.mkdir(exist_ok=True)
    (p.lyractx_dir / "config.json").write_text(json.dumps(cfg))
    return Project(repo)


# ------------------------------------------------------------------ hooks
def test_hook_nudges_on_large_read_and_stays_quiet_with_limit(repo):
    p = _project_with_cfg(repo, mode="nudge", read_threshold_tokens=20)
    f = str(repo / "app" / "services.py")
    out = hooks.handle({"tool_name": "Read", "tool_input": {"file_path": f}}, p)
    ctx = out["hookSpecificOutput"]["additionalContext"]
    assert "UserService" in ctx and "permissionDecision" not in out["hookSpecificOutput"]
    assert hooks.handle({"tool_name": "Read", "tool_input": {"file_path": f, "limit": 20}}, p) is None


def test_hook_strict_denies_identifier_grep_but_not_literals(repo):
    p = _project_with_cfg(repo, mode="strict")
    out = hooks.handle({"tool_name": "Grep", "tool_input": {"pattern": "validate_email"}}, p)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "lyractx_symbol" in out["hookSpecificOutput"]["permissionDecisionReason"]
    assert hooks.handle({"tool_name": "Grep", "tool_input": {"pattern": "bad email"}}, p) is None
    assert hooks.handle({"tool_name": "Grep", "tool_input": {"pattern": "nope_not_a_symbol"}}, p) is None


def test_hook_bash_grep_and_pipelines(repo):
    p = _project_with_cfg(repo, mode="nudge")
    assert hooks.handle({"tool_name": "Bash", "tool_input": {"command": "grep -rn validate_name app/"}}, p)
    assert hooks.handle({"tool_name": "Bash", "tool_input": {"command": "grep validate_name app/ | head"}}, p) is None


def test_hook_off_and_shell_filter_is_opt_in(repo):
    p = _project_with_cfg(repo, mode="off")
    assert hooks.handle({"tool_name": "Grep", "tool_input": {"pattern": "validate_email"}}, p) is None
    p = _project_with_cfg(repo, mode="nudge", shell_filter=False)
    assert hooks.handle({"tool_name": "Bash", "tool_input": {"command": "pytest -q"}}, p) is None
    p = _project_with_cfg(repo, mode="nudge", shell_filter=True)
    out = hooks.handle({"tool_name": "Bash", "tool_input": {"command": "pytest -q"}}, p)["hookSpecificOutput"]
    assert "lyractx run" in out["updatedInput"]["command"] or "lyractx" in out["updatedInput"]["command"]
    # never rewrite pipelines or chained commands
    assert hooks.handle({"tool_name": "Bash", "tool_input": {"command": "pytest -q && rm -rf x"}}, p) is None


def test_hook_cli_fails_open_on_garbage():
    r = subprocess.run([sys.executable, "-m", "lyractx", "hook", "pretooluse"], input="not json", capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout == ""


# ------------------------------------------------------------------ installer
def test_dry_run_writes_nothing(tmp_path):
    lines = installer.install(str(tmp_path), ["all"], dry_run=True)
    assert lines and all(ln.startswith("[dry-run]") for ln in lines)
    assert list(tmp_path.iterdir()) == []


def test_install_all_is_idempotent_and_preserves_existing(tmp_path):
    (tmp_path / ".mcp.json").write_text(json.dumps({"mcpServers": {"other": {"command": "x"}}}))
    (tmp_path / "AGENTS.md").write_text("# My rules\n\nBe nice.\n")
    installer.install(str(tmp_path), ["all"], allow_tools=True)
    snap = {p.relative_to(tmp_path).as_posix(): p.read_text() for p in tmp_path.rglob("*") if p.is_file()}
    installer.install(str(tmp_path), ["all"], allow_tools=True)
    snap2 = {p.relative_to(tmp_path).as_posix(): p.read_text() for p in tmp_path.rglob("*") if p.is_file()}
    assert snap == snap2  # second run changes nothing
    mcp = json.loads(snap[".mcp.json"])
    assert "other" in mcp["mcpServers"] and "lyractx" in mcp["mcpServers"]
    assert json.loads(snap[".vscode/mcp.json"])["servers"]["lyractx"]["type"] == "stdio"
    s = json.loads(snap[".claude/settings.json"])
    assert any("hook pretooluse" in h["command"] for g in s["hooks"]["PreToolUse"] for h in g["hooks"])
    assert "mcp__lyractx" in s["permissions"]["allow"]
    assert "[mcp_servers.lyractx]" in snap[".codex/config.toml"]
    assert snap["AGENTS.md"].startswith("# My rules") and installer.BEGIN in snap["AGENTS.md"]
    assert snap["AGENTS.md"].count(installer.BEGIN) == 1
    assert "model: haiku" in snap[".claude/agents/lyractx-explorer.md"]
    assert ".lyractx/" in snap[".gitignore"]


def test_uninstall_restores_user_content(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# Mine\n\nKeep this.\n")
    (tmp_path / ".mcp.json").write_text(json.dumps({"mcpServers": {"other": {"command": "x"}}}))
    installer.install(str(tmp_path), ["claude"])
    installer.uninstall(str(tmp_path), ["claude"])
    assert (tmp_path / "CLAUDE.md").read_text().strip() == "# Mine\n\nKeep this."
    assert json.loads((tmp_path / ".mcp.json").read_text()) == {"mcpServers": {"other": {"command": "x"}}}
    assert not (tmp_path / ".claude" / "agents" / "lyractx-explorer.md").exists()
    assert "lyractx" not in (tmp_path / ".claude" / "settings.json").read_text()


def test_install_rejects_unknown_client_and_bad_json(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        installer.install(str(tmp_path), ["vim"])
    (tmp_path / ".mcp.json").write_text("{not json")
    with pytest.raises(RuntimeError):
        installer.install(str(tmp_path), ["claude"])


# ------------------------------------------------------------------ MCP server (raw JSON-RPC)
def test_mcp_server_speaks_protocol(repo):
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                                                                       "clientInfo": {"name": "t", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "lyractx_symbol", "arguments": {"name": "create_user"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "lyractx_symbol", "arguments": {"name": "create_user"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "lyractx_symbol", "arguments": {"name": "zzz_missing"}}},
        {"jsonrpc": "2.0", "id": 6, "method": "nope"},
    ]
    r = subprocess.run([sys.executable, "-m", "lyractx", "serve", "--root", str(repo)],
                       input="\n".join(json.dumps(m) for m in msgs) + "\n", capture_output=True, text=True, timeout=120)
    out = {d["id"]: d for d in (json.loads(x) for x in r.stdout.splitlines() if x.strip())}
    assert out[1]["result"]["protocolVersion"] == "2025-03-26" and out[1]["result"]["serverInfo"]["name"] == "lyractx"
    assert {t["name"] for t in out[2]["result"]["tools"]} >= {"lyractx_pack", "lyractx_find", "lyractx_symbol", "lyractx_impact", "lyractx_outline"}
    assert "def create_user" in out[3]["result"]["content"][0]["text"]
    assert "already returned" in out[4]["result"]["content"][0]["text"]
    assert out[5]["result"]["isError"] is True
    assert out[6]["error"]["code"] == -32601
    assert 7 not in out  # the notification got no reply


# ------------------------------------------------------------------ dashboard
def test_dashboard_renders_and_escapes(repo):
    from lyractx.bench import run_bench

    p = Project(repo)
    (repo / "t2.json").write_text(json.dumps([{"type": "understand", "question": "how does <script>alert(1)</script> work", "expect": ["create_user"]}]))
    run_bench(str(repo), str(repo / "t2.json"))
    h = build_html(p, "graph.html")
    assert "Estimated context tokens avoided" in h and "four approaches" in h and "<script>alert(1)" not in h and "&lt;script&gt;" in h
    assert 'data-report-theme="terminal"' in h
    assert 'id="theme-toggle"' in h
    assert 'data-color-theme="light"' in h
    assert "--bg:#f8fafc" in h
    assert "lyractx-report-theme" in h
    assert "<title>LyraCtx · Intelligence Report</title>" in h
    assert "--bg:#101426" in h and "--brand:#A78BFA" in h
    out = write_dashboard(p, bundle=str(repo / "bundle"))
    assert out.exists() and (repo / "bundle" / "graph.html").exists()


def test_slash_commands_installed_and_removed(tmp_path, monkeypatch):
    codex_home = tmp_path / "chome"
    monkeypatch.setenv("CODEX_HOME", str(codex_home))
    repo = tmp_path / "repo"
    repo.mkdir()
    installer.install(str(repo), ["all"])
    claude = (repo / ".claude" / "commands" / "lyractx.md").read_text()
    copilot = (repo / ".github" / "prompts" / "lyractx.prompt.md").read_text()
    codex = (codex_home / "prompts" / "lyractx.md").read_text()
    assert "$ARGUMENTS" in claude and "mcp__lyractx__lyractx_pack" in claude and "cg_" not in claude
    assert "model: haiku" in claude and "ESCALATE" in claude
    assert "subagent_type `lyractx-<tier>`" in claude and "Escalating to" in claude
    assert "model: sonnet" in (repo / ".claude" / "agents" / "lyractx-standard.md").read_text()
    assert "model: opus" in (repo / ".claude" / "agents" / "lyractx-heavy.md").read_text()
    assert "/lyractx-deep" in copilot  # copilot cannot delegate, so it keeps the manual hand-off
    deep = (repo / ".claude" / "commands" / "lyractx-deep.md").read_text()
    assert "model:" not in deep and 'running_tier = "session"' in deep
    assert "name: lyractx" in copilot and "tools:" not in copilot.split("---")[1]
    assert "$ARGUMENTS" in codex and codex.startswith("---")
    assert "mcp__lyractx__lyractx_pack" in (repo / ".claude" / "agents" / "lyractx-explorer.md").read_text()
    installer.uninstall(str(repo), ["all"])
    assert not (repo / ".claude" / "commands" / "lyractx.md").exists()
    assert not (repo / ".claude" / "agents" / "lyractx-standard.md").exists()
    assert not (repo / ".github" / "prompts" / "lyractx.prompt.md").exists()
    assert not (codex_home / "prompts" / "lyractx.md").exists()


def test_slash_command_never_clobbers_foreign_file(tmp_path):
    f = tmp_path / ".claude" / "commands" / "lyractx.md"
    f.parent.mkdir(parents=True)
    f.write_text("my own command")
    try:
        installer.install(str(tmp_path), ["claude"])
        raised = False
    except RuntimeError:
        raised = True
    assert raised and f.read_text() == "my own command"


def test_router_decisions_and_accounting():
    from lyractx import router

    cfg = router.DEFAULTS
    assert router.decide("where is dispatch_request defined", cfg=cfg).tier == "light"
    assert router.decide("refactor the auth module and migrate sessions", pack_files=7, pack_tokens=3500, cfg=cfg).tier == "heavy"
    assert router.status_of("light", "light") == "routed"
    assert router.status_of("heavy", "light") == "escalate"
    assert router.status_of("light", None) == "advisory"
    r = router.decide("where is x defined", cfg=cfg)
    routed = router.account(cfg, r, "routed")
    assert routed["usd_saved"] > 0 and router.account(cfg, r, "advisory")["usd_saved"] == 0
    assert router.account(cfg, r, "escalate")["usd_saved"] == 0  # no credit for work that needed a stronger model


def test_usage_scan_reads_transcripts(tmp_path):
    import json as _j
    from lyractx import router, usage

    d = tmp_path / "t"
    d.mkdir()
    rows = [{"requestId": "r1", "message": {"id": "m1", "model": "claude-haiku-x", "usage": {"input_tokens": 1000, "output_tokens": 200}}},
            {"requestId": "r1", "message": {"id": "m1", "model": "claude-haiku-x", "usage": {"input_tokens": 1000, "output_tokens": 200}}},  # duplicate
            {"requestId": "r2", "message": {"id": "m2", "model": "claude-opus-x", "usage": {"input_tokens": 500, "output_tokens": 100, "cache_read_input_tokens": 9000}}}]
    (d / "s.jsonl").write_text("\n".join(_j.dumps(x) for x in rows))
    u = usage.scan(tmp_path, router.DEFAULTS, directory=d)
    assert u["families"]["haiku"]["messages"] == 1 and u["families"]["opus"]["cache_read"] == 9000
    assert u["usd_total"] > 0


def test_codex_launcher_switches_model_and_logs(tmp_path, monkeypatch, capsys):
    import json as _j, stat, sys as _s
    from lyractx import cli, ledger, router
    from lyractx.project import Project

    (tmp_path / "a.py").write_text("def hello():\n    return 1\n")
    (tmp_path / ".lyractx").mkdir()
    (tmp_path / ".lyractx" / "config.json").write_text(_j.dumps({"routing": {"models": {"codex": {"light": "mini-x", "heavy": "big-x"}}}}))
    bindir = tmp_path / "bin"
    bindir.mkdir()
    fake = bindir / "codex"
    fake.write_text("#!/bin/sh\necho \"ARGS: $@\" > \"$FAKE_OUT\"\n")
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{bindir}:" + __import__("os").environ["PATH"])
    monkeypatch.setenv("FAKE_OUT", str(tmp_path / "out.txt"))
    rc = cli.main(["codex", "--root", str(tmp_path), "where is hello defined"])
    assert rc == 0
    assert "-m mini-x" in (tmp_path / "out.txt").read_text()
    recs = ledger.Ledger(Project(str(tmp_path)).lyractx_dir).read()
    r = [x for x in recs if x.get("kind") == "route"][-1]
    assert r["client"] == "codex" and r["status"] == "routed" and r["tier"] == "light"
    cfg = router.config(Project(str(tmp_path)))
    ev = router.events(recs, cfg)
    assert "lyractx launched it" in ev[0]["path"]


def test_events_describe_escalation_and_handoff():
    from lyractx import router

    cfg = router.DEFAULTS
    recs = [
        {"kind": "route", "ts": "2026-11-01T10:00:00", "client": "claude", "query": "refactor x", "tier": "heavy", "status": "escalate", "running": "light", "usd_saved": 0},
        {"kind": "route", "ts": "2026-11-01T10:00:05", "client": "claude", "query": "refactor x", "tier": "heavy", "status": "routed", "running": "heavy", "handoff": True, "usd_saved": -0.002},
    ]
    ev = router.events(recs, cfg)
    assert len(ev) == 1 and "handed off, finished on heavy (opus)" in ev[0]["path"] and ev[0]["saved"] < 0
    assert router.summarize(recs, cfg)["decisions"] == 1


def _fake_claude(cost_ctl=0.30, cost_gs=0.06):
    import json as _j

    def runner(cmd, cwd, timeout):
        treat = any("mcp__lyractx" in c for c in cmd)
        u = {"input_tokens": 1000, "cache_creation_input_tokens": 2000, "cache_read_input_tokens": 3000 if treat else 90000, "output_tokens": 400}
        obj = {"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": cost_gs if treat else cost_ctl,
               "num_turns": 3 if treat else 9, "duration_ms": 1000, "usage": u, "result": "It lives in hello() at a.py:1", "modelUsage": {"m": {}}}
        return 0, _j.dumps(obj if not treat else [{"type": "system"}, obj]), ""   # both json shapes

    return runner


def test_ab_runs_both_arms_and_measures(tmp_path):
    from lyractx import ab

    (tmp_path / "a.py").write_text("def hello():\n    return 1\n\ndef main():\n    return hello()\n")
    (tmp_path / "CLAUDE.md").write_text("# mine\n")
    (tmp_path / ".lyractx").mkdir()
    (tmp_path / ".lyractx" / "tasks.json").write_text('{"tasks":[{"id":"t1","type":"locate","question":"where is hello defined","expect":["hello"]}]}')
    res = ab.run_ab(str(tmp_path), repeats=2, runner=_fake_claude(), log=lambda s: None)
    t = res["totals"]
    assert res["paired_tasks"] == 1 and t["cost_saved"] > 0 and abs(t["cost_saved_pct"] - 80.0) < 0.1
    assert t["context_saved"] > 0 and t["treat_hits"] == 2 and t["control_hits"] == 2
    assert (tmp_path / ".lyractx" / "ab.json").exists()
    assert len(list((tmp_path / ".lyractx" / "ab").glob("*/*.md"))) == 4
    assert (tmp_path / "CLAUDE.md").read_text() == "# mine\n"   # the user's repo is never touched
    assert "MEASURED" in ab.format_table(res)


def test_ab_cost_cap_and_dry_run_and_parse(tmp_path):
    from lyractx import ab

    (tmp_path / "a.py").write_text("def hello():\n    return 1\n")
    (tmp_path / ".lyractx").mkdir()
    (tmp_path / ".lyractx" / "tasks.json").write_text('{"tasks":[{"id":"t1","question":"where is hello","expect":["hello"]}]}')
    res = ab.run_ab(str(tmp_path), repeats=5, max_cost=0.5, runner=_fake_claude(cost_ctl=0.4, cost_gs=0.4), log=lambda s: None)
    assert res["aborted"] and "cost cap" in res["aborted"]
    d = ab.run_ab(str(tmp_path), repeats=3, dry_run=True)
    assert d["runs"] == 6 and "--strict-mcp-config" in d["example"] and "--max-budget-usd" in d["example"]
    assert ab.parse_result("not json") is None and ab.parse_result('{"type":"result","usage":{"output_tokens":5},"result":"x"}')["output"] == 5


def test_dashboard_shows_measured_ab(tmp_path):
    from lyractx import ab, dashboard
    from lyractx.project import Project

    (tmp_path / "a.py").write_text("def hello():\n    return 1\n")
    (tmp_path / ".lyractx").mkdir()
    (tmp_path / ".lyractx" / "tasks.json").write_text('{"tasks":[{"id":"t1","question":"where is hello","expect":["hello"]}]}')
    ab.run_ab(str(tmp_path), repeats=1, runner=_fake_claude(), log=lambda s: None)
    html = dashboard.build_html(Project(str(tmp_path)), "x.html")
    assert "Measured A/B (real runs)" in html and "Measured cost saved" in html


def test_ab_negative_result_is_labelled_honestly(tmp_path):
    from lyractx import ab, dashboard
    from lyractx.project import Project

    (tmp_path / "a.py").write_text("def hello():\n    return 1\n")
    (tmp_path / ".lyractx").mkdir()
    (tmp_path / ".lyractx" / "tasks.json").write_text('{"tasks":[{"id":"t1","question":"where is hello","expect":["hello"]}]}')
    res = ab.run_ab(str(tmp_path), repeats=1, runner=_fake_claude(cost_ctl=0.05, cost_gs=0.08), log=lambda s: None)
    assert res["totals"]["cost_saved"] < 0 and res["runs"] and "turns" in res["tasks"][0]["treat"]
    assert "INCREASE" in ab.format_table(res)
    html = dashboard.build_html(Project(str(tmp_path)), "x.html")
    assert "Measured cost INCREASE" in html and "$-" not in html.split("Measured A/B")[1][:4000]


def test_copilot_config_uses_absolute_path_even_when_portable(tmp_path, monkeypatch):
    import json
    import shutil as _sh
    from lyractx import installer

    monkeypatch.setattr(_sh, "which", lambda n, *a, **k: "/opt/bin/lyractx" if n == "lyractx" else None)
    (tmp_path / "a.py").write_text("def f():\n    return 1\n")
    installer.install(str(tmp_path), ["claude", "copilot"], portable=True)
    vs = json.loads((tmp_path / ".vscode" / "mcp.json").read_text())["servers"]["lyractx"]
    cl = json.loads((tmp_path / ".mcp.json").read_text())["mcpServers"]["lyractx"]
    assert vs["command"] == "/opt/bin/lyractx"
    assert cl["command"] == "lyractx"


def test_probe_reports_a_working_and_a_broken_server(tmp_path):
    import sys

    from lyractx.probe import probe_mcp

    (tmp_path / "a.py").write_text("def f():\n    return 1\n")
    ok = probe_mcp(sys.executable, ["-m", "lyractx", "serve", "--root", "."], str(tmp_path))
    assert ok["ok"]
    assert set(ok["tools"]) == {
        "lyractx_pack", "lyractx_find", "lyractx_symbol", "lyractx_impact", "lyractx_outline",
        "lyractx_route", "lyractx_savings", "lyractx_memory_search", "lyractx_memory_record",
        "lyractx_context_route", "lyractx_memory_stats", "lyractx_skill_propose", "lyractx_skill_list", "lyractx_skill_inspect",
    }
    renamed = probe_mcp(sys.executable, ["-m", "lyractx", "serve", "--root", "."], str(tmp_path))
    assert renamed["ok"] and set(renamed["tools"]) == set(ok["tools"])
    bad = probe_mcp("/definitely/not/here/lyractx", ["serve"], str(tmp_path))
    assert not bad["ok"] and "not found" in bad["error"]
    crash = probe_mcp(sys.executable, ["-c", "import sys; sys.stderr.write('boom: ImportError x'); sys.exit(1)"], str(tmp_path), timeout=5)
    assert not crash["ok"] and "boom" in crash["stderr"]


def test_doctor_probes_configured_servers(tmp_path, capsys):
    import json
    import sys

    from lyractx import cli

    (tmp_path / "a.py").write_text("def f():\n    return 1\n")
    (tmp_path / ".mcp.json").write_text(json.dumps({"mcpServers": {"lyractx": {"command": sys.executable, "args": ["-m", "lyractx", "serve", "--root", "."]}}}))
    (tmp_path / ".vscode").mkdir()
    (tmp_path / ".vscode" / "mcp.json").write_text(json.dumps({"servers": {"lyractx": {"type": "stdio", "command": "/nope/lyractx", "args": ["serve"]}}}))
    cli.main(["doctor", "--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert "claude: the MCP server starts and lists 14 tools" in out
    assert "copilot: the MCP server does NOT work" in out and "command not found" in out


def test_default_workflow_agents(tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "home"))
    root = tmp_path / "repo"
    root.mkdir()
    installer.install(str(root), ["all"])
    for path in ("CLAUDE.md", "AGENTS.md", ".github/copilot-instructions.md"):
        body = (root / path).read_text()
        assert "first repository discovery tool call MUST be `lyractx_pack`" in body
        assert "lyractx_memory_record" in body
        assert "run `lyractx build`" in body
        assert body.index("run `lyractx build`") < body.index("call `lyractx_memory_record`")
        assert "Never automatically verify or approve" in body
    paths = [root / folder / (name + suffix)
             for folder, suffix in ((".claude/agents", ".md"), (".github/agents", ".agent.md"), (".codex/agents", ".toml"))
             for name in ("lyractx-implementer", "lyractx-retriever")]
    assert all(p.exists() for p in paths)
    for p in paths:
        body = p.read_text()
        if "retriever" in p.name:
            assert "Strictly read-only" in body
            assert "call `lyractx_memory_record`" not in body
        else:
            assert "Do not delegate recording to the retriever" in body
    installer.uninstall(str(root), ["all"])
    assert not any(p.exists() for p in paths)
