"""lyractx command line."""
from __future__ import annotations

import argparse
import importlib.metadata as md
import json
import shutil
import os
import sys
import webbrowser

from lyractx import __version__
from lyractx import ledger as _ledger
from lyractx.engine import Engine, Result
from lyractx.project import GraphError, Project
from lyractx.terminal import kv, memo_welcome, message, section, welcome


def _common() -> argparse.ArgumentParser:
    c = argparse.ArgumentParser(add_help=False)
    c.add_argument("--root", default=".", help="project root (default: current directory)")
    return c


def _emit(r: Result, quiet: bool = False) -> int:
    print(r.text)
    if r.ok and not quiet:
        pct = f"{100 * (1 - r.returned / r.baseline):.0f}%" if r.baseline else "n/a"
        note = " (duplicate, suppressed)" if r.deduped else ""
        sys.stderr.write(f"\n[lyractx] ~{r.returned:,} tokens returned vs ~{r.baseline:,} for grep+read → saved {pct}{note}\n")
    return 0 if r.ok else 1


def cmd_build(a) -> int:
    p = Project(a.root)
    if not p.try_lock():
        message("Another lyractx refresh is running; waiting for it to finish...")
        p.wait_unlocked(900.0)
        if p.has_graph() and not a.force:
            s = p.graph_stats()
            message(f"Graph is up to date: {s['nodes']:,} nodes, {s['edges']:,} edges, {s['symbols']:,} code symbols.")
            return 0
        if not p.try_lock():
            message("Could not take the refresh lock; try again.")
            return 1
    from lyractx.activity import emit
    emit(p.lyractx_dir, "graph", "build", "started")
    try:
        s = p.build(force=a.force)
    except Exception:
        emit(p.lyractx_dir, "graph", "build", "error")
        raise
    else:
        emit(p.lyractx_dir, "graph", "build", "completed")
    finally:
        p.unlock()
    message(f"Graph ready ({s['mode']}, {s['seconds']}s): {s['nodes']:,} nodes, {s['edges']:,} edges, "
          f"{s['communities']:,} communities, {s['symbols']:,} code symbols.")
    message(f"  map:    {p.graph_html}")
    message(f"  report: {p.report_md}")
    return 0


def cmd_embed(a) -> int:
    from lyractx import semantic

    p = Project(a.root)
    if a.status:
        st = semantic.status(p)
        if not st["present"]:
            message("No semantic index yet. Build one with `lyractx embed` (needs: pip install 'lyractx[semantic]').")
            return 0
        pend = "unknown" if st["pending"] is None else f"{st['pending']:,}"
        message(f"Semantic index: {st['count']:,} symbols, model {st['model']} ({st['dim']} dims), {pend} symbols waiting to be re-embedded.")
        return 0
    if not p.try_lock():
        message("Another lyractx refresh is running; waiting for it to finish...")
        p.wait_unlocked(900.0)
    else:
        p.unlock()
    p.ensure_graph(True)
    try:
        emb = semantic.get_embedder(p)
    except semantic.SemanticUnavailable as e:
        message(str(e))
        return 1

    def prog(done, total):
        if total:
            message(f"\r  embedding {done:,}/{total:,}", end="", flush=True)

    r = semantic.refresh(p, emb, force=a.force, progress=prog)
    if r["embedded"]:
        message()
    message(f"Semantic index ready: {r['total']:,} symbols ({r['embedded']:,} embedded, {r['reused']:,} reused, "
          f"{r['removed']:,} removed) with {r['model']} in {r['seconds']}s.")
    message(f"  stored in {semantic.sem_dir(p)} (derived data; safe to delete)")
    return 0


def cmd_eval(a) -> int:
    from lyractx import retrieval, semantic

    try:
        res = retrieval.run_eval(a.root, a.tasks)
    except semantic.SemanticUnavailable as e:
        message(str(e))
        return 1
    print(retrieval.format_table(res))
    message("  saved: .lyractx/retrieval.json (the dashboard shows it)")
    return 0


