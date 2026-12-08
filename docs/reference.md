# Chapter 9 · CLI and MCP reference

[← Contents](README.md) · [Next: Troubleshooting →](troubleshooting.md)

All commands run from a repository root unless given `--root PATH` on the relevant subcommand. Always run `ctxloop COMMAND --help` for version-specific flags.

## Setup and maintenance

| Command | Purpose |
|---|---|
| `ctxloop --version` | Print installed Python Ctxloop version |
| `ctxloop init` | Build graph, install integrations, initialize memory, benchmark and report |
| `ctxloop init --no-memory --no-bench` | Skip local memory setup and offline benchmark |
| `ctxloop install --clients claude,copilot,codex` | Install integrations without whole init workflow |
| `ctxloop uninstall --clients claude,copilot,codex` | Remove owned integrations |
| `ctxloop doctor` | Diagnose dependencies, indexes, integrations and MCP probes |
| `ctxloop build` | Refresh the graph after source changes |
| `ctxloop build --force` | Rebuild regardless of usual freshness checks |
| `ctxloop status` | Show project/graph status |
| `ctxloop embed` / `ctxloop embed --status` | Optional semantic index, when dependencies are present |

## Code and context

| Command | Purpose |
|---|---|
| `ctxloop find "question"` | Locate code symbols and relationships |
| `ctxloop symbol "Name"` | Return one code definition and neighbours |
| `ctxloop outline "path"` | List symbols in a file |
| `ctxloop impact "Name"` | Dependency / blast-radius lookup |
| `ctxloop pack "task" --budget 1500` | Produce a bounded context bundle |
| `ctxloop run -- pytest -q` | Run a shell command while compressing noisy output |
| `ctxloop eval --tasks tasks.json` | Evaluate optional keyword/hybrid lookup |

## Dashboard, learning and activity

| Command | Purpose |
|---|---|
| `ctxloop report --open` | Write and open static HTML dashboard |
| `ctxloop report --live --open` | Serve local interactive report and Memory Engine console |
| `ctxloop report --bundle DIR` | Export static self-contained report bundle |
| `ctxloop stats` / `ctxloop stats --json` | Summarize recorded retrieval estimates |
| `ctxloop learning` / `ctxloop learning --json` | Recent qualification decisions |
| `ctxloop logs` | Recent instrumented events |
| `ctxloop logs --follow` | Keep watching the event stream |
| `ctxloop logs --learning` / `--memory` / `--graph` / `--errors` | Filter event categories or errors |

`ctxloop logs --follow` runs in a terminal by choice; `init` does not start a blocking watcher.

## Model tier, benchmarking and demonstrations

| Command | Purpose |
|---|---|
| `ctxloop route "task"` | Recommend LLM tier; not automatic session switching |
| `ctxloop codex "task"` | Launch configured Codex model tier via `codex exec` |
| `ctxloop usage` | Summarize supported Claude Code model transcripts |
| `ctxloop bench` | **Offline** simulated retrieval benchmark |
| `ctxloop bench --json` | Structured offline benchmark results |
| `ctxloop ab --dry-run` | Preview **measured** headless Claude comparison |
| `ctxloop ab --yes` | Execute paid A/B runs; obey configured limits |
| `ctxloop demo --open` | Build/show a local demonstration with offline benchmark |

## MCP tools exposed to compatible clients

| Tool | Use |
|---|---|
| `ctxloop_pack` | Relevant code bundle |
| `ctxloop_find` | Find matching symbols |
| `ctxloop_symbol` | Exact symbol source |
| `ctxloop_impact` | Dependency relationships |
| `ctxloop_outline` | File symbol map |
| `ctxloop_route` | Model-tier recommendation |
| `ctxloop_savings` | Context estimate summary |
| `ctxloop_context_route` | **Experimental** optional Laya context-strategy advisor |
| `ctxloop_memory_search` | Historical memory search; may include candidates |
| `ctxloop_memory_record` | Learning **qualification** and candidate creation if accepted |
| `ctxloop_memory_stats` | Memory status counts |
| `ctxloop_skill_propose` | Propose a skill (not approve) |
| `ctxloop_skill_list` / `ctxloop_skill_inspect` | Review skill proposals |

The MCP tool names and the terminal CLI names are different interfaces to the same installed project. Some workflows (memory verification or skill approval) intentionally require the standalone Memory Engine or live console and are **not** exposed as self-approval MCP calls.

## Common flags

`--clients` selects installed agent types. `--portable` writes a bare command rather than a machine-specific path into client configuration. `--strict` makes supported Claude hooks deny redirectable requests rather than merely nudge. `--allow-tools` pre-approves eligible read-only Claude tools; review your trust policy first.

[Quickstart →](quickstart.md) · [Routing →](routing.md) · [Troubleshooting →](troubleshooting.md)