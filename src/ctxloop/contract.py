"""Versioned discovery for local CtxLoop integration."""

from ctxloop import __version__
from ctxloop.project import Project

REPORT_LIMIT = 4 * 1024 * 1024
GRAPH_LIMIT = 16 * 1024 * 1024
CONTRACT_VERSION = 1


def _artifact(project: Project, path, limit: int):
    if path.resolve() != path or not path.is_relative_to(project.root):
        return None
    try:
        info = path.stat()
        return info if path.is_file() and info.st_size <= limit else None
    except OSError:
        return None


def report_preview(project: Project) -> str | None:
    path = project.ctxloop_dir / "dashboard.html"
    if _artifact(project, path, REPORT_LIMIT) is None:
        return None
    with path.open("rb") as report:
        data = report.read(REPORT_LIMIT + 1)
    return data.decode("utf-8") if len(data) <= REPORT_LIMIT else None


def graph_snapshot(project: Project) -> dict:
    outcome = {"contractVersion": CONTRACT_VERSION, "graph": None, "report": None}
    graph_info = _artifact(project, project.graph_json, GRAPH_LIMIT)
    report_info = _artifact(project, project.ctxloop_dir / "dashboard.html", REPORT_LIMIT)
    if report_info:
        outcome["report"] = {
            "updatedAt": report_info.st_mtime_ns // 1_000_000,
            "stale": graph_info is not None and report_info.st_mtime_ns < graph_info.st_mtime_ns,
        }
    if not graph_info:
        return outcome
    import json
    from itertools import islice

    with project.graph_json.open("rb") as graph:
        data = graph.read(GRAPH_LIMIT + 1)
    if len(data) > GRAPH_LIMIT:
        raise ValueError("Graph exceeds the preview size limit.")
    document = json.loads(data)
    nodes = document["nodes"]
    edges = document.get("links", document.get("edges"))
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise ValueError("Invalid graph preview structure.")

    def label(value) -> str:
        return str(value)[:160]

    preview = [
        {"id": label(node["id"]), "label": label(node.get("label", node["id"]))}
        for node in nodes[:100]
    ]
    selected = {node["id"] for node in preview}
    links = (
        {"source": label(edge["source"]), "target": label(edge["target"])}
        for edge in edges
        if label(edge["source"]) in selected and label(edge["target"]) in selected
    )
    outcome["graph"] = {
        "nodeCount": len(nodes), "edgeCount": len(edges), "nodes": preview,
        "links": list(islice(links, 300)),
    }
    return outcome


def describe() -> dict:
    from ctxloop.mcp_server import TOOLS

    return {
        "name": "ctxloop",
        "contractVersion": CONTRACT_VERSION,
        "implementationVersion": __version__,
        "operations": {
            "index": {"transport": "cli", "command": ["build"], "jsonCommand": ["build", "--json"]},
            "indexStatus": {"transport": "cli", "command": ["status", "--json"]},
            "tokenAnalytics": {"transport": "cli", "command": ["stats", "--json"]},
            "evaluate": {"transport": "cli", "command": ["eval", "--json"]},
            "offlineReport": {"transport": "cli", "command": ["report"]},
            "graphSnapshot": {"transport": "cli", "command": ["snapshot"]},
            "reportPreview": {"transport": "cli", "command": ["snapshot", "--html"]},
            "dashboardSession": {"transport": "cli", "command": ["dashboard"], "lifecycle": "stdin-eof"},
            "executionEvidence": {"transport": "cli", "command": ["memory-evidence"], "input": "json-stdin"},
            "executionSuggestions": {"transport": "cli", "command": ["memory-suggestions"], "input": "json-stdin"},
            "migrate": {"transport": "cli", "command": ["migrate"]},
        },
        "mcp": {"command": ["serve"], "tools": TOOLS},
    }