def cmd_status(a) -> int:
    p = Project(a.root)
    if not p.has_graph():
        message("No graph yet. Run `lyractx build` or `lyractx init`.")
        return 1
    s = p.graph_stats()
    message(f"Project: {p.root}")
    message(f"Graph:   {s['nodes']:,} nodes · {s['edges']:,} edges · {s['communities']:,} communities · {s['symbols']:,} code symbols")
    ch = p.changes()
    if ch and (ch["added"] or ch["modified"] or ch["deleted"]):
        message(f"Stale:   yes, {len(ch['modified'])} modified, {len(ch['added'])} added, {len(ch['deleted'])} deleted "
              f"(run `lyractx build`; the server refreshes automatically)")
    else:
        message(f"Stale:   {'yes, run `lyractx build` (the server refreshes automatically)' if p.is_stale(0) else 'no'}")
    if p.refreshing():
        message("Refresh: running now")
    message(f"Mode:    {p.config()['mode']}")
    return 0


def cmd_find(a) -> int:
    return _emit(Engine(a.root, source="cli").find(a.question, budget=a.budget, depth=a.depth), a.quiet)


def cmd_symbol(a) -> int:
    return _emit(Engine(a.root, source="cli").symbol(a.name, max_lines=a.max_lines, docs="full" if a.full_docs else "short"), a.quiet)


def cmd_pack(a) -> int:
    return _emit(Engine(a.root, source="cli").pack(a.task, budget=a.budget), a.quiet)


def cmd_impact(a) -> int:
    return _emit(Engine(a.root, source="cli").impact(a.name, depth=a.depth), a.quiet)


def cmd_outline(a) -> int:
    return _emit(Engine(a.root, source="cli").outline(a.path), a.quiet)


def cmd_stats(a) -> int:
    p = Project(a.root)
    recs = _ledger.Ledger(p.lyractx_dir).read()
    price = float(p.config().get("price_per_mtok", 3.0))
    if a.json:
        print(json.dumps({"live": _ledger.summarize(recs, price, {"agent", "cli", "shell"}),
                          "bench": _ledger.summarize(recs, price, {"bench"})}, indent=2, default=str))
        return 0
    for title, src in (("Live usage (agents + CLI + shell)", {"agent", "cli", "shell"}), ("Benchmark", {"bench"})):
        s = _ledger.summarize(recs, price, src)
        print()
        section(title)
        if not s["calls"]:
            kv("status", "nothing recorded yet", role="muted")
            continue
        kv("calls", f"{s['calls']:,}")
        kv("baseline tokens", f"{s['baseline']:,}")
        kv("delivered tokens", f"{s['returned']:,}")
        kv("tokens saved (est.)", f"{s['saved']:,}", role="success")
        kv("reduction", f"{s['pct']}%  ({s['ratio']}x)", role="success")
        for tool, t in sorted(s["by_tool"].items(), key=lambda kv_: -(kv_[1]["baseline"] - kv_[1]["returned"])):
            print(f"   {tool:<8} {t['calls']:>4} calls  {t['returned']:>9,} vs {t['baseline']:>10,}")
        if s["hooks"]:
            kv("hooks", ", ".join(f"{k} ×{v}" for k, v in s["hooks"].items()))
    from lyractx import router

    rs = router.summarize(recs, router.config(p))
    if rs["decisions"]:
        print(f"\nRouting\n  {rs['decisions']} decisions · tiers {rs['by_tier']} · status {rs['by_status']}")
        print(f"  routed (verified match): {rs['routed']} · on a cheaper tier: {rs['routed_cheaper']} ({rs['tokens_on_cheaper']:,} tokens)")
        print(f"  est. dollars saved by routing: ${rs['usd_saved']} (+ ${rs['usd_potential']} potential from advisory-only decisions)")
    return 0


def cmd_route(a) -> int:
    r = Engine(a.root, source="cli").route(a.task, client=a.client, running_tier=a.running)
    print(r.text)
    return 0


