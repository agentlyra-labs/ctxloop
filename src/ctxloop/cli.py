"""ctxloop command line."""
from __future__ import annotations

import argparse
import importlib.metadata as md
import json
import shutil
import os
import sys
import webbrowser

from ctxloop import __version__
from ctxloop import ledger as _ledger
from ctxloop.engine import Engine, Result
from ctxloop.project import GraphError, Project


def _common() -> argparse.ArgumentParser:
    c = argparse.ArgumentParser(add_help=False)
    c.add_argument("--root", default=".", help="project root (default: current directory)")
    return c


def _emit(r: Result, quiet: bool = False) -> int:
    print(r.text)
    if r.ok and not quiet:
        pct = f"{100 * (1 - r.returned / r.baseline):.0f}%" if r.baseline else "n/a"
        note = " (duplicate, suppressed)" if r.deduped else ""
        sys.stderr.write(f"\n[ctxloop] ~{r.returned:,} tokens returned vs ~{r.baseline:,} for grep+read → saved {pct}{note}\n")
    return 0 if r.ok else 1


def _json_result(**fields) -> None:
    from ctxloop.contract import CONTRACT_VERSION

    print(json.dumps({"contractVersion": CONTRACT_VERSION, **fields}, default=str))


def _public_graph_stats(stats: dict) -> dict:
    return {key: value for key, value in stats.items() if key != "graph_json"}


def cmd_build(a) -> int:
    p = Project(a.root)
    if not p.try_lock():
        print("Another ctxloop refresh is running; waiting for it to finish...",
              file=sys.stderr if a.json else sys.stdout)
        finished = p.wait_unlocked(900.0)
        if finished and p.has_graph() and not a.force:
            s = p.graph_stats()
            if a.json:
                _json_result(graph=_public_graph_stats(s), action="reused")
                return 0
            print(f"Graph is up to date: {s['nodes']:,} nodes, {s['edges']:,} edges, {s['symbols']:,} code symbols.")
            return 0
        if not p.try_lock():
            print("Could not take the refresh lock; try again.", file=sys.stderr if a.json else sys.stdout)
            return 1
    try:
        s = p.build(force=a.force)
    finally:
        p.unlock()
    if a.json:
        _json_result(graph=_public_graph_stats(s), action="indexed")
        return 0
    print(f"Graph ready ({s['mode']}, {s['seconds']}s): {s['nodes']:,} nodes, {s['edges']:,} edges, "
          f"{s['communities']:,} communities, {s['symbols']:,} code symbols.")
    print(f"  map:    {p.graph_html}")
    print(f"  report: {p.report_md}")
    return 0


def cmd_embed(a) -> int:
    from ctxloop import semantic

    p = Project(a.root)
    if a.status:
        st = semantic.status(p)
        if not st["present"]:
            print("No semantic index yet. Build one with `ctxloop embed` (needs: pip install 'ctxloop[semantic]').")
            return 0
        pend = "unknown" if st["pending"] is None else f"{st['pending']:,}"
        print(f"Semantic index: {st['count']:,} symbols, model {st['model']} ({st['dim']} dims), {pend} symbols waiting to be re-embedded.")
        return 0
    if not p.try_lock():
        print("Another ctxloop refresh is running; waiting for it to finish...")
        p.wait_unlocked(900.0)
    else:
        p.unlock()
    p.ensure_graph(True)
    try:
        emb = semantic.get_embedder(p)
    except semantic.SemanticUnavailable as e:
        print(str(e))
        return 1

    def prog(done, total):
        if total:
            print(f"\r  embedding {done:,}/{total:,}", end="", flush=True)

    r = semantic.refresh(p, emb, force=a.force, progress=prog)
    if r["embedded"]:
        print()
    print(f"Semantic index ready: {r['total']:,} symbols ({r['embedded']:,} embedded, {r['reused']:,} reused, "
          f"{r['removed']:,} removed) with {r['model']} in {r['seconds']}s.")
    print(f"  stored in {semantic.sem_dir(p)} (derived data; safe to delete)")
    return 0


def cmd_eval(a) -> int:
    from ctxloop import retrieval, semantic

    try:
        res = retrieval.run_eval(a.root, a.tasks)
    except semantic.SemanticUnavailable as e:
        print(str(e), file=sys.stderr if a.json else sys.stdout)
        return 1
    if a.json:
        _json_result(evaluation=res)
        return 0
    print(retrieval.format_table(res))
    print("  saved: .ctxloop/retrieval.json (the dashboard shows it)")
    return 0


