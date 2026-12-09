<p align="center">
  <img src="https://raw.githubusercontent.com/agentlyra-labs/lyractx/main/assets/lyractx-banner.png" alt="LyraCtx banner: lyractx wordmark in dark navy and violet with a converging-lines logo. Context optimization engine. Less context. More intelligence." width="900">
</p>

# LyraCtx

**Less context. More intelligence.**

LyraCtx is an LLM optimization engine that combines knowledge graph-powered repository intelligence, context engineering, token optimization, model routing and decision intelligence to improve the efficiency of AI coding agents. It extends [Graphify](https://github.com/Graphify-Labs/graphify) and supports Claude Code, Codex and GitHub Copilot through MCP, hooks and generated project guidance.

> **Release status:** LyraCtx has not been published to npm or PyPI yet. Use the [local installation](#installation) until the registry commands below are marked available.

## What is LyraCtx?

Coding agents spend most of their tokens finding code, not changing it. LyraCtx sits between the agent and the repository. It answers "where is this and what depends on it" from a local knowledge graph, returns exact, token-budgeted code instead of whole files, suggests a model tier for the task, and keeps an honest ledger of what it delivered against a stated baseline.

Everything runs locally. No LLM calls are made to build the graph, slice code or route.

## Why LyraCtx?

- **Fewer tokens in, same code out.** Symbol-level slices and context packs replace "grep, then read eight files".
- **Honest accounting.** Estimated retrieval savings, measured A/B results and optimization overhead are reported separately and never merged.
- **Agent-native.** One install registers the MCP server, hooks, slash commands and project-aware agent instructions for each supported client.
- **Local and inspectable.** State lives in `.lyractx/` and `graphify-out/` in your repository.

## Core capabilities

LyraCtx has four pillars, plus a supporting LyraMemo integration.

| Pillar | What it does | State |
|---|---|---|
| **Knowledge graph intelligence** | Code graph (Graphify) with `find`, `symbol`, `impact`, `outline`; incremental refresh | Available |
| **Context and token optimization** | Token-budgeted context packs, symbol-level slicing, deduplicated delivery, shell-output compression, a savings ledger | Available |
| **Intelligent model routing** | Scores a task and recommends the cheapest sufficient model tier | Available; advisory for most clients |
| **Decision intelligence** | Optional Laya advisor chooses native, hybrid or graph discovery | **Experimental**, opt-in, advisory |
| LyraMemo (supporting) | Evidence-gated learnings and approved skills included in packs | Available; needs the standalone LyraMemo |

Knowledge graph retrieval answers *what code is relevant*. Context optimization decides *how much of it to send*. Routing decides *which model should read it*. Decision intelligence decides *whether to use the graph at all*. They are separate stages and can be used independently.

## Architecture

```text
 agent / IDE ──MCP, hooks──▶ LyraCtx engine ──▶ Graphify knowledge graph (graphify-out/)
                                   │
                                   ├─ context packs, symbol slicer, shell filter
                                   ├─ model-tier router, optional decision advisor
                                   ├─ LyraMemo client (optional)
                                   └─ savings ledger ──▶ HTML report (.lyractx/dashboard.html)
```

See [docs/architecture.md](docs/architecture.md) for trust boundaries.

## Installation

**Requirements:** Python 3.10+. Node.js 22.13+ only if you use LyraMemo.

### From a local checkout (works today)

```bash
git clone https://github.com/agentlyra-labs/lyractx.git
cd lyractx
pip install .            # or: uv tool install .
lyractx --version
```

The npm wrapper can be built and installed from the same checkout. It delegates to the Python package, so install that first:

```bash
cd npm && npm pack && npm install -g ./lyractx-*.tgz
```

### From a registry (pending release)

These commands do not work until the first release is published.

```bash
npm install -g lyractx      # pending release
pip install lyractx         # pending release
uvx lyractx --help          # pending release
```

## Quick start

```bash
cd path/to/your-repository
lyractx init          # graph + agent integrations + memory + benchmark + report
lyractx doctor
lyractx report --open
```

`lyractx init` writes project-local files only (plus a Codex prompt in `~/.codex/prompts/`). Skip optional steps with `lyractx init --no-memory --no-bench`. Restart your agent or IDE afterwards so it loads the MCP server.

## Supported coding agents

Claude Code, OpenAI Codex and GitHub Copilot (VS Code). Select with `lyractx install --clients claude,copilot,codex`. MCP registration and IDE trust are required; routing cannot switch a client's model unless the client supports it (see [routing](docs/routing.md)).

## Knowledge graph and context optimization

Graphify builds the graph from your code with tree-sitter, locally and without an LLM. LyraCtx adds retrieval over it:

```bash
lyractx find "where is auth handled"
lyractx symbol UserService
lyractx impact UserService
lyractx pack "add rate limiting to login" --budget 1500
```

Graph generation, communities and AST extraction are Graphify's work. LyraCtx's contribution is symbol-level slicing, ranked and budgeted packs, hooks, MCP, routing, accounting and the dashboard. LyraCtx depends on Graphify as a library and does not copy its source.

## Token optimization methodology

For each call, LyraCtx models one possible alternative: grep the question's terms and read the top matching files in full. The difference between that estimated baseline and the tokens actually delivered is the **estimated** saving. It is not your LLM bill. Token counts use a built-in estimator, or exact `cl100k` counts with `pip install "lyractx[accurate]"`.

Three figures are kept apart: *estimated* retrieval savings, *measured* savings from `lyractx ab` (real headless Claude runs), and *overhead* such as memory context added to packs. Details: [docs/observability.md](docs/observability.md).

## Model routing

`lyractx route "task"` recommends a model tier from the task and graph. `lyractx codex "task"` launches `codex exec` on the configured tier. Claude Code and Copilot receive advice through slash commands and subagents. Decisions and estimated dollar effects appear in the report's routing section. Tier-to-model mappings and prices are configurable and are placeholders until you set them.

## Decision intelligence

The optional [Laya](https://pypi.org/project/laya/) advisor (`pip install "lyractx[decision]"`, MCP tool `lyractx_context_route`) recommends native search, hybrid or graph retrieval. It is **experimental**, advisory only, and not shown to reduce tokens. LyraCtx does not measure confidence or avoided LLM calls.

## LyraMemo integration

LyraCtx can record learnings through the standalone LyraMemo. Accepted learnings become candidates, are verified and approved separately, and approved skills can be included in packs within the token budget. Memory context adds tokens, so it is reported as overhead, not as savings. See [docs/memory.md](docs/memory.md).

## CLI command reference

`lyractx --help` lists every command: `init`, `build`, `status`, `find`, `symbol`, `pack`, `impact`, `outline`, `stats`, `route`, `codex`, `usage`, `logs`, `learning`, `report`, `ab`, `bench`, `demo`, `eval`, `embed`, `serve`, `hook`, `run`, `install`, `uninstall`, `doctor`. Full table: [docs/reference.md](docs/reference.md).

## MCP integration

`lyractx install` registers the `lyractx` MCP server (`lyractx serve`) for each chosen client. Tools: `lyractx_pack`, `lyractx_find`, `lyractx_symbol`, `lyractx_impact`, `lyractx_outline`, `lyractx_route`, `lyractx_savings`, `lyractx_context_route` (experimental), and the memory and skill tools listed in the [reference](docs/reference.md).

## Dashboard and reporting

```bash
lyractx report --open          # static HTML
lyractx report --live --open   # local interactive console incl. LyraMemo (trusted machines only)
```

The report groups recorded metrics into optimization overview, repository intelligence, context engineering, model routing, decision intelligence and memory. Sections without recorded data say so instead of showing placeholders. It has dark and light themes.

## Configuration

Project settings live in `.lyractx/config.json` (hook `mode`: `nudge`, `strict` or `off`; `read_threshold_tokens`; `shell_filter`; `price_per_mtok`; `routing`; `memory`). Environment variables: `LYRACTX_MODE`, `LYRACTX_PRICE_PER_MTOK`, `LYRACTX_SEMANTIC`, `LYRACTX_EMBEDDER`. Terminal colour follows `NO_COLOR`.

## Benchmarks

This repository publishes no benchmark numbers. `lyractx bench` runs an offline benchmark on your own repository, and `lyractx ab --dry-run` previews a measured A/B run. Results depend on your code and tasks.

## Limitations

- Savings are estimates against a modelled baseline unless measured with `lyractx ab`.
- Relevance is predicted; for small localized edits native search can be cheaper.
- Model routing is advisory for most clients.
- Decision intelligence is experimental.
- Project Intelligence indexes paths and categories, not document meaning.

## Development and contribution

```bash
pip install -e ".[dev]"
python -m pytest -q
```

Tests that need the standalone LyraMemo are skipped unless `LYRACTX_TEST_LYRAMEMO=1`.

## License and acknowledgements

Apache-2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). LyraCtx is built on [Graphify](https://github.com/Graphify-Labs/graphify) (Apache-2.0), which is a separate project with its own authorship. Third-party notices are preserved.