def cmd_codex(a) -> int:
    """Route a task, then launch `codex exec -m <model>` on the chosen tier. Unlike a prompt file this really switches the model."""
    import subprocess

    from lyractx import router

    p = Project(a.root)
    cfg = router.config(p)
    eng = Engine(a.root, source="cli")
    task = " ".join(a.task)
    r = router.decide(task, cfg=cfg)  # quick wording-only decision; the full graph-aware route is logged below
    models = cfg["models"].get("codex") or {}
    tier = a.tier or r.tier
    model = models.get(tier)
    res = eng.route(task, client="codex", running_tier="auto" if model else "session")
    print(res.text, file=sys.stderr)
    if not model:
        print(f"[lyractx] no Codex model configured for tier '{tier}'. Set routing.models.codex.{tier} in .lyractx/config.json "
              f"(any model name your Codex accepts). Running on Codex's default model instead.", file=sys.stderr)
    cmd = ["codex", "exec"] + (["-m", model] if model else []) + a.extra + [task]
    if a.dry_run:
        print(" ".join(cmd))
        return 0
    if not shutil.which("codex"):
        print("[lyractx] `codex` was not found on PATH.", file=sys.stderr)
        return 127
    return subprocess.call(cmd, cwd=str(p.root))


def cmd_usage(a) -> int:
    from lyractx import router, usage

    p = Project(a.root)
    u = usage.scan(p.root, router.config(p), since=None if a.all else a.since)
    if not u:
        message(f"No Claude Code transcripts found for this project ({usage.transcripts_dir(p.root)}).")
        return 1
    message(f"Measured model mix from Claude Code transcripts ({u['dir']})")
    for name, row in sorted(u["families"].items(), key=lambda kv: -kv[1]["usd"]):
        message(f"  {name:<7} {row['messages']:>5} replies  in {row['input']:>10,}  out {row['output']:>9,}  cache-read {row['cache_read']:>11,}  ≈ ${row['usd']}")
    message(f"  window: {u['first']} .. {u['last']}")
    message(f"  total ≈ ${u['usd_total']} list-price equivalent (not your bill; from routing.prices in .lyractx/config.json)")
    return 0


def cmd_logs(a) -> int:
    from lyractx.activity import recent, follow
    root = Project(a.root).lyractx_dir
    rows = follow(root, a.limit) if a.follow else recent(root, a.limit)
    if a.follow:
        message("LYRACTX / LIVE ACTIVITY — Ctrl+C to stop", "heading")
    categories = {k for k in ("memory", "learning", "graph") if getattr(a, k)}
    for row in rows:
        if categories and row.get("category") not in categories:
            continue
        status = row.get("status", "")
        if a.errors and status != "error":
            continue
        role = "error" if status == "error" else "warning" if status == "rejected" else "success" if status in ("completed", "accepted") else "info"
        message(f"{row.get('ts', '')} [{row.get('category', '').upper()}] {row.get('action', '')} · {status}" + (f" · {row['reason']}" if row.get("reason") else ""), role, flush=True)
    return 0


def cmd_learning(a) -> int:
    from lyractx.memory_client import MemoryClient, MemoryUnavailable, MemoryRequestError
    try:
        rows = MemoryClient(Project(a.root).root).request("assessments", limit=a.limit)
    except (MemoryUnavailable, MemoryRequestError, ValueError) as exc:
        message(f"error: {exc}", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(rows, indent=2))
        return 0
    message("LYRACTX / LEARNING QUALIFICATION", "heading")
    if not rows:
        message("No assessments recorded yet.", "muted")
    for row in rows:
        accepted = row.get("decision") == "accepted"
        message(("✓ ACCEPTED" if accepted else "⊘ SKIPPED") + " · " + str(row.get("reason", "")), "success" if accepted else "warning")
        message("  " + str(row.get("created_at", "")) + " · Memory: " + str(row.get("memory_id") or "none"), "muted")
    return 0


