# Visuals and screenshot policy

[← Contents](README.md) · [Report guide](observability.md)

## Why the old screenshots were removed

Screenshots from early releases displayed obsolete product names, old layouts, and benchmark figures that could be mistaken for current measured LLM savings. A release README should not imply those numbers are universal.

## What the handbook now shows

| File | What it represents | Evidence type |
|---|---|---|
| [`img/init-terminal.svg`](img/init-terminal.svg) | Current `lyractx init` stages | Illustrated command guide |
| [`img/report-map.svg`](img/report-map.svg) | Dashboard navigation and metric meanings | Illustrative UI map |
| [`img/context-layers.svg`](img/context-layers.svg) | Code, documentation, memory and approved skill responsibilities | Architecture diagram |

These visuals are **not captured screenshots** and contain no claimed benchmark results. The repository's `assets/lyractx-banner.svg` is the current, correctly branded LyraCtx logo—not a screenshot.

## How to make a genuine, release-specific screenshot

1. Install the exact LyraCtx release you intend to document and run `lyractx --version`.
2. Choose a safe public example repository without confidential customer code.
3. Run `lyractx init`, then `lyractx doctor`. Verify the MCP server actually works if documenting agent activity.
4. Run real examples relevant to the screenshot—don't populate the dashboard with invented numbers.
5. Open `lyractx report --live --open`, inspect the Overview, Project Intelligence, Learning Qualification, Memory Explorer and Activity sections, and capture them.
6. Redact usernames, absolute local paths, secrets, private repository names, memory text and localhost access details before sharing.
7. Caption the screenshot with the **LyraCtx version**, **repository/fixture**, **date**, and whether each number is an **estimate**, **offline benchmark**, or **measured provider result**.
8. Never recycle an old capture after a major UI or metric-definition change. If no trustworthy run is available, prefer a clearly labelled illustration instead.

A screenshot that shows no agent calls should **not** be used to claim savings attributable to an agent. A screenshot showing negative context reduction must preserve the negative sign and explain the simulated baseline.

## Editorial rule

Docs must be verifiable from code and actual CLI behaviour; incomplete features belong under **Experimental** or **Limitations**, not under measured outcomes.

[Back to the handbook →](README.md)