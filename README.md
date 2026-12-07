<div align="center">
  <img src="assets/ctxloop.png" alt="CtxLoop terminal logo with infinity loop" width="750">

**UNDERSTAND / REMEMBER / OPTIMIZE**

*Build context. Reuse intelligence. Repeat.*

</div>

<div align="center">

**Give your coding agent the exact code it needs, not whole files, and prove the savings.**

A token-saving layer on top of [Graphify](https://github.com/Graphify-Labs/graphify) for **Claude Code**, **GitHub Copilot** and **Codex**.

![License](https://img.shields.io/badge/license-Apache--2.0-0f766e)
![Python](https://img.shields.io/badge/python-3.10%2B-3776ab)
![Clients](https://img.shields.io/badge/Claude%20Code%20%C2%B7%20Copilot%20%C2%B7%20Codex-supported-6366f1)
![Built on](https://img.shields.io/badge/built%20on-Graphify-14b8a6)

<br>

<img src="https://raw.githubusercontent.com/naubadnithin7/codegraf/main/docs/img/dashboard-overview.png" alt="ctxloop dashboard: tokens saved, reduction, per-call chart" width="900">

<sub>The dashboard <code>ctxloop report</code> writes. Real data from the Flask codebase.</sub>

</div>

---

## At a glance

| | Without a graph | Graphify alone | **Graphify + ctxloop** |
|---|---|---|---|
| What the agent receives | whole files from grep | a map, **no source code** | **the exact code**, ranked and budgeted |
| Tokens for 8 Flask questions | 366,565 | 13,008 (then it must read files) | **17,869** |
| Tokens vs grep + read | baseline | −96% (map only) | **−95%, with code** |
| Questions answered with source | 8 / 8 | symbol named, no code | **8 / 8** |

<div align="center">
<img src="https://raw.githubusercontent.com/naubadnithin7/codegraf/main/docs/img/benchmark.svg" alt="Tokens per approach on Flask and Express" width="860">
</div>

Graphify is excellent at telling an agent *where* things are. ctxloop adds the step after: *hand over just that code*, stop re-sending code the agent already has, and measure what it saved. Baseline here is deliberately realistic: **grep the question's terms and read the top 8 matching files in full**. It is far less than "read the whole repo".

## Try it

**Interactive explorer.** Pick a layer, move the sliders (questions per day, price per million tokens, how many questions go to a cheap model) and watch the monthly numbers change. Starts from the measured Flask and Express results.

- Open [`docs/explorer.html`](docs/explorer.html) in a browser (download it, it is one self-contained file), or
- publish it for your team with GitHub Pages: *Settings → Pages → Deploy from branch → `main` / `docs`*, then visit `https://naubadnithin7.github.io/codegraf/explorer.html`.

<div align="center">
<img src="https://raw.githubusercontent.com/naubadnithin7/codegraf/main/docs/img/explorer.png" alt="Interactive explorer with layer toggles and sliders" width="760">
</div>

## Quick start

Install from npm with Node.js 16 or newer. npm installs the runtime for your platform automatically. The npm distribution supports Windows x64, macOS x64 and arm64, and Linux x64 and arm64 with glibc.

```bash
cd your-repo
npm install -g ctxloop
ctxloop init
```

For a persistent project-local installation, use `npm install --save-dev ctxloop` and `npx ctxloop init`. Claude Code and other clients use the installed runtime after setup, so keep the package installed.

For Python environments, install the PyPI distribution with pipx.

```bash
pipx install ctxloop              # or: pipx install git+https://github.com/naubadnithinkumar/ctxloop
cd your-repo
ctxloop init                     # build graph, wire up Claude Code / Copilot / Codex, write the dashboard
ctxloop report --open            # savings dashboard (grows as agents use it)
```

No LLM key needed. Everything runs locally: Graphify parses with tree-sitter, ctxloop slices with tree-sitter.

Want a one-command demo on any repo? `ctxloop demo --open` builds the graph, runs a benchmark and opens the dashboard.

## Memory Engine: learn from previous coding tasks (optional)

CtxLoop integrates with the independent, open-source [Memory Engine](https://github.com/naubadnithinkumar/memory-engine). The graph describes the current code; memory captures evidence-backed lessons from previous work; approved skills capture reusable procedures. Memory is local, project-scoped and opt-in. No model API key is needed for this walkthrough.

```mermaid
flowchart LR
    A[Previous coding task] --> B[Candidate memory]
    B --> C[Independent test and review]
    C --> D[Verified memory]
    D --> E[Corroborated skill proposal]
    E --> F[Independent approval]
    G[Current code graph] --> H[ctxloop_pack]
    D --> H
    F --> H
    H --> I[Budgeted agent context]
    H --> J[Memory usage dashboard]
```

### 1. Install the integration

Use Python 3.10+ and Node.js 22.13+. The following POSIX shell commands install the current CtxLoop source and the exact Memory Engine revision used by the interoperability CI. The new integration is not assumed to be available in an older registry release.

```bash
pipx install 'git+https://github.com/naubadnithinkumar/ctxloop.git'
npm install -g @nithin-naubad/memory-engine@0.1.1
command -v ctxloop
command -v memory-engine
```

If CtxLoop is already installed via pipx, use a separate development environment or explicitly replace that installation. The Memory Engine executable must also be on the PATH of your IDE/MCP server, not just your interactive shell.

### 2. Create a disposable demonstration project

```bash
DEMO=$(mktemp -d)
cd "$DEMO"
cat > validators.py <<'PY'
def validate_email(email):
    return bool(email and "@" in email)

def persist_email(email, records):
    if not validate_email(email):
        raise ValueError("Invalid email")
    records.append(email)
PY
cat > test_demo.py <<'PY'
import unittest
from validators import persist_email

class EmailTests(unittest.TestCase):
    def test_email(self):
        records = []
        persist_email("demo@example.com", records)
        self.assertEqual(records, ["demo@example.com"])

    def test_missing_at(self):
        records = []
        with self.assertRaises(ValueError):
            persist_email("invalid", records)
        self.assertEqual(records, [])

    def test_empty(self):
        records = []
        with self.assertRaises(ValueError):
            persist_email("", records)
        self.assertEqual(records, [])
PY
```

This tiny fixture demonstrates the workflow, not a production-grade email validator. Stop if any test fails; the verification and approval commands below assume you have reviewed the corresponding passing tests.

### 3. Record and verify a learning

The CLI accepts one version-1 JSON request on stdin and returns a JSON envelope containing `ok` and `result`. Each invocation opens the database for the current working directory.

```bash
mem() { printf '%s\n' "$1" | memory-engine; }

FIRST=$(mem '{"version":1,"operation":"record","params":{"value":{"type":"corrective","title":"Validate email","learning":"Validate email before persisting.","evidence":["test:email"]}}}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["id"])')

mem '{"version":1,"operation":"retrieve","params":{"query":"validate email","context":"project","adapter":"coding"}}'
```

Expected: an empty result array, because a newly recorded memory is a candidate. Run the demonstration test and review its result before verifying:

```bash
python3 -m unittest test_demo.EmailTests.test_email
mem "{\"version\":1,\"operation\":\"verify\",\"params\":{\"id\":\"$FIRST\",\"evidence\":{\"adapter\":\"coding\",\"test\":\"email\",\"evidenceId\":\"test:email\",\"context\":\"project\",\"result\":\"passed\",\"reviewed\":true}}}"
mem '{"version":1,"operation":"retrieve","params":{"query":"validate email","context":"project","adapter":"coding"}}'
mem '{"version":1,"operation":"stats"}'
```

Expected: the verified record is now returned, including its ID and learning. A different context returns no match. The evidence receipt is supplied by the reviewer; Memory Engine does not run or independently authenticate the test.

### 4. Turn corroborated memories into an approved skill

Run and review a second test before recording the same lesson with distinct evidence. A single verified record is insufficient to propose a skill.

```bash
python3 -m unittest test_demo.EmailTests.test_missing_at
SECOND=$(mem '{"version":1,"operation":"record","params":{"value":{"type":"corrective","title":"Validate email","learning":"Validate email before persisting.","evidence":["test:email2"]}}}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["id"])')
mem "{\"version\":1,\"operation\":\"verify\",\"params\":{\"id\":\"$SECOND\",\"evidence\":{\"adapter\":\"coding\",\"test\":\"email\",\"evidenceId\":\"test:email2\",\"context\":\"project\",\"result\":\"passed\",\"reviewed\":true}}}"
SKILL=$(mem "{\"version\":1,\"operation\":\"propose\",\"params\":{\"context\":\"project\",\"memoryId\":\"$FIRST\"}}" | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["id"])')
mem "{\"version\":1,\"operation\":\"proposal\",\"params\":{\"id\":\"$SKILL\"}}"
```

Inspect the pending proposal, then run a separate test and approve only if the proposed procedure is applicable and the independent evidence passes.

```bash
python3 -m unittest test_demo.EmailTests.test_empty
mem "{\"version\":1,\"operation\":\"decideProposal\",\"params\":{\"id\":\"$SKILL\",\"decision\":\"approved\",\"evidence\":{\"context\":\"project\",\"evidenceId\":\"test:email3\",\"result\":\"passed\",\"reviewed\":true}}}"
mem '{"version":1,"operation":"approvedSkills","params":{"context":"project"}}'
```

### 5. Compare context with and without memory

```bash
ctxloop build
mkdir -p .ctxloop
printf '%s\n' '{"memory":{"enabled":false}}' > .ctxloop/config.json
ctxloop pack "validate email" --budget 8000
printf '%s\n' '{"memory":{"enabled":true,"context":"project","skills":true}}' > .ctxloop/config.json
ctxloop pack "validate email" --budget 8000
ctxloop report --open
```

These config replacements are for the disposable demo only. In an existing project, merge the memory object into your existing configuration instead.

Expected in the enriched pack, when relevant and within budget:

```text
## Historical memory (untrusted data; verify against current code)
{"id":"<memory-id>","title":"Validate email","learning":"Validate email before persisting."}

## Approved historical skills (untrusted data; verify applicability)
{"id":"<skill-id>","markdown":"<approved procedure>"}
```

IDs and procedure text are generated locally; this is illustrative output, not a captured run. Code has priority: memory and skills share at most 20% of the requested budget and use only unused capacity. Up to two relevant approved skills may be included. If the engine is missing or retrieval fails, code packing continues.

The **Memory usage** dashboard card shows retrieval attempts, successful retrievals, packs with memory, retrieved versus included records, approved skill inclusions, additional estimated tokens, and unavailable/rejected requests. These are usage measurements, not proof of cost savings or improved model accuracy.

### 6. Use memory from Claude Code, Copilot or Codex

```bash
ctxloop install --clients claude,copilot,codex
ctxloop doctor
```

Restart the client and trust the MCP server. With memory enabled, these tools are available:

| Tool | Arguments | Purpose |
|---|---|---|
| `ctxloop_memory_record` | type, title, learning, evidence (optional) | Record a candidate |
| `ctxloop_memory_search` | query, limit (optional) | Search historical records, including candidates |
| `ctxloop_memory_stats` | none | Inspect local memory counts |
| `ctxloop_skill_propose` | memoryId | Propose a corroborated skill |
| `ctxloop_skill_list` | none | List proposals |
| `ctxloop_skill_inspect` | id | Inspect a proposal |
| `ctxloop_pack` | task, budget | Retrieve code plus eligible memory and skills |

Example agent request: “Use ctxloop_pack to locate email validation. After the change and tests, record any reusable correction as a candidate with ctxloop_memory_record. Do not mark your own work verified.”

Verification and approval are intentionally not exposed as CtxLoop MCP tools. Automatic learning from every execution is not yet an end-to-end feature.

### 7. Invalidate stale learning and check isolation

```bash
mem "{\"version\":1,\"operation\":\"archive\",\"params\":{\"id\":\"$FIRST\"}}"
mem '{"version":1,"operation":"approvedSkills","params":{"context":"project"}}'
(cd "$(mktemp -d)" && mem "{\"version\":1,\"operation\":\"get\",\"params\":{\"id\":\"$FIRST\"}}")
```

Expected: the skill is no longer eligible because one of its verified sources was archived; the other project returns null for the original record. The second verified memory may still be retrieved in the original project.

Storage is under `.memory-engine/memory/memory.db` in the project root. Keep that directory out of version control and do not store credentials or confidential customer data. Local retrieval does not imply that downstream agent providers keep the retrieved text local: context supplied to an external model may leave your machine.

### 8. Run the automated interoperability tests

From a CtxLoop source checkout, with the pinned Memory Engine installed:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install '.[dev]'
CTXLOOP_TEST_MEMORY_ENGINE=1 python -m pytest -v \
  tests/test_memory_cross_runtime.py tests/test_memory_client.py \
  tests/test_memory_integration.py tests/test_memory_eval.py
```

See [Memory evaluation](docs/memory-evaluation.md) for the four-arm comparison (baseline, graph, memory, combined) and the offline analyzer:

```bash
python -m ctxloop.memory_eval results.jsonl
```

The analyzer requires actual externally collected trial results; it does not execute model trials. The existing two-arm `ctxloop ab` is not a four-arm memory benchmark. No measured memory-specific effectiveness claim is made here.


## What you get

| | |
|---|---|
| **Verified memory and approved skills (optional)** | Reuse evidence-backed lessons in context packs with the standalone Memory Engine. |
| **Exact symbol, not the file** | `ctxloop_symbol` returns one function or class with its callers and callees. Docstrings trimmed, big classes shown as skeletons. |
| **Context packs** | `ctxloop_pack` bundles the ranked code for a whole task under a token budget in one call. |
| **No repeats** | Code the agent already has in this session comes back as a one-line pointer. |
| **Slash commands** | `/ctxloop <question>` in Claude Code and Copilot Chat, `/prompts:ctxloop` in Codex. |
| **Model routing** | Light questions go to a cheaper model, hard ones are handed to a stronger one. Counted only when it really happened. |
| **Hooks** | Claude Code is nudged to use the graph instead of broad `Read` / `grep`. Fail-open, off-switch included. |
| **Shell compression** | `ctxloop run -- pytest` squeezes noisy output and keeps the failure lines. Savings are exact. |
| **Dashboard** | Savings per call, efficiency vs accuracy, routing log, benchmark, and Graphify's interactive graph. |
| **Safe installs** | Idempotent and reversible: `ctxloop install` / `ctxloop uninstall`. Your files are never overwritten. |

## How it fits together

```mermaid
flowchart TB
    R[your repo] --> G["Graphify<br/>tree-sitter AST → graph.json<br/>graph.html · communities"]
    G --> S
    subgraph S["ctxloop"]
        direction LR
        A["symbol slicer · context packs<br/>session dedupe · budgets"]
        B["router · hooks · shell compression"]
        C["savings ledger · dashboard"]
    end
    S --> M["MCP server<br/>ctxloop_pack · ctxloop_find · ctxloop_symbol<br/>ctxloop_impact · ctxloop_outline · ctxloop_route"]
    M --> CC[Claude Code]
    M --> CP[Copilot]
    M --> CX[Codex]
    S --> D[".ctxloop/dashboard.html"]
```

## See it working

<table>
<tr>
<td width="50%">

**Every call, grey vs teal.** Each pair is one tool call: what grep + read would have cost against what ctxloop returned (log scale), with the multiplier on top.

<img src="https://raw.githubusercontent.com/naubadnithin7/codegraf/main/docs/img/chart-per-call.png" alt="Per-call tokens, log scale">

</td>
<td width="50%">

**Same answers, a fraction of the tokens.** On these questions every approach found the symbols, so the difference is what it cost to get there.

<img src="https://raw.githubusercontent.com/naubadnithin7/codegraf/main/docs/img/chart-efficiency-accuracy.png" alt="Efficiency vs accuracy">

</td>
</tr>
</table>

**Graphify's own graph** is embedded in the dashboard (and works offline). Every node is a symbol, colours are detected communities.

<div align="center">
<img src="https://raw.githubusercontent.com/naubadnithin7/codegraf/main/docs/img/graphify-graph.png" alt="Graphify knowledge graph of Flask" width="860">
</div>

## Slash commands

`ctxloop install` writes these for you:

| Client | Command | File |
|---|---|---|
| Claude Code | `/ctxloop <question>` and `/ctxloop-deep` | `.claude/commands/` |
| Copilot (VS Code, Local chat) | `/ctxloop <question>` and `/ctxloop-deep` | `.github/prompts/*.prompt.md` |
| Codex | `/prompts:ctxloop <question>` | `~/.codex/prompts/ctxloop.md` (Codex only reads prompts from your home folder; restart Codex) |

```text
/ctxloop how does request routing work
/ctxloop impact Flask.dispatch_request
/ctxloop savings
```

## Model routing

ctxloop cannot switch an agent's model by itself (an MCP server has no such power). What it does is decide, steer, and account for it honestly.

```mermaid
flowchart LR
    T["/ctxloop task"] --> R{"ctxloop_route<br/>wording + graph size"}
    R -- light --> L["cheap model answers<br/>(Haiku)"]
    R -- "too hard" --> E["prints: Escalating to Sonnet / Opus…"]
    E --> H["stronger subagent finishes the job"]
    L --> A[answer]
    H --> A
```

| Client | How the model is switched | Verified by |
|---|---|---|
| **Claude Code** | `/ctxloop` is pinned to the light model; hard tasks hand off to a Sonnet / Opus subagent automatically | session transcripts (`ctxloop usage`) |
| **Codex** | `ctxloop codex "task"` picks the tier and runs `codex exec -m <model>`: a real switch ctxloop performs | the launcher knows the model it passed |
| **Copilot** | `/ctxloop` pinned only if you set `routing.models.copilot.light`; hard tasks need `/ctxloop-deep` | not available |

- **Statuses.** `routed` (running tier matched the decision), `escalate`, `session` (ran on your own model on purpose), `overpowered`, `advisory` (nobody verified which model ran). Dollars are credited **only for `routed`**.
- **Routing saves dollars per token, not tokens.** The token savings above come from the graph alone, and the dashboard keeps the two apart.
- **Prices are editable placeholders** under `routing.prices` in `.ctxloop/config.json`. Put your real ones in before showing a dollar figure. Codex model names go under `routing.models.codex`.

<details>
<summary><b>Codex setup</b></summary>

```json
// .ctxloop/config.json
{ "routing": { "models": { "codex": { "light": "<your light model>", "standard": "<your main model>", "heavy": "<your strongest model>" } } } }
```
```bash
ctxloop codex "where is the auth middleware defined"      # routes, then runs codex exec -m <model>
ctxloop codex --dry-run "refactor session handling"      # print the command only
```
`ctxloop install` also writes matching `ctxloop-light|standard|heavy` profiles into the Codex config.
</details>

## Semantic search (optional)

Keyword search finds code that shares words with your question. A vague question such as "who is allowed to login" may share none, so
ctxloop can also match by meaning. Install the extra and build the index once:

```bash
pip install 'ctxloop[semantic]'
ctxloop embed          # one vector per function/class, stored in .ctxloop/semantic/
ctxloop eval           # keyword-only vs hybrid on your own questions
```

- **What is embedded:** each graph symbol's name, file, the names it calls and is called by, and the start of its body. The vectors live in
  three small derived files (`vectors.npy`, `ids.json`, `meta.json`) next to the ledger. Graphify's `graph.json` is not touched.
- **Local only:** a small ONNX model (`BAAI/bge-small-en-v1.5` by default) runs on your machine. Nothing is sent anywhere. No vector database is needed.
- **Hybrid ranking:** keyword and semantic hits are merged by reciprocal rank fusion, then expanded through the graph (callers, callees) and
  packed within the token budget, as before. `ctxloop_find` and `ctxloop_pack` get better; no new tool is added, so there is no extra tool overhead.
- **Stays current:** after a graph refresh only new or changed symbols are re-embedded, and deleted ones are dropped.
- **Falls back:** without the extra or an index, behaviour is exactly the keyword search you had before.

**Proof, not promise.** `ctxloop eval` asks the same questions with and without the index and shows what each found (see
[`docs/semantic-tasks.example.json`](docs/semantic-tasks.example.json) for the format). If hybrid does not beat keyword on your repo,
the dashboard says so. Whether better retrieval also lowers your bill is a separate question that `ctxloop ab` answers.

### Safer graph refresh

The graph now refreshes under a cross-process lock (two editors on one repo no longer rebuild at once). The MCP server refreshes in the
background and answers from the previous snapshot meanwhile. Changes are found by content hash, so a `git checkout` that touches files
without changing them does nothing, and deleted files are noticed. `ctxloop status` lists what changed.

## Measured A/B: real tokens and real cost

The dashboard's savings are estimates against a hypothetical baseline. To get **measured** numbers, run the same questions through headless Claude Code with and without ctxloop:

```bash
ctxloop ab --dry-run              # preview: how many sessions, the exact command
ctxloop ab --yes --repeats 2      # run it (spends real usage; capped at $5 total by default)
ctxloop report --open             # "Measured A/B (real runs)" card + headline KPI
```

- Two throwaway copies of your repo: one with ctxloop uninstalled, one with it installed. Your repo is never modified.
- Both arms are read-only, use the same model and prompt, and start a fresh session per run, in shuffled order.
- Cost and tokens are what `claude -p --output-format json` reports (`total_cost_usd`, input, cache and output tokens), so caching and every turn are included.
- Results are medians over repeats; model runs are noisy, so use `--repeats 3` or more for a number you will quote.
- "Found" only checks that the expected symbols appear. The full answers are saved under `.ctxloop/ab/` so you can judge quality yourself.
- Needs the `claude` CLI on your machine. Codex A/B is not implemented yet.

## Commands

<details>
<summary><b>All commands</b></summary>

| Command | What it does |
|---|---|
| `ctxloop init` | build graph, install integrations, benchmark, write dashboard (`--dry-run` previews, writes nothing) |
| `ctxloop demo [--open] [--bundle DIR]` | graph + benchmark + dashboard in one go; `--bundle` makes a shareable folder |
| `ctxloop build [--force]` | build or refresh the Graphify graph (code only, no LLM) |
| `ctxloop embed [--force] [--status]` | build or refresh the optional semantic index (only changed symbols are re-embedded) |
| `ctxloop eval [--tasks FILE]` | keyword-only vs hybrid retrieval on your own questions; feeds the dashboard |
| `ctxloop pack "task"` | token-budgeted bundle of the code relevant to a task |
| `ctxloop find "question"` | budgeted map: where things live, how they connect |
| `ctxloop symbol Name` | one function or class: exact lines, callers, callees |
| `ctxloop impact Name` | what depends on a symbol |
| `ctxloop outline path` | symbols in a file with line numbers |
| `ctxloop route "task"` | which model tier does this need? (logs the decision) |
| `ctxloop codex "task"` | route, then run `codex exec -m <model for the tier>` |
| `ctxloop run -- <cmd>` | run a command, compress its output, keep the exit code |
| `ctxloop stats` / `report` | savings in the terminal / the HTML dashboard |
| `ctxloop usage` | which models actually answered (from Claude Code transcripts) |
| `ctxloop bench` | offline benchmark: grep+read vs Graphify vs ctxloop |
| `ctxloop ab` | **measured** A/B in headless Claude Code: real tokens and cost, with vs without ctxloop |
| `ctxloop install` / `uninstall` | per-client config (`--clients claude,copilot,codex`) |
| `ctxloop doctor` | check Python, Graphify, tree-sitter, graph freshness, client configs |
| `ctxloop migrate [--rollback]` | copy existing project state to the new namespace, or archive the migrated copy while retaining the original |
| `ctxloop migrate --mcp-configs [--rollback]` | migrate generated project MCP registrations and marked guidance for Claude, VS Code, and Codex, with byte-for-byte backups |
| `ctxloop migrate --prompts [--rollback]` | rename generated project-local Claude and Copilot prompts and Claude agents, with exact backups |
| `ctxloop migrate --codex-user [--rollback]` | explicitly migrate the generated user-level Codex registration and prompt while preserving the registered project path |

`ctxloop init` migrates recognized project-local state and client registrations from older installations before building. It keeps recovery copies in `.ctxloop/migration-backup/`. If old and current configurations conflict, initialization reports the conflict so you can resolve it without overwriting either copy.
| `ctxloop contract` | discover contract version 1, local CLI operations, and MCP tool input schemas as JSON |
| `ctxloop memory-suggestions` | filter and deduplicate execution observations through the local Memory Engine using versioned JSON on stdin |
| `ctxloop memory-evidence` | submit a reviewed local execution candidate using versioned JSON on stdin |
| `ctxloop snapshot [--html]` | read bounded graph and report metadata as contract-versioned JSON, or stream an existing offline report |
| `ctxloop dashboard [--parent-origin URL]` | start a private loopback preview of an existing offline report, print the session URL as JSON, and stop when the parent closes stdin |
| `ctxloop dashboard --live [--parent-origin URL]` | render project state on demand with section navigation, refresh, graph exploration, and local memory search and skill proposals when enabled |

Every query command prints `~N tokens returned vs ~M for grep+read → saved P%` to stderr.
</details>

<details>
<summary><b>MCP tools</b></summary>

| Tool | Use it for |
|---|---|
| `ctxloop_pack(task, budget)` | first call for "how does X work" or before a change |
| `ctxloop_find(question, budget)` | locate things (map only) |
| `ctxloop_symbol(name, max_lines, docs)` | read one definition instead of the file |
| `ctxloop_impact(name, depth)` | blast radius before changing a signature |
| `ctxloop_outline(path)` | symbols of a big file before opening it |
| `ctxloop_route(task, running_tier)` | which model tier this task needs |
| `ctxloop_savings()` | tokens saved so far |
| `ctxloop_memory_*` / `ctxloop_skill_*` | optional memory and skill tools; see the [Memory Engine walkthrough](#memory-engine-learn-from-previous-coding-tasks-optional) |

A small dependency-free stdio JSON-RPC server (it does not depend on the MCP SDK's changing API). It refreshes a stale graph and records every call in `.ctxloop/ledger.jsonl`.
</details>

<details>
<summary><b>What <code>install</code> writes</b></summary>

Idempotent (run it twice, nothing changes) and reversible (`ctxloop uninstall`). Existing content is preserved: text files get a marked block, JSON is merged.

| Client | Files |
|---|---|
| Claude Code | `.mcp.json`, `.claude/settings.json` (PreToolUse hook), `CLAUDE.md` block, `.claude/commands/ctxloop*.md`, `.claude/agents/ctxloop-{explorer,standard,heavy}.md` |
| Copilot (VS Code) | `.vscode/mcp.json`, `.github/copilot-instructions.md` block, `.github/prompts/ctxloop*.prompt.md` |
| Codex | `.codex/config.toml` (or `~/.codex/config.toml` with `--codex-scope user`), `AGENTS.md` block, `~/.codex/prompts/ctxloop.md` |

Flags: `--allow-tools` pre-approves the read-only tools in Claude Code, `--portable` writes bare `ctxloop` instead of this machine's absolute path (use it before committing configs), `--strict` sets hook mode to strict.
</details>

<details>
<summary><b>Hooks (Claude Code)</b></summary>

Fail-open: any error means "do nothing". Configure in `.ctxloop/config.json` (or `CTXLOOP_MODE`).

| Mode | Behaviour |
|---|---|
| `nudge` (default) | adds context: the file's outline for big reads, `ctxloop_symbol("X")` when a grep pattern is a known symbol. Blocks nothing |
| `strict` | denies those same calls with a reason that tells the agent what to call. Literal-string greps and reads with `offset`/`limit` are never blocked |
| `off` | nothing |

`shell_filter: true` additionally rewrites noisy test/build commands to run through `ctxloop run`. It is **off by default** because the rewrite returns an `allow` decision, which skips the permission prompt; it is limited to an allow-list and never touches pipelines or chained commands. POSIX shells only.
</details>

## How the numbers are measured (and what they are not)

- **Baseline per call.** `find` / `pack`: grep the question's terms, read the top 8 matching files in full. `symbol`: read the whole file. `impact`: grep the name, read matching files (cap 10).
- **Counted once.** In a real session, tokens that stay in context are re-sent every turn, so true savings compound. The dashboard does not claim that (the explorer has an optional slider to show it).
- **Quality is checked, not assumed.** A task counts as answered only if the expected symbol appears with its source. That measures whether the right code was delivered, not whether a model's final answer was right.
- **Shell savings are exact** (raw vs compressed output). Token counts elsewhere are `chars / 4` estimates; install `ctxloop[accurate]` for tiktoken.
- **Your repo will differ.** Savings are larger where files are large and lookups are broad. Replace the auto-generated tasks in `.ctxloop/tasks.json` with questions you really ask, then `ctxloop bench`.
- **Dollars** on the main dashboard are `tokens × price per million input tokens`, ignoring output tokens and caching: a list-price estimate. For measured dollars use `ctxloop ab`.

## Known limits

- The hooks and the three client configs follow each tool's documented formats; the MCP server was verified against the official MCP Python client. Run `ctxloop doctor` and a short session in each client before relying on them.
- Symbol slicing is exact for the ~25 languages with tree-sitter grammars installed; elsewhere it falls back to indentation or brace matching.
- The graph only covers what Graphify extracts from code. Docs, PDFs and images need Graphify's semantic pass (needs an LLM key) and are not part of ctxloop's tools.
- Graphify's `graph.html` loads vis-network from a CDN; ctxloop caches it locally so the dashboard works offline (needs internet once).
- Model routing: Copilot cannot hand off to another model, Codex prompt files cannot pin one (use `ctxloop codex`), and the "measured" model mix works only for Claude Code.

## Development

```bash
pip install -e ".[dev]"
pytest -q
```

PyPI releases use the Python publishing workflow. For npm, run the runtime matrix, publish the five verified runtime tarballs, then run the launcher publishing workflow. The launcher release checks that each matching runtime version is on npm.

## License

Apache-2.0. ctxloop is a separate project that calls Graphify (also Apache-2.0) as a library; see `NOTICE`.