def cmd_report(a) -> int:
    from lyractx.dashboard import write_dashboard

    p = Project(a.root)
    if not p.has_graph():
        message("No graph yet. Run `lyractx build` first.")
        return 1
    if a.live:
        if a.bundle:
            message('--live cannot be combined with --bundle', file=sys.stderr)
            return 2
        from lyractx.live_dashboard import serve_dashboard
        serve_dashboard(p, open_browser=a.open)
        return 0
    out = write_dashboard(p, bundle=a.bundle)
    message(f"Dashboard written: {out}")
    if a.bundle:
        message("The folder is self-contained (dashboard.html + graph.html): zip or share it as is.")
    if a.open:
        webbrowser.open(out.as_uri())
    return 0


def cmd_ab(a) -> int:
    from lyractx import ab

    if not a.dry_run and not a.yes:
        print(f"lyractx ab runs each benchmark question (repeats x 2 arms) as headless Claude Code sessions, with and without lyractx, and spends real usage\n"
              f"(capped at ${a.max_cost:g} total, ${a.run_budget:g} per run). Re-run with --yes to start, or --dry-run to preview.", file=sys.stderr)
        return 2
    try:
        res = ab.run_ab(a.root, a.tasks, repeats=a.repeats, limit=a.limit, model=a.model, max_cost=a.max_cost, run_budget=a.run_budget,
                        dry_run=a.dry_run, keep=a.keep, claude_bin=a.claude_bin)
    except RuntimeError as e:
        print(f"[lyractx ab] {e}", file=sys.stderr)
        return 1
    if a.dry_run:
        print(f"Would run {res['runs']} sessions ({res['tasks']} tasks x {res['repeats']} repeats x 2 arms), cap ${res['max_cost']:g}.")
        print("Example command (treatment arm):\n  " + " ".join(res["example"]))
        return 0
    print(ab.format_table(res))
    return 0


def cmd_bench(a) -> int:
    from lyractx.bench import format_table, run_bench, save_default_tasks

    p = Project(a.root)
    p.ensure_graph(True)
    if a.init_tasks or (not (p.lyractx_dir / "tasks.json").exists() and not a.tasks):
        path = save_default_tasks(p)
        print(f"Wrote starter tasks to {path} (edit them to use your own questions).\n")
    res = run_bench(a.root, a.tasks)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(format_table(res))
    return 0


def cmd_demo(a) -> int:
    from lyractx.bench import format_table, run_bench, save_default_tasks
    from lyractx.dashboard import write_dashboard

    p = Project(a.root)
    if not p.has_graph():
        message("Building the Graphify graph (code only, local, no LLM)…")
        s = p.build()
        message(f"  {s['nodes']:,} nodes, {s['edges']:,} edges in {s['seconds']}s\n")
    if not (p.lyractx_dir / "tasks.json").exists():
        save_default_tasks(p)
    message("Running benchmark…\n")
    res = run_bench(a.root)
    print(format_table(res))
    out = write_dashboard(p, bundle=a.bundle)
    message(f"\nDashboard: {out}")
    if a.open:
        webbrowser.open(out.as_uri())
    return 0


def cmd_serve(a) -> int:
    from lyractx.mcp_server import serve

    serve(a.root)
    return 0


def cmd_hook(a) -> int:
    from lyractx.hooks import main_stdin

    return main_stdin(a.root)


def cmd_run(a) -> int:
    from lyractx.shellfilter import run

    argv = list(a.cmd)
    if argv and argv[0] == "--":
        argv = argv[1:]
    return run(argv, a.root)


def _clients(s: str) -> list[str]:
    return [x.strip().lower() for x in s.split(",") if x.strip()]


