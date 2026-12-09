# Chapter 5 · Learning, Memory Engine and approved skills

[← Contents](README.md) · [Next: Routing →](routing.md)

## First, understand the lifecycle

~~~mermaid
flowchart LR
    A[Completed and tested task] --> B{Learning qualification}
    B -- Rejected --> C[Assessment history only]
    B -- Accepted --> D[Candidate memory]
    D --> E[Independent review and evidence]
    E --> F[Verified memory]
    F --> G[Corroborated proposal]
    G --> H[Independent approval]
    H --> I[Approved skill]
~~~

An ordinary bug fix does not need to create reusable knowledge. **Recorded**, **verified** and **approved** are three different states.

### Qualification gate

The `lyractx_memory_record` MCP tool now submits a **qualification assessment** to the standalone Memory Engine instead of directly writing every requested learning.

It accepts a type, title, learning statement, evidence references, and the agent's boolean assessment of:

- `novel` — is this knowledge not already captured?
- `reusable` — will another task benefit from it?
- `futureValue` — would remembering it avoid repeated mistakes or investigation?

Example tool arguments (illustrative; not an instruction to blindly mark everything true):

~~~json
{
  "type": "corrective",
  "title": "Independent metrics counters can reset independently",
  "learning": "Calculate deltas separately for each cumulative counter, allowing per-counter resets.",
  "evidence": ["test:counter-reset-regression", "test:adapter-parity"],
  "qualification": {
    "novel": true,
    "reusable": true,
    "futureValue": true
  }
}
~~~

The executing agent **proposes** these assessments. The gate checks for supporting evidence references, unsafe content, explicit eligibility and normalized **exact** duplicates. It does not independently establish semantic novelty, authenticate passing tests or compare all possible equivalent phrasings.

Outcomes include `eligible`, `duplicate`, `missing_evidence`, `unsafe_content` and `insufficient_reusable_learning`. Rejected assessments are recorded outside the memory retrieval index.

See the result:

~~~bash
lyractx learning
lyractx learning --json
lyractx logs --learning
~~~

**Important:** Direct use of the standalone Memory Engine's legacy `record` operation is separate from this LyraCtx qualification path. Do not assume it enforces the same gate.

## Verification is a separate responsibility

An accepted assessment creates a **candidate**. A reviewer supplies independent test/review evidence to the standalone Memory Engine's `verify` operation. Memory Engine validates the receipt structure; it does **not** run the test or prove the reviewer was independent.

Verified memories may be retrieved for relevant tasks. A skill proposal requires corroborating verified learning and a separate approval decision. No MCP tool automatically verifies or approves.

## How memory enters a context pack

LyraCtx favors **current code**. If local memory is enabled, `lyractx pack` may append eligible verified memories and approved skills only within unused budget, with a combined cap of **20%** of the requested pack budget. If Memory Engine is unavailable, code retrieval should continue.

Memory text is *historical context*, not guaranteed current truth.

## Where it lives

- Local engine data: `.memory-engine/memory/memory.db`
- Local runtime dependency (when installed by LyraCtx): `.lyractx/memory-runtime/`
- Learning assessment history: in the Memory Engine database
- Report: `lyractx report --live --open` → **Learning Qualification**, **Memory Explorer**, **Skills Library**

Memory Engine requires Node.js **22.13+**. Initialization can fail open if npm is unavailable. Enablement is preserved in `.lyractx/config.json`; setting `memory.enabled` to `false` disables enrichment.

**Do not place secrets in learnings.** Project-local storage does not mean external LLMs will never receive retrieved memories.

## What to measure

A useful memory system should be judged by fewer repeated mistakes, correct independent tests, and relevant retrieval—not just how many candidates are accepted.

[Memory evaluation methodology →](memory-evaluation.md) · [Learning terms →](glossary.md#memory-and-learning)