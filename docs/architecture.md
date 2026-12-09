# Chapter 8 · Architecture and trust boundaries

[← Contents](README.md) · [Next: Reference →](reference.md)

## Overview

~~~mermaid
flowchart TD
  R[Repository source] --> G[Graphify: parsed code graph]
  R --> D[Project Intelligence: document paths and categories]
  G --> P[LyraCtx: find, symbol, impact, pack]
  D --> A[Generated project-aware agents]
  M[Standalone Memory Engine: candidates, verified memories, approved skills] --> P
  P --> C[MCP / CLI]
  A --> C
  C --> I[Claude Code / Codex / Copilot]
  P --> L[Local retrieval and activity ledgers]
  M --> H[Local dashboard and live console]
  L --> H
  G --> H
~~~

Graphify supplies code parsing and the graph. LyraCtx adds targeted code delivery, integrations, local instrumentation, optional memory enrichment, and user-facing reports.

## Key storage locations

| Path | Purpose | Should it be committed? |
|---|---|---|
| `.lyractx/config.json` | Project routing and memory configuration | Normally private; review before sharing |
| `.lyractx/ledger.jsonl` | Retrieval/routing metadata | No |
| `.lyractx/activity.jsonl` | Instrumented activity | No |
| `.lyractx/project-intelligence.json` | Document paths and categories | Usually no |
| `.lyractx/dashboard.html` | Generated project report | No, unless intentionally reviewed and exported |
| `.lyractx/memory-runtime/` | Optional local runtime dependency | No |
| `.memory-engine/memory/memory.db` | Historical memories and assessments | No |
| `graphify-out/` | Graphify-generated artifacts | Depends on your repository policy |
| `.mcp.json` / `.vscode/mcp.json` / `.codex/config.toml` | Client integrations | Review paths and secrets before sharing |
| `CLAUDE.md` / `AGENTS.md` / Copilot instructions | Client guidance; LyraCtx adds marked blocks | Review changes |

## Trust boundaries

- **MCP:** Tool declarations and client approval determine whether LyraCtx is callable. A registered server is not proof that every prompt uses it.
- **LLM:** LyraCtx itself can perform code-only indexing without a model key; a coding agent may still use a cloud LLM and send retrieved context externally.
- **Memory:** A candidate is not verified, and a verified memory is not an approved skill. Reviewer-supplied evidence is not cryptographically authenticated.
- **Project documents:** Paths are indexed without reading bodies into agent instructions. An agent that reads a document must assess trust and applicability.
- **Dashboard:** `report --live` serves loopback-only HTTP; its console may perform local memory mutations after user confirmation. Use it in a trusted environment.
- **Context and model routing:** Model selection through MCP is usually advice; only runtime-controlled execution can enforce a choice.

## What is intentionally separated

The **graph** reflects current code structure. The **document inventory** references intended requirements. **Memory Engine** handles historical learning status. **Skills** are approved reusable procedures. The **routing advisor** suggests discovery strategies. **Model-tier routing** chooses an execution tier where supported.

[Concepts →](concepts.md) · [Security and troubleshooting →](troubleshooting.md)