def cmd_install(a) -> int:
    from lyractx.installer import install

    try:
        for ln in install(a.root, _clients(a.clients), dry_run=a.dry_run, allow_tools=a.allow_tools,
                          codex_scope=a.codex_scope, strict=a.strict, portable=a.portable):
            message(ln)
    except (ValueError, RuntimeError) as e:
        message(f"error: {e}", file=sys.stderr)
        return 2
    if not a.dry_run:
        message("\nRestart your agent/IDE so it picks up the MCP server. `lyractx doctor` checks the setup.")
    return 0


def cmd_uninstall(a) -> int:
    from lyractx.installer import uninstall

    for ln in uninstall(a.root, _clients(a.clients), a.codex_scope):
        message(ln)
    return 0


def cmd_init(a) -> int:
    from lyractx.bench import format_table, run_bench, save_default_tasks
    from lyractx.dashboard import write_dashboard
    from lyractx.installer import install

    p = Project(a.root)
    welcome(__version__)
    if a.dry_run:
        message("1/5 [dry-run] skipping graph build")
    elif not a.no_build:
        message("1/5 Building the Graphify graph (code only, local, no LLM)…")
        s = p.build()
        message(f"    {s['nodes']:,} nodes, {s['edges']:,} edges, {s['communities']:,} communities in {s['seconds']}s")
    message("2/5 Installing agent integrations…")
    try:
        for ln in install(a.root, _clients(a.clients), dry_run=a.dry_run, allow_tools=a.allow_tools,
                          codex_scope=a.codex_scope, strict=a.strict, portable=a.portable):
            message("    " + ln)
    except (ValueError, RuntimeError) as e:
        message(f"error: {e}", file=sys.stderr)
        return 2
    if not a.dry_run and not getattr(a, "no_memory", False):
        from lyractx.memory_client import initialize_memory, MemoryUnavailable, MemoryRequestError
        memo_welcome()
        message("3/5 Initializing LyraMemo…")
        try:
            message("    " + initialize_memory(p))
        except (MemoryUnavailable, MemoryRequestError, ValueError, OSError) as exc:
            message(f"    Warning: {exc}; code retrieval remains available.", file=sys.stderr)
    if a.dry_run or not p.has_graph():
        return 0
    if not a.no_bench:
        message("4/5 Benchmarking on this repo…")
        save_default_tasks(p) if not (p.lyractx_dir / "tasks.json").exists() else None
        res = run_bench(a.root)
        message("\n" + format_table(res) + "\n")
    message("5/5 Writing the dashboard…")
    out = write_dashboard(p)
    message(f"    {out}")
    message("\nDone. Restart your agent/IDE, then ask it a code question. `lyractx report --open` shows estimated context reduction.")
    return 0


