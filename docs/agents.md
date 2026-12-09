# Chapter 4 · Project-aware agents and documentation

[← Contents](README.md) · [Next: Memory →](memory.md)

## What happens when you initialize?

`lyractx init` calls the Project Intelligence scanner. It looks for repository documentation and existing instructions under conventional folders such as:

~~~text
docs/architecture/       docs/api/            docs/design/
docs/requirements/       docs/engineering/    docs/context/
docs/templates/          docs/tracking/
.claude/rules/           .claude/skills/      .claude/agents/
.github/agents/          .github/instructions/
.codex/agents/
~~~

These are **examples**, not required folder names. The scanner checks additional conventional roots too.

It stores a bounded **path-and-category inventory** in:

~~~text
.lyractx/project-intelligence.json
~~~

The generated agent instructions include a concise project-category summary and tell agents to load applicable docs only when needed.

## Two roles, customized for this project

| Role | What it should do | What it should not do |
|---|---|---|
| `lyractx-implementer` | Discover code and documents, implement, run tests, refresh the graph and assess reusable learning | Self-verify a memory or self-approve a skill |
| `lyractx-retriever` | Navigate code and relevant documents, retrieve verified memories and approved skills, return evidence | Edit code, run tests, record learnings, verify/approve |

The roles are **not** newly trained models. Their names remain stable across repositories; their *project references* differ. The read-only boundary is defined in instructions, not a filesystem sandbox or tool permission mechanism.

![How project references feed the two generated agents](img/context-layers.svg)

## What customization currently means

**Yes:** discovery of available categories, path inventory, preserved existing rules/workflows, generation of per-client agent instructions with relevant-reference guidance.

**Not yet:** semantic understanding of every document, automatic generation of arbitrary roles from PRDs, automatic doc refresh on every file change, or proof that an agent read each required document. Keep important product and security rules in the client's enforced instructions.

The dashboard's **Project Intelligence** panel shows the discovered references. An index is not a statement that the documents have been checked for correctness or reviewed.

## Existing project files are preserved

The installer merges MCP registration and adds marked instruction blocks. LyraCtx-generated specialist agent files are owned by LyraCtx; existing unrelated agent definitions should not be overwritten.

To refresh after adding new docs or workflows:

~~~bash
lyractx init --no-bench
~~~

Restart your client so it reloads generated instructions.

## Trust and privacy

Documents may contain conflicting instructions, old decisions, credentials, or untrusted text. Do not treat every document as an authorized instruction; apply the user's and platform's security rules. LyraCtx's inventory records filenames, not full document bodies. When an agent later loads content and sends it to an external provider, that content may leave the machine.

[Architecture →](architecture.md) · [Troubleshooting →](troubleshooting.md)