def cmd_status(a) -> int:
    p = Project(a.root)
    if a.json:
        present = p.has_graph()
        _json_result(
            graph=_public_graph_stats(p.graph_stats()) if present else None,
            stale=p.is_stale(0) if present else None,
            refreshing=p.refreshing(),
        )
        return 0
    if not p.has_graph():
        print("No graph yet. Run `ctxloop build` or `ctxloop init`.")
        return 1
    s = p.graph_stats()
    print(f"Project: {p.root}")
    print(f"Graph:   {s['nodes']:,} nodes · {s['edges']:,} edges · {s['communities']:,} communities · {s['symbols']:,} code symbols")
    ch = p.changes()
    if ch and (ch["added"] or ch["modified"] or ch["deleted"]):
        print(f"Stale:   yes, {len(ch['modified'])} modified, {len(ch['added'])} added, {len(ch['deleted'])} deleted "
              f"(run `ctxloop build`; the server refreshes automatically)")
    else:
        print(f"Stale:   {'yes, run `ctxloop build` (the server refreshes automatically)' if p.is_stale(0) else 'no'}")
    if p.refreshing():
        print("Refresh: running now")
    print(f"Mode:    {p.config()['mode']}")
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
    recs = _ledger.Ledger(p.ctxloop_dir).read()
    price = float(p.config().get("price_per_mtok", 3.0))
    if a.json:
        _json_result(live=_ledger.summarize(recs, price, {"agent", "cli", "shell"}),
                     bench=_ledger.summarize(recs, price, {"bench"}))
        return 0
    for title, src in (("Live usage (agents + CLI + shell)", {"agent", "cli", "shell"}), ("Benchmark", {"bench"})):
        s = _ledger.summarize(recs, price, src)
        print(f"\n{title}")
        if not s["calls"]:
            print("  nothing recorded yet")
            continue
        print(f"  {s['calls']} calls · {s['returned']:,} tokens returned vs {s['baseline']:,} baseline")
        print(f"  saved {s['saved']:,} tokens ({s['pct']}%, {s['ratio']}x) ≈ ${s['usd_saved']} at ${price:g}/M input tokens")
        for tool, t in sorted(s["by_tool"].items(), key=lambda kv: -(kv[1]["baseline"] - kv[1]["returned"])):
            print(f"    {tool:<8} {t['calls']:>4} calls  {t['returned']:>9,} vs {t['baseline']:>10,}")
        if s["hooks"]:
            print("  hooks: " + ", ".join(f"{k} ×{v}" for k, v in s["hooks"].items()))
    from ctxloop import router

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

    from ctxloop import router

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
        print(f"[ctxloop] no Codex model configured for tier '{tier}'. Set routing.models.codex.{tier} in .ctxloop/config.json "
              f"(any model name your Codex accepts). Running on Codex's default model instead.", file=sys.stderr)
    cmd = ["codex", "exec"] + (["-m", model] if model else []) + a.extra + [task]
    if a.dry_run:
        print(" ".join(cmd))
        return 0
    if not shutil.which("codex"):
        print("[ctxloop] `codex` was not found on PATH.", file=sys.stderr)
        return 127
    return subprocess.call(cmd, cwd=str(p.root))


def cmd_usage(a) -> int:
    from ctxloop import router, usage

    p = Project(a.root)
    u = usage.scan(p.root, router.config(p), since=None if a.all else a.since)
    if not u:
        print(f"No Claude Code transcripts found for this project ({usage.transcripts_dir(p.root)}).")
        return 1
    print(f"Measured model mix from Claude Code transcripts ({u['dir']})")
    for name, row in sorted(u["families"].items(), key=lambda kv: -kv[1]["usd"]):
        print(f"  {name:<7} {row['messages']:>5} replies  in {row['input']:>10,}  out {row['output']:>9,}  cache-read {row['cache_read']:>11,}  ≈ ${row['usd']}")
    print(f"  window: {u['first']} .. {u['last']}")
    print(f"  total ≈ ${u['usd_total']} list-price equivalent (not your bill; from routing.prices in .ctxloop/config.json)")
    return 0


def cmd_report(a) -> int:
    from ctxloop.dashboard import write_dashboard

    p = Project(a.root)
    if not p.has_graph():
        print("No graph yet. Run `ctxloop build` first.")
        return 1
    out = write_dashboard(p, bundle=a.bundle)
    print(f"Dashboard written: {out}")
    if a.bundle:
        print("The folder is self-contained (dashboard.html + graph.html): zip or share it as is.")
    if a.open:
        webbrowser.open(out.as_uri())
    return 0