def cmd_doctor(a) -> int:
    from lyractx.installer import CLIENTS, HOOK_MARK

    p = Project(a.root)
    ok = True

    def line(good: bool, msg: str, fix: str = ""):
        nonlocal ok
        ok &= good
        message(f"{'✓' if good else '✗'} {msg}" + (f"  → {fix}" if (fix and not good) else ""))

    line(sys.version_info >= (3, 10), f"Python {sys.version.split()[0]}", "needs Python 3.10+")
    try:
        gv = md.version("graphifyy")
        line(True, f"Graphify {gv}")
    except Exception:
        line(False, "Graphify not installed", "pip install graphifyy")
    try:
        import tree_sitter  # noqa: F401
        line(True, "tree-sitter available (exact symbol slicing)")
    except Exception:
        line(False, "tree-sitter missing; slicing falls back to heuristics", "pip install graphifyy")
    exe = shutil.which("lyractx")
    line(bool(exe), f"`lyractx` on PATH ({exe})" if exe else "`lyractx` not on PATH (configs will use `python -m lyractx`)", "pipx install lyractx")
    line(p.has_graph(), f"graph present ({p.graph_json})" if p.has_graph() else "no graph yet", "lyractx build")
    if p.has_graph():
        line(not p.is_stale(0), "graph is up to date" if not p.is_stale(0) else "graph is older than some source files", "lyractx build (the server also refreshes itself)")
        s = p.graph_stats()
        line(s["symbols"] > 0, f"{s['symbols']:,} code symbols indexed")
    mcp_claude = (p.root / ".mcp.json")
    st = p.root / ".claude" / "settings.json"
    found = {
        "claude": mcp_claude.exists() and "lyractx" in mcp_claude.read_text(encoding="utf-8", errors="ignore"),
        "copilot": (p.root / ".vscode" / "mcp.json").exists() and "lyractx" in (p.root / ".vscode" / "mcp.json").read_text(encoding="utf-8", errors="ignore"),
        "codex": (p.root / ".codex" / "config.toml").exists() and "lyractx" in (p.root / ".codex" / "config.toml").read_text(encoding="utf-8", errors="ignore"),
    }
    from lyractx import semantic as _sem

    st_ = _sem.status(p) if p.has_graph() else {"present": False}
    if st_["present"]:
        pend = st_.get("pending")
        line(not pend, f"semantic index: {st_['count']:,} symbols, {st_['model']}" + (f", {pend:,} to re-embed" if pend else ""),
             "lyractx embed")
    else:
        try:
            import fastembed  # noqa: F401
            message("· semantic search: extra installed, no index yet (lyractx embed)")
        except Exception:
            message("· semantic search: optional, not enabled (pip install 'lyractx[semantic]' then lyractx embed)")
    for c in CLIENTS:
        message(f"{'✓' if found[c] else '·'} {c}: {'MCP server registered' if found[c] else 'not installed here (lyractx install --clients ' + c + ')'}")
    for label, f, key in (("claude", mcp_claude, "mcpServers"), ("copilot", p.root / ".vscode" / "mcp.json", "servers")):
        try:
            ent = json.loads(f.read_text(encoding="utf-8")).get(key, {}).get("lyractx")
        except Exception:
            ent = None
        if ent:
            c = str(ent.get("command", ""))
            if not os.path.isabs(c):
                message(f"! {label}: server command is the bare `{c}`; apps started from the Dock/Start menu may not find it. "
                      f"Re-run `lyractx install` (without --portable) to write the full path.")
            elif not os.path.exists(c):
                message(f"! {label}: server command {c} does not exist; re-run `lyractx install`.")
    if not getattr(a, "no_probe", False):
        from lyractx.probe import probe_mcp

        for label, f, key in (("claude", mcp_claude, "mcpServers"), ("copilot", p.root / ".vscode" / "mcp.json", "servers")):
            try:
                ent = json.loads(f.read_text(encoding="utf-8")).get(key, {}).get("lyractx")
            except Exception:
                ent = None
            if not ent:
                continue
            r = probe_mcp(str(ent.get("command", "")), [str(x) for x in ent.get("args", [])], str(p.root))
            if r["ok"]:
                line(True, f"{label}: the MCP server starts and lists {len(r['tools'])} tools ({r['seconds']}s)")
            else:
                line(False, f"{label}: the MCP server does NOT work: {r['error']}", "fix the command in the config, then reload the app")
                if r["stderr"]:
                    message("    server said: " + r["stderr"].replace("\n", "\n    "))
        message("  If every server above starts but the assistant still has no lyractx tools, the app has not started or trusted it:")
        message("  Claude Code: run /mcp and approve it. VS Code: Command Palette > 'MCP: List Servers' > start/trust lyractx, then 'Configure Tools'.")
    hook_on = st.exists() and HOOK_MARK in st.read_text(encoding="utf-8", errors="ignore")
    message(f"{'✓' if hook_on else '·'} claude hook: {'installed' if hook_on else 'not installed'}  (mode: {p.config()['mode']})")
    message("\nAll good." if ok else "\nSome checks failed; see arrows above.")
    return 0 if ok else 1


