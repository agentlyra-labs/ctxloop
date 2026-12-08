# Chapter 2 · Your first real workflow

[← Quickstart](quickstart.md) · [Contents](README.md) · [Next: Concepts →](concepts.md)

Follow this journey on **your own repository**, using a real user request. Example task: *add an audio toggle to the settings page*.

## A. Understand before modifying

~~~bash
ctxloop doctor
ctxloop find "where does settings page render"
ctxloop outline src/path/to/relevant-file.tsx
~~~

The `outline` path above is a placeholder. Substitute the path located by `find`. If one small file answers the question, reading that file natively may be better than creating a large context pack.

For a broader task, ask Ctxloop to assemble context:

~~~bash
ctxloop pack "how does settings state flow across components?" --budget 1500
~~~

## B. Implement and test

Use your coding agent to make the change and run the relevant tests. Ctxloop supplies context; **the agent remains responsible for changes and correctness**. The generated `ctxloop-implementer` is instructed to test and then rebuild the graph after modifications.

~~~bash
ctxloop build
~~~

Run this if you changed code and want a fresh snapshot before further retrieval. The installer instructions request this automatically from agents, but an IDE may not always follow them.

## C. Assess whether you learned something reusable

A routine audio toggle may not qualify as reusable engineering knowledge. A cross-browser accessibility rule discovered and **validated by tests** might.

A generated implementer may submit the qualification assessment through `ctxloop_memory_record`. The local gate decides whether to create a memory *candidate*. It does not independently verify the claim.

~~~bash
ctxloop learning
~~~

No memory candidate for a routine task is a **reasonable outcome**, not an error.

## D. Inspect the activity

~~~bash
ctxloop report --live --open
~~~

The live report shows the available graph, retrieval and learning panels. For a terminal activity tail instead:

~~~bash
ctxloop logs --follow
~~~

The log watcher is optional and separate. A separate MCP process may handle requests; events do **not** automatically appear in the shell where you ran `ctxloop init`.

## E. Interpret what you saw

- `0 agent calls` means the dashboard has no recorded Ctxloop tool use by the agent, even if the agent wrote code.
- A negative estimated context reduction means Ctxloop's returned context exceeded the *simulated* baseline. That is useful evidence of overhead, **not** a measured increase in billed LLM tokens.
- `accepted` learning means *candidate recorded*, not *verified memory*.
- An unfamiliar or absent document in the Project Intelligence panel means the scanner did not classify it, not necessarily that it is irrelevant.

[What the metrics mean →](observability.md) · [Glossary →](glossary.md)