def cmd_ab(a) -> int:
    from ctxloop import ab

    if not a.dry_run and not a.yes:
        print(f"ctxloop ab runs each benchmark question (repeats x 2 arms) as headless Claude Code sessions, with and without ctxloop, and spends real usage\n"
              f"(capped at ${a.max_cost:g} total, ${a.run_budget:g} per run). Re-run with --yes to start, or --dry-run to preview.", file=sys.stderr)
        return 2
    try:
        res = ab.run_ab(a.root, a.tasks, repeats=a.repeats, limit=a.limit, model=a.model, max_cost=a.max_cost, run_budget=a.run_budget,
                        dry_run=a.dry_run, keep=a.keep, claude_bin=a.claude_bin)
    except RuntimeError as e:
        print(f"[ctxloop ab] {e}", file=sys.stderr)
        return 1
    if a.dry_run:
        print(f"Would run {res['runs']} sessions ({res['tasks']} tasks x {res['repeats']} repeats x 2 arms), cap ${res['max_cost']:g}.")
        print("Example command (treatment arm):\n  " + " ".join(res["example"]))
        return 0
    print(ab.format_table(res))
    return 0


def cmd_bench(a) -> int:
    from ctxloop.bench import format_table, run_bench, save_default_tasks

    p = Project(a.root)
    p.ensure_graph(True)
    if a.init_tasks or (not (p.ctxloop_dir / "tasks.json").exists() and not a.tasks):
        path = save_default_tasks(p)
        print(f"Wrote starter tasks to {path} (edit them to use your own questions).\n")
    res = run_bench(a.root, a.tasks)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(format_table(res))
    return 0


def cmd_demo(a) -> int:
    from ctxloop.bench import format_table, run_bench, save_default_tasks
    from ctxloop.dashboard import write_dashboard

    p = Project(a.root)
    if not p.has_graph():
        print("Building the Graphify graph (code only, local, no LLM)…")
        s = p.build()
        print(f"  {s['nodes']:,} nodes, {s['edges']:,} edges in {s['seconds']}s\n")
    if not (p.ctxloop_dir / "tasks.json").exists():
        save_default_tasks(p)
    print("Running benchmark…\n")
    res = run_bench(a.root)
    print(format_table(res))
    out = write_dashboard(p, bundle=a.bundle)
    print(f"\nDashboard: {out}")
    if a.open:
        webbrowser.open(out.as_uri())
    return 0


def cmd_serve(a) -> int:
    from ctxloop.mcp_server import serve

    serve(a.root)
    return 0


def cmd_hook(a) -> int:
    from ctxloop.hooks import main_stdin

    return main_stdin(a.root)


def cmd_run(a) -> int:
    from ctxloop.shellfilter import run

    argv = list(a.cmd)
    if argv and argv[0] == "--":
        argv = argv[1:]
    return run(argv, a.root)


def _clients(s: str) -> list[str]:
    return [x.strip().lower() for x in s.split(",") if x.strip()]


