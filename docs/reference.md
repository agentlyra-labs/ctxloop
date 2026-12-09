# Chapter 9 · CLI and MCP reference

[← Contents](README.md) · [Next: Troubleshooting →](troubleshooting.md)

All commands run from a repository root unless given `--root PATH` on the relevant subcommand. Always run `lyractx COMMAND --help` for version-specific flags.

## Setup and maintenance

| Command | Purpose |
|---|---|
| `lyractx --version` | Print installed Python LyraCtx version |
| `lyractx init` | Build graph, install integrations, initialize memory, benchmark and report |
| `lyractx init --no-memory --no-bench` | Skip local memory setup and offline benchmark |
| `lyractx install --clients claude,copilot,codex` | Install integrations without whole init workflow |
| `lyractx uninstall --clients claude,copilot,codex` | Remove owned integrations |
| `lyractx doctor` | Diagnose dependencies, indexes, integrations and MCP probes |
| `lyractx build` | Refresh the graph after source changes |
| `lyractx build --force` | Rebuild regardless of usual freshness checks |
| `lyractx status` | Show project/graph status |
| `lyractx embed` / `lyractx embed --status` | Optional semantic index, when dependencies are present |

## Code and context

| Command | Purpose |
|---|---|
| `lyractx find "question"` | Locate code symbols and relationships |
| `lyractx symbol "Name"` | Return one code definition and neighbours |
| `lyractx outline "path"` | List symbols in a file |
| `lyractx impact "Name"` | Dependency / blast-radius lookup |
| `lyractx pack "task" --budget 1500` | Produce a bounded context bundle |
| `lyractx run -- pytest -q` | Run a shell command while compressing noisy output |
| `lyractx eval --tasks tasks.json` | Evaluate optional keyword/hybrid lookup |

## Dashboard, learning and activity

| Command | Purpose |
|---|---|
| `lyractx report --open` | Write and open static HTML dashboard |
| `lyractx report --live --open` | Serve local interactive report and Memory Engine console |
| `lyractx report --bundle DIR` | Export static self-contained report bundle |
| `lyractx stats` / `lyractx stats --json` | Summarize recorded retrieval estimates |
| `lyractx learning` / `lyractx learning --json` | Recent qualification decisions |
| `lyractx logs` | Recent instrumented events |
| `lyractx logs --follow` | Keep watching the event stream |
| `lyractx logs --learning` / `--memory` / `--graph` / `--errors` | Filter event categories or errors |

`lyractx logs --follow` runs in a terminal by choice; `init` does not start a blocking watcher.

## Model tier, benchmarking and demonstrations

| Command | Purpose |
|---|---|
| `lyractx route "task"` | Recommend LLM tier; not automatic session switching |
| `lyractx codex "task"` | Launch configured Codex model tier via `codex exec` |
| `lyractx usage` | Summarize supported Claude Code model transcripts |
| `lyractx bench` | **Offline** simulated retrieval benchmark |
| `lyractx bench --json` | Structured offline benchmark results |
| `lyractx ab --dry-run` | Preview **measured** headless Claude comparison |
| `lyractx ab --yes` | Execute paid A/B runs; obey configured limits |
| `lyractx demo --open` | Build/show a local demonstration with offline benchmark |

## MCP tools exposed to compatible clients

| Tool | Use |
|---|---|
| `lyractx_pack` | Relevant code bundle |
| `lyractx_find` | Find matching symbols |
| `lyractx_symbol` | Exact symbol source |
| `lyractx_impact` | Dependency relationships |
| `lyractx_outline` | File symbol map |
| `lyractx_route` | Model-tier recommendation |
| `lyractx_savings` | Context estimate summary |
| `lyractx_context_route` | **Experimental** optional Laya context-strategy advisor |
| `lyractx_memory_search` | Historical memory search; may include candidates |
| `lyractx_memory_record` | Learning **qualification** and candidate creation if accepted |
| `lyractx_memory_stats` | Memory status counts |
| `lyractx_skill_propose` | Propose a skill (not approve) |
| `lyractx_skill_list` / `lyractx_skill_inspect` | Review skill proposals |

The MCP tool names and the terminal CLI names are different interfaces to the same installed project. Some workflows (memory verification or skill approval) intentionally require the standalone Memory Engine or live console and are **not** exposed as self-approval MCP calls.

## Common flags

`--clients` selects installed agent types. `--portable` writes a bare command rather than a machine-specific path into client configuration. `--strict` makes supported Claude hooks deny redirectable requests rather than merely nudge. `--allow-tools` pre-approves eligible read-only Claude tools; review your trust policy first.

[Quickstart →](quickstart.md) · [Routing →](routing.md) · [Troubleshooting →](troubleshooting.md)