def main(argv=None, *, prog="lyractx") -> int:
    common = _common()
    ap = argparse.ArgumentParser(prog=prog, description="LyraCtx, an LLM optimization engine. Less context. More intelligence.")
    ap.add_argument("--version", action="version", version=f"{prog} {__version__}")
    sub = ap.add_subparsers(dest="cmd")

    def add(name, fn, help_, **kw):
        sp = sub.add_parser(name, parents=[common], help=help_, **kw)
        sp.set_defaults(fn=fn)
        return sp

    sp = add("init", cmd_init, "build graph + install integrations + benchmark + dashboard")
    sp.add_argument("--clients", default="all", help="claude,copilot,codex or all (default: all)")
    sp.add_argument("--dry-run", action="store_true")
    sp.add_argument("--allow-tools", action="store_true", help="Claude Code: pre-approve the read-only lyractx tools")
    sp.add_argument("--strict", action="store_true", help="hooks deny redirectable calls instead of nudging")
    sp.add_argument("--portable", action="store_true", help="write bare `lyractx` into configs (safe to commit) instead of this machine's path")
    sp.add_argument("--codex-scope", choices=["project", "user"], default="project")
    sp.add_argument("--no-build", action="store_true")
    sp.add_argument("--no-bench", action="store_true")
    sp.add_argument("--no-memory", action="store_true", help="skip LyraMemo initialization")

    sp = add("build", cmd_build, "build or refresh the Graphify graph (code only, no LLM)")
    sp.add_argument("--force", action="store_true")
    sp = add("eval", cmd_eval, "compare keyword-only and hybrid retrieval on your own questions (needs the semantic index)")
    sp.add_argument("--tasks", default=None, help="tasks.json with question + expect (default: .lyractx/tasks.json)")
    sp = add("embed", cmd_embed, "build or refresh the optional semantic index (only changed symbols are re-embedded)")
    sp.add_argument("--force", action="store_true", help="re-embed everything")
    sp.add_argument("--status", action="store_true", help="show the index state and exit")
    add("status", cmd_status, "show graph status")
    sp = add("find", cmd_find, "locate symbols and connections (budgeted map)")
    sp.add_argument("question")
    sp.add_argument("--budget", type=int, default=1500)
    sp.add_argument("--depth", type=int, default=2)
    sp.add_argument("--quiet", action="store_true")
    sp = add("symbol", cmd_symbol, "read one function/class with callers and callees")
    sp.add_argument("name")
    sp.add_argument("--max-lines", type=int, default=120)
    sp.add_argument("--full-docs", action="store_true")
    sp.add_argument("--quiet", action="store_true")
    sp = add("pack", cmd_pack, "token-budgeted context pack for a task")
    sp.add_argument("task")
    sp.add_argument("--budget", type=int, default=4000)
    sp.add_argument("--quiet", action="store_true")
    sp = add("impact", cmd_impact, "what depends on a symbol")
    sp.add_argument("name")
    sp.add_argument("--depth", type=int, default=2)
    sp.add_argument("--quiet", action="store_true")
    sp = add("outline", cmd_outline, "symbols in a file with line numbers")
    sp.add_argument("path")
    sp.add_argument("--quiet", action="store_true")
    sp = add("stats", cmd_stats, "token savings so far")
    sp.add_argument("--json", action="store_true")
    sp = add("route", cmd_route, "which model tier does this task need? (logs the decision)")
    sp.add_argument("task")
    sp.add_argument("--client", default="claude", choices=["claude", "copilot", "codex"])
    sp.add_argument("--running", choices=["light", "standard", "heavy", "session"], help="tier you are actually running on, if known")
    sp = add("codex", cmd_codex, "route a task and run it with `codex exec -m <model for the chosen tier>`")
    sp.add_argument("task", nargs="+")
    sp.add_argument("--tier", choices=["light", "standard", "heavy"], help="force a tier instead of the router's pick")
    sp.add_argument("--dry-run", action="store_true", help="print the codex command, do not run it")
    sp.add_argument("--extra", nargs="*", default=[], help="extra args passed to codex exec")
    sp = add("usage", cmd_usage, "measured model mix from Claude Code transcripts")
    sp.add_argument("--since", help="ISO date, e.g. 2026-11-01 (default: all history)")
    sp.add_argument("--all", action="store_true", help="all history (default)")
    sp = add("logs", cmd_logs, "show local activity events")
    sp.add_argument("--follow", action="store_true")
    sp.add_argument("--limit", type=int, default=50)
    for flag in ("memory", "learning", "graph", "errors"):
        sp.add_argument("--" + flag, action="store_true")
    sp = add("learning", cmd_learning, "show recent learning qualification decisions")
    sp.add_argument("--limit", type=int, default=20)
    sp.add_argument("--json", action="store_true")
    sp = add("report", cmd_report, "write the HTML dashboard")
    sp.add_argument("--live", action="store_true", help="serve local interactive memory dashboard")
    sp.add_argument("--open", action="store_true")
    sp.add_argument("--bundle", metavar="DIR", help="write a self-contained folder (dashboard + graph.html) for sharing")
    sp = add("ab", cmd_ab, "MEASURED A/B: same questions with and without lyractx in headless Claude Code (real tokens and cost)")
    sp.add_argument("--tasks", help="tasks JSON (default .lyractx/tasks.json)")
    sp.add_argument("--repeats", type=int, default=2, help="runs per task per arm (default 2; more = less noise)")
    sp.add_argument("--limit", type=int, help="only the first N tasks")
    sp.add_argument("--model", help="same model for both arms (default: your Claude Code default)")
    sp.add_argument("--max-cost", type=float, default=5.0, help="stop after this many USD in total (default 5)")
    sp.add_argument("--run-budget", type=float, default=1.0, help="per-run USD cap passed to claude (default 1)")
    sp.add_argument("--claude-bin", default="claude")
    sp.add_argument("--keep", action="store_true", help="keep the temporary repo copies")
    sp.add_argument("--dry-run", action="store_true")
    sp.add_argument("--yes", action="store_true", help="confirm that this spends real usage")
    sp = add("bench", cmd_bench, "offline benchmark: grep+read vs Graphify vs lyractx")
    sp.add_argument("--tasks", help="tasks JSON (default .lyractx/tasks.json, auto-generated)")
    sp.add_argument("--init-tasks", action="store_true", help="(re)write starter tasks")
    sp.add_argument("--json", action="store_true")
    sp = add("demo", cmd_demo, "one command for a live demo: graph + benchmark + dashboard")
    sp.add_argument("--open", action="store_true")
    sp.add_argument("--bundle", metavar="DIR")
    add("serve", cmd_serve, "run the MCP server over stdio")
    sp = add("hook", cmd_hook, "agent hook entry point (reads JSON on stdin)")
    sp.add_argument("event", choices=["pretooluse"])
    sp = add("run", cmd_run, "run a command and compress its output (exact token savings)")
    sp.add_argument("cmd", nargs=argparse.REMAINDER)
    sp = add("install", cmd_install, "write MCP + hooks + guidance for Claude Code / Copilot / Codex")
    sp.add_argument("--clients", default="all")
    sp.add_argument("--dry-run", action="store_true")
    sp.add_argument("--allow-tools", action="store_true")
    sp.add_argument("--strict", action="store_true")
    sp.add_argument("--portable", action="store_true")
    sp.add_argument("--codex-scope", choices=["project", "user"], default="project")
    sp = add("uninstall", cmd_uninstall, "remove everything install added")
    sp.add_argument("--clients", default="all")
    sp.add_argument("--codex-scope", choices=["project", "user"], default="project")
    sp = add("doctor", cmd_doctor, "check the setup (also starts the configured MCP servers to prove they work)")
    sp.add_argument("--no-probe", action="store_true", help="skip starting the MCP servers")

    args = ap.parse_args(argv)
    if not getattr(args, "fn", None):
        ap.print_help()
        return 0
    try:
        return int(args.fn(args) or 0)
    except GraphError as e:
        message(f"error: {e}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        return 0
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