def cmd_install(a) -> int:
    from ctxloop.installer import install

    try:
        for ln in install(a.root, _clients(a.clients), dry_run=a.dry_run, allow_tools=a.allow_tools,
                          codex_scope=a.codex_scope, strict=a.strict, portable=a.portable):
            print(ln)
    except (ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if not a.dry_run:
        print("\nRestart your agent/IDE so it picks up the MCP server. `ctxloop doctor` checks the setup.")
    return 0


def cmd_uninstall(a) -> int:
    from ctxloop.installer import uninstall

    for ln in uninstall(a.root, _clients(a.clients), a.codex_scope):
        print(ln)
    return 0


def cmd_init(a) -> int:
    from ctxloop.bench import format_table, run_bench, save_default_tasks
    from ctxloop.dashboard import write_dashboard
    from ctxloop.installer import ignore_project_state, install
    from ctxloop.migration import migrate_for_init

    p = Project(a.root)
    if not a.dry_run:
        try:
            migrated = migrate_for_init(p.root)
            if migrated:
                ignore_project_state(p.root)
        except (OSError, ValueError) as error:
            print(f"Cannot migrate project files: {error}", file=sys.stderr)
            return 2
        if migrated:
            print(migrated)
    if a.dry_run:
        print("1/4 [dry-run] skipping graph build")
    elif not a.no_build:
        print("1/4 Building the Graphify graph (code only, local, no LLM)…")
        s = p.build()
        print(f"    {s['nodes']:,} nodes, {s['edges']:,} edges, {s['communities']:,} communities in {s['seconds']}s")
    print("2/4 Installing agent integrations…")
    try:
        for ln in install(a.root, _clients(a.clients), dry_run=a.dry_run, allow_tools=a.allow_tools,
                          codex_scope=a.codex_scope, strict=a.strict, portable=a.portable):
            print("    " + ln)
    except (ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.dry_run or not p.has_graph():
        return 0
    if not a.no_bench:
        print("3/4 Benchmarking on this repo…")
        save_default_tasks(p) if not (p.ctxloop_dir / "tasks.json").exists() else None
        res = run_bench(a.root)
        print("\n" + format_table(res) + "\n")
    print("4/4 Writing the dashboard…")
    out = write_dashboard(p)
    print(f"    {out}")
    print("\nDone. Restart your agent/IDE, then ask it a code question. `ctxloop report --open` shows the savings.")
    return 0


def cmd_doctor(a) -> int:
    from ctxloop.installer import CLIENTS, has_claude_hook

    p = Project(a.root)
    ok = True

    def line(good: bool, msg: str, fix: str = ""):
        nonlocal ok
        ok &= good
        print(f"{'✓' if good else '✗'} {msg}" + (f"  → {fix}" if (fix and not good) else ""))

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
    exe = shutil.which("ctxloop")
    line(bool(exe), f"`ctxloop` on PATH ({exe})" if exe else "`ctxloop` not on PATH (configs will use `python -m ctxloop`)", "pipx install ctxloop")
    line(p.has_graph(), f"graph present ({p.graph_json})" if p.has_graph() else "no graph yet", "ctxloop build")
    if p.has_graph():
        line(not p.is_stale(0), "graph is up to date" if not p.is_stale(0) else "graph is older than some source files", "ctxloop build (the server also refreshes itself)")
        s = p.graph_stats()
        line(s["symbols"] > 0, f"{s['symbols']:,} code symbols indexed")
    mcp_claude = (p.root / ".mcp.json")
    st = p.root / ".claude" / "settings.json"
    found = {
        "claude": mcp_claude.exists() and "ctxloop" in mcp_claude.read_text(encoding="utf-8", errors="ignore"),
        "copilot": (p.root / ".vscode" / "mcp.json").exists() and "ctxloop" in (p.root / ".vscode" / "mcp.json").read_text(encoding="utf-8", errors="ignore"),
        "codex": (p.root / ".codex" / "config.toml").exists() and "ctxloop" in (p.root / ".codex" / "config.toml").read_text(encoding="utf-8", errors="ignore"),
    }
    from ctxloop import semantic as _sem

    st_ = _sem.status(p) if p.has_graph() else {"present": False}
    if st_["present"]:
        pend = st_.get("pending")
        line(not pend, f"semantic index: {st_['count']:,} symbols, {st_['model']}" + (f", {pend:,} to re-embed" if pend else ""),
             "ctxloop embed")
    else:
        try:
            import fastembed  # noqa: F401
            print("· semantic search: extra installed, no index yet (ctxloop embed)")
        except Exception:
            print("· semantic search: optional, not enabled (pip install 'ctxloop[semantic]' then ctxloop embed)")
    for c in CLIENTS:
        print(f"{'✓' if found[c] else '·'} {c}: {'MCP server registered' if found[c] else 'not installed here (ctxloop install --clients ' + c + ')'}")
    for label, f, key in (("claude", mcp_claude, "mcpServers"), ("copilot", p.root / ".vscode" / "mcp.json", "servers")):
        try:
            ent = json.loads(f.read_text(encoding="utf-8")).get(key, {}).get("ctxloop")
        except Exception:
            ent = None
        if ent:
            c = str(ent.get("command", ""))
            if not os.path.isabs(c):
                print(f"! {label}: server command is the bare `{c}`; apps started from the Dock/Start menu may not find it. "
                      f"Re-run `ctxloop install` (without --portable) to write the full path.")
            elif not os.path.exists(c):
                print(f"! {label}: server command {c} does not exist; re-run `ctxloop install`.")
    if not getattr(a, "no_probe", False):
        from ctxloop.probe import probe_mcp

        for label, f, key in (("claude", mcp_claude, "mcpServers"), ("copilot", p.root / ".vscode" / "mcp.json", "servers")):
            try:
                ent = json.loads(f.read_text(encoding="utf-8")).get(key, {}).get("ctxloop")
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
                    print("    server said: " + r["stderr"].replace("\n", "\n    "))
        print("  If every server above starts but the assistant still has no ctxloop tools, the app has not started or trusted it:")
        print("  Claude Code: run /mcp and approve it. VS Code: Command Palette > 'MCP: List Servers' > start/trust ctxloop, then 'Configure Tools'.")
    hook_on = st.exists() and has_claude_hook(st)
    print(f"{'✓' if hook_on else '·'} claude hook: {'installed' if hook_on else 'not installed'}  (mode: {p.config()['mode']})")
    print("\nAll good." if ok else "\nSome checks failed; see arrows above.")
    return 0 if ok else 1


def cmd_contract(_args) -> int:
    from ctxloop.contract import describe

    print(json.dumps(describe()))
    return 0


def cmd_memory_evidence(args) -> int:
    from ctxloop.memory_client import MemoryClient, MemoryRequestError, MemoryUnavailable

    project = Project(args.root)
    config = project.config().get("memory")
    if not isinstance(config, dict) or config.get("enabled") is not True:
        print("Project memory is disabled.", file=sys.stderr)
        return 1
    try:
        raw = sys.stdin.buffer.read(65_537)
        if len(raw) > 65_536:
            raise ValueError("Execution evidence exceeds the size limit.")
        request = json.loads(raw)
        extracting = args.cmd == "memory-suggestions"
        required = {"contractVersion", "observations"} if extracting else {"contractVersion", "runId", "value"}
        if not isinstance(request, dict) or set(request) != required:
            raise ValueError("Invalid execution evidence request.")
        if type(request["contractVersion"]) is not int or request["contractVersion"] != 1:
            raise ValueError("Unsupported execution evidence contract.")
        client = MemoryClient(project.root)
        if extracting:
            _json_result(candidates=client.request("extractExecutionCandidates", observations=request["observations"]))
        else:
            _json_result(candidate=client.request("recordExecution", runId=request["runId"], value=request["value"]))
    except (OSError, ValueError, MemoryRequestError, MemoryUnavailable) as error:
        print(f"Cannot record execution evidence: {error}", file=sys.stderr)
        return 1
    return 0


def cmd_dashboard(args) -> int:
    from ctxloop.dashboard_server import serve_dashboard

    try:
        serve_dashboard(Project(args.root), args.parent_origin, live=args.live)
    except (OSError, ValueError) as error:
        print(f"Cannot start dashboard: {error}", file=sys.stderr)
        return 1
    return 0


def cmd_snapshot(args) -> int:
    from ctxloop.contract import graph_snapshot, report_preview

    project = Project(args.root)
    try:
        if args.html:
            report = report_preview(project)
            if report is None:
                return 1
            sys.stdout.buffer.write(report.encode("utf-8"))
        else:
            print(json.dumps(graph_snapshot(project)))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Cannot read project snapshot: {error}", file=sys.stderr)
        return 1
    return 0


def cmd_migrate(args) -> int:
    from ctxloop.migration import migrate, migrate_mcp_configs, migrate_prompts, rollback

    try:
        root = Project(args.root).root
        if args.codex_user:
            from pathlib import Path

            from ctxloop.installer import _codex_prompt_path

            count = migrate_mcp_configs(
                Path.home().resolve() / ".codex", rollback_changes=args.rollback, user_codex=True,
            )
            count += migrate_prompts(
                _codex_prompt_path().parent.absolute(), rollback_changes=args.rollback, user_codex=True,
            )
            print(f"Updated {count} user-level Codex file(s).")
        elif args.prompts:
            count = migrate_prompts(root, rollback_changes=args.rollback)
            print(f"Updated {count} project prompt file(s).")
        elif args.mcp_configs:
            count = migrate_mcp_configs(root, rollback_changes=args.rollback)
            print(f"Updated {count} project MCP configuration file(s).")
        else:
            operation = rollback if args.rollback else migrate
            print(operation(root))
    except (OSError, ValueError) as error:
        print(f"Migration failed: {error}", file=sys.stderr)
        return 1
    return 0


def main(argv=None, *, prog="ctxloop") -> int:
    common = _common()
    ap = argparse.ArgumentParser(prog=prog, description="Token-saving layer on top of Graphify.")
    ap.add_argument("--version", action="version", version=f"{prog} {__version__}")
    sub = ap.add_subparsers(dest="cmd")

    def add(name, fn, help_, **kw):
        sp = sub.add_parser(name, parents=[common], help=help_, **kw)
        sp.set_defaults(fn=fn)
        return sp

    add("contract", cmd_contract, "describe the versioned local integration interface as JSON")
    add("memory-evidence", cmd_memory_evidence, "record a reviewed execution candidate from versioned JSON on stdin")
    add("memory-suggestions", cmd_memory_evidence, "extract safe execution learning suggestions from versioned JSON on stdin")
    sp = add("dashboard", cmd_dashboard, "serve a private offline dashboard session on loopback")
    sp.add_argument("--parent-origin", help="allow framing by this exact loopback Workbench origin")
    sp.add_argument("--live", action="store_true", help="render the current project state on each request")
    sp = add("snapshot", cmd_snapshot, "read bounded graph and report metadata without rebuilding")
    sp.add_argument("--html", action="store_true", help="return the existing offline report as UTF-8 HTML")
    sp = add("migrate", cmd_migrate, "migrate existing local project state")
    sp.add_argument("--rollback", action="store_true")
    scope = sp.add_mutually_exclusive_group()
    scope.add_argument("--mcp-configs", action="store_true", help="migrate project-local MCP configuration and guidance")
    scope.add_argument("--prompts", action="store_true", help="migrate generated project-local prompts and agents")
    scope.add_argument("--codex-user", action="store_true", help="migrate the generated user-level Codex config and prompt")

    sp = add("init", cmd_init, "build graph + install integrations + benchmark + dashboard")
    sp.add_argument("--clients", default="all", help="claude,copilot,codex or all (default: all)")
    sp.add_argument("--dry-run", action="store_true")
    sp.add_argument("--allow-tools", action="store_true", help="Claude Code: pre-approve the read-only ctxloop tools")
    sp.add_argument("--strict", action="store_true", help="hooks deny redirectable calls instead of nudging")
    sp.add_argument("--portable", action="store_true", help="write bare `ctxloop` into configs (safe to commit) instead of this machine's path")
    sp.add_argument("--codex-scope", choices=["project", "user"], default="project")
    sp.add_argument("--no-build", action="store_true")
    sp.add_argument("--no-bench", action="store_true")

    sp = add("build", cmd_build, "build or refresh the Graphify graph (code only, no LLM)")
    sp.add_argument("--force", action="store_true")
    sp.add_argument("--json", action="store_true", help="emit the versioned indexing result")
    sp = add("eval", cmd_eval, "compare keyword-only and hybrid retrieval on your own questions (needs the semantic index)")
    sp.add_argument("--json", action="store_true", help="emit the versioned evaluation result")
    sp.add_argument("--tasks", default=None, help="tasks.json with question + expect (default: .ctxloop/tasks.json)")
    sp = add("embed", cmd_embed, "build or refresh the optional semantic index (only changed symbols are re-embedded)")
    sp.add_argument("--force", action="store_true", help="re-embed everything")
    sp.add_argument("--status", action="store_true", help="show the index state and exit")
    sp = add("status", cmd_status, "show graph status")
    sp.add_argument("--json", action="store_true", help="emit the versioned index status")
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
    sp = add("report", cmd_report, "write the HTML dashboard")
    sp.add_argument("--open", action="store_true")
    sp.add_argument("--bundle", metavar="DIR", help="write a self-contained folder (dashboard + graph.html) for sharing")
    sp = add("ab", cmd_ab, "MEASURED A/B: same questions with and without ctxloop in headless Claude Code (real tokens and cost)")
    sp.add_argument("--tasks", help="tasks JSON (default .ctxloop/tasks.json)")
    sp.add_argument("--repeats", type=int, default=2, help="runs per task per arm (default 2; more = less noise)")
    sp.add_argument("--limit", type=int, help="only the first N tasks")
    sp.add_argument("--model", help="same model for both arms (default: your Claude Code default)")
    sp.add_argument("--max-cost", type=float, default=5.0, help="stop after this many USD in total (default 5)")
    sp.add_argument("--run-budget", type=float, default=1.0, help="per-run USD cap passed to claude (default 1)")
    sp.add_argument("--claude-bin", default="claude")
    sp.add_argument("--keep", action="store_true", help="keep the temporary repo copies")
    sp.add_argument("--dry-run", action="store_true")
    sp.add_argument("--yes", action="store_true", help="confirm that this spends real usage")
    sp = add("bench", cmd_bench, "offline benchmark: grep+read vs Graphify vs ctxloop")
    sp.add_argument("--tasks", help="tasks JSON (default .ctxloop/tasks.json, auto-generated)")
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
        print(f"error: {e}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        return 0
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
