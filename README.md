<div align="center">
  <img src="assets/lyractx-banner.svg" alt="LyraCtx terminal wordmark, green with amber infinity mark" width="720">

  **Context that builds. Knowledge that stays.**

  Code context · Project intelligence · Evidence-backed memory
</div>

# LyraCtx

LyraCtx helps coding agents locate relevant code, discover project documentation, and reuse *verified* engineering knowledge without loading an entire repository into a conversation. It builds on [Graphify](https://github.com/Graphify-Labs/graphify) and supports Claude Code, Codex, and GitHub Copilot through MCP and generated project guidance.

**The important distinction:** LyraCtx estimates *retrieval context* against a simulated grep-and-read baseline. It does **not** claim that this is your actual LLM token bill. For measured headless Claude usage, use the separate `lyractx ab` workflow.

## Get started

**Requirements:** Python 3.10+; Node.js 22.13+ and npm if using Memory Engine. A coding-agent client is optional for CLI use.

~~~bash
pipx install lyractx
cd path/to/your-repository
lyractx init
lyractx doctor
lyractx report --open
~~~

`lyractx init` builds the graph, installs supported agent integrations, initializes local Memory Engine when available, runs a repository benchmark, and writes a report. It can download the standalone Memory Engine dependency. To skip it or the benchmark, use `lyractx init --no-memory --no-bench`.

The generated files stay project-local. Restart your coding-agent client to load the MCP server and agent instructions.

[**First 10 minutes →**](docs/quickstart.md) · [**Troubleshoot setup →**](docs/troubleshooting.md)

## Read the documentation like a book

**[Documentation home, table of contents and reading paths](docs/README.md)**

| Your question | Start here |
|---|---|
| What does LyraCtx do? | [Concepts in plain English](docs/concepts.md) |
| How do I install and use it? | [Quickstart](docs/quickstart.md) |
| How are my implementer and retriever customized? | [Project-aware agents](docs/agents.md) |
| How does memory qualify, verify and become a skill? | [Learning and Memory Engine](docs/memory.md) |
| When does it use native, hybrid or graph discovery? | [Routing: current vs experimental](docs/routing.md) |
| What do the dashboard numbers *actually* mean? | [Report and measurements](docs/observability.md) |
| Which commands and tools exist? | [CLI and MCP reference](docs/reference.md) |
| What do the technical terms mean? | [Glossary and index](docs/glossary.md) |

## Explore the current experience

![Diagram of LyraCtx's current reports and project-intelligence areas; illustrative, not a benchmark screenshot](docs/img/report-map.svg)

The illustration above is a **navigation guide**, not a captured run or a claim about savings. For your actual graph, metrics, qualification history and live activity, run:

~~~bash
lyractx report --live --open
~~~

The live report runs on your machine and includes a local Memory Engine console. Use it only in a trusted environment. The static report can be opened with `lyractx report --open`.

## What is available today?

| Capability | State | Important boundary |
|---|---|---|
| Graph-based `find` / `symbol` / `impact` / `outline` / `pack` | Available | Graph is generated from code; relevant context is still a prediction |
| Claude Code, Codex and Copilot integration | Available | MCP registration and IDE trust are required |
| Project Intelligence discovery | Available | Indexes **paths and categories**, not the full meaning of documents |
| Project-aware implementer and read-only retriever | Available | Generated instructions adapt to discovered references; enforcement is instruction-based |
| Local Memory Engine and learning qualification | Available | Accepted learning becomes a **candidate**, not verified knowledge |
| Approved skills in context packs | Available | Separate verification and approval; constrained by context budget |
| Live activity events and interactive dashboard | Available | Only instrumented LyraCtx actions, not every agent action |
| Model-tier routing | Available, limited | Advisory for most clients; MCP cannot change a client's model |
| Laya native / hybrid / graph context routing | **Experimental, opt-in** | Advisory only; not default or verified as beneficial |
| End-to-end LLM token and cost savings | **Requires a measured A/B run** | Retrieval estimates are not provider usage records |

## Why this matters

Graphify helps map code. LyraCtx uses the map to hand over targeted code, tracks project conventions and relevant historical learning, and exposes *where* estimated context may be saved **or wasted**. Sometimes a simple native file search is better. LyraCtx is not a replacement for your agent's reasoning, tests, review, or security policy.

[Architecture →](docs/architecture.md) · [Metrics methodology →](docs/observability.md) · [Evaluation protocol →](docs/memory-evaluation.md)

## License

Apache-2.0. LyraCtx is an independent project built on Graphify; see [NOTICE](NOTICE).