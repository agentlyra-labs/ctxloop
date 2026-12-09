# Examples and current reports

This directory no longer ships a frozen, outdated Flask dashboard export. A generated report should match the installed LyraCtx code and the repository you actually analyzed.

To create a current example locally:

~~~bash
cd path/to/an-example-repo
lyractx init
lyractx bench
lyractx report --open
~~~

To export a reviewed static report for a demo:

~~~bash
lyractx report --bundle path/to/export
~~~

**Review the bundle for sensitive paths, snippets and metadata before sharing.** The offline benchmark estimates retrieval context; it does not measure the coding agent's actual billed tokens. See [the handbook](../docs/README.md) and [metrics methodology](../docs/observability.md).