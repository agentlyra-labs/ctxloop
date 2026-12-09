# Chapter 3 · Concepts without jargon

[← Contents](README.md) · [Previous: First workflow](workflow.md) · [Next: Project-aware agents →](agents.md)

## Four different kinds of knowledge

| Question | Where the answer comes from | LyraCtx component |
|---|---|---|
| **What does this code do now?** | Source files and their connections | Graphify graph + symbol slicer |
| **What should this product do?** | Requirements, architecture decisions, design and API documents | Project Intelligence inventory |
| **What did we learn previously?** | Candidate and verified evidence-backed memories | Memory Engine |
| **How should we repeat a validated approach?** | Independently approved procedures | Skills Library |

![Context sources and trust checkpoints](img/context-layers.svg)

These sources are *not interchangeable*. An unreviewed requirement is not a verified implementation fact. A memory candidate is not an approved skill. A dependency graph is not a complete product specification.

## Five words you will meet often

**Graph.** A representation of code symbols, files and their relationships. Graphify generates it.

**Context pack.** A bounded bundle of relevant code selected for one task. It may include eligible memories and approved skills within a shared budget.

**Baseline.** A *hypothetical* alternative: search for words and read the top matching files. This is not the actual native agent trace.

**Qualification.** A gate deciding whether a proposed learning is worth storing as a candidate. It is not independent verification.

**Trace.** Records of tool calls, routing decisions and memory activity. LyraCtx does not observe every action made by Claude, Codex or Copilot.

## Example: add an audio toggle

A simple page-level change may require reading one HTML or React component and one test. A broad graph pack could cost **more** tokens than that native read.

The appropriate workflow is to inspect scope, choose targeted discovery, make the change, test it, refresh the graph if the source changed, and assess whether the task revealed *reusable* learning. A routine UI feature need not create a memory.

The optional Laya integration currently only **advises** between native, hybrid and LyraCtx. It does not intercept every agent prompt or guarantee an optimal choice.

[Routing details →](routing.md) · [Why negative savings are possible →](observability.md)