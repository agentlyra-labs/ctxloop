# Chapter 11 · Glossary and A–Z topic index

[← Contents](README.md) · [Previous: Troubleshooting](troubleshooting.md)

New to LyraCtx? Use this like the glossary and index at the back of a book. Each definition links to the chapter where it is explained.

## A–Z glossary

| Term | In plain English | Read more |
|---|---|---|
| **A/B run** | Two comparable agent execution paths; source of measured usage when the provider reports it | [Measurement](observability.md) |
| **Activity event** | A locally recorded, instrumented LyraCtx action; not a full IDE trace | [Activity](observability.md#inspect-the-trace) |
| **Agent** | A coding assistant working with project context and tools; generated specialists have different instructions | [Agents](agents.md) |
| **Approved skill** | A reusable procedure accepted after corroboration and separate approval | [Learning](memory.md) |
| **Baseline** | A simulated grep-and-read alternative used to estimate context cost | [Methodology](observability.md#baseline-methodology) |
| **Candidate** | Learning proposed for later verification; not retrievable as trusted guidance | [Memory](memory.md) |
| **Context pack** | A bounded set of relevant code, optionally enriched with eligible memory | [Concepts](concepts.md) |
| **Context route** | A suggestion to use native, hybrid or graph retrieval | [Routing](routing.md) |
| **LyraCtx** | Layer over Graphify that delivers targeted context, project references and local observability | [Architecture](architecture.md) |
| **Evidence** | Test/review references supporting a claim; a supplied reference is not independently authenticated | [Memory](memory.md) |
| **Graph** | Nodes and edges connecting source symbols, files and dependencies | [Concepts](concepts.md) |
| **Graphify** | Code parsing and knowledge-graph library on which LyraCtx builds | [Architecture](architecture.md) |
| **Hybrid discovery** | Targeted LyraCtx context plus native agent tools; currently experimental as a routing choice | [Routing](routing.md) |
| **Knowledge graph** | See **Graph** | [Architecture](architecture.md) |
| **Laya** | Optional local decision model adapter; not enabled or validated by default | [Routing](routing.md) |
| **Learning qualification** | Gate that accepts or rejects a proposed reusable learning before storing a candidate | [Memory](memory.md#qualification-gate) |
| **Live dashboard** | Local HTTP interface for report viewing and Memory Engine operations | [Reports](observability.md) |
| **MCP** | Model Context Protocol; interface by which supported agents call LyraCtx tools | [Reference](reference.md#mcp-tools-exposed-to-compatible-clients) |
| **Memory Engine** | Standalone, project-scoped store for candidate/verified memories, assessments and skills | [Memory](memory.md) |
| **Model route** | A suggestion or runtime-specific choice of LLM tier, not necessarily a context strategy | [Routing](routing.md#model-tier-routing-is-different) |
| **Native discovery** | Using the coding agent's ordinary file/search/read tools | [Routing](routing.md) |
| **Observed tool calls** | Recorded LyraCtx tool calls for the chosen source; not total agent steps | [Reports](observability.md) |
| **Project Intelligence** | Metadata index of project docs, rules, skills and agent files | [Agents](agents.md) |
| **Qualification assessment** | Stored decision and reason; rejected assessments are not in the memory retrieval index | [Memory](memory.md#qualification-gate) |
| **Retrieval trace** | Metadata showing a retrieval and the historical knowledge included when applicable | [Reports](observability.md) |
| **Session** | Identifier grouping LyraCtx engine calls; not always the same as a user task | [Trace](observability.md#inspect-the-trace) |
| **Symbol** | A parsed function, class or other code element addressable by the graph | [Reference](reference.md#code-and-context) |
| **Token estimate** | Approximate units of retrieval text; may use characters divided by four | [Methodology](observability.md#baseline-methodology) |
| **Verified memory** | A candidate with reviewer-supplied evidence that passed the Memory Engine's validation | [Memory](memory.md) |

## Topic index

### Installation and configuration
[Prerequisites](quickstart.md#before-you-begin) · [Installation](quickstart.md#step-1--install) · [Initialize](quickstart.md#step-2--initialize-your-repository) · [MCP troubleshooting](troubleshooting.md#why-isnt-lyractx-showing-up-inside-codex-claude-or-copilot) · [Command table](reference.md)

### Code navigation
[Find symbols](reference.md#code-and-context) · [Read one symbol](reference.md#code-and-context) · [Impact analysis](reference.md#code-and-context) · [Context packs](concepts.md) · [Native versus graph](routing.md)

### Memory and learning
[Qualification criteria](memory.md#qualification-gate) · [Rejected assessments](memory.md#qualification-gate) · [Verification](memory.md#verification-is-a-separate-responsibility) · [Approved skills](memory.md) · [Learning history](reference.md#dashboard-learning-and-activity)

### Observability and evidence
[What metrics count](observability.md#know-what-each-number-counts) · [Negative savings](observability.md#why-negative-savings-are-possible) · [Activity logs](observability.md#inspect-the-trace) · [Actual A/B](observability.md#measure-actual-agent-usage-separately) · [Memory evaluation](memory-evaluation.md)

### Agent and project knowledge
[Implementer](agents.md#two-roles-customized-for-this-project) · [Retriever](agents.md#two-roles-customized-for-this-project) · [Documentation inventory](agents.md#what-happens-when-you-initialize) · [Trust boundaries](architecture.md#trust-boundaries)

[Return to the beginning →](README.md)