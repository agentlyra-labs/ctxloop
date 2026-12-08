"""Optional client for the standalone memory engine protocol v1."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any


class MemoryUnavailable(RuntimeError):
    """The local engine could not be reached."""


class MemoryRequestError(RuntimeError):
    """The engine rejected a request."""


class MemoryClient:
    def __init__(self, root: str | Path, executable: str = "memory-engine",
                 timeout: float = 10.0):
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir():
            raise ValueError("Project root must be a directory")
        if timeout <= 0:
            raise ValueError("Timeout must be positive")
        self.executable = executable
        self.timeout = timeout

    def request(self, operation: str, **params: Any) -> Any:
        command = shutil.which(self.executable)
        if self.executable == "memory-engine":
            local = self.root / ".ctxloop" / "memory-runtime" / "node_modules" / ".bin" / ("memory-engine.cmd" if os.name == "nt" else "memory-engine")
            if local.is_file():
                command = str(local)
        if command is None:
            raise MemoryUnavailable("Standalone memory-engine executable not installed")
        payload = json.dumps({"version": 1, "operation": operation, "params": params},
                             ensure_ascii=False, allow_nan=False).encode("utf-8")
        if len(payload) > 65536:
            raise ValueError("Memory request exceeds protocol size limit")
        try:
            result = subprocess.run([command], input=payload, capture_output=True,
                                    cwd=self.root, timeout=self.timeout, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise MemoryUnavailable("Local memory engine unavailable") from exc
        try:
            response = json.loads(result.stdout)
        except (ValueError, UnicodeError) as exc:
            raise MemoryUnavailable("Invalid memory engine response") from exc
        if not isinstance(response, dict) or response.get("version") != 1:
            raise MemoryUnavailable("Unsupported memory protocol")
        if response.get("ok") is False:
            raise MemoryRequestError(str(response.get("error", "Request rejected")))
        if result.returncode != 0 or response.get("ok") is not True or "result" not in response:
            raise MemoryUnavailable("Memory engine execution failed")
        return response["result"]

    def retrieve(self, query: str, context: str, adapter: str = "coding") -> list:
        result = self.request("retrieve", query=query, context=context, adapter=adapter)
        if not isinstance(result, list):
            raise MemoryUnavailable("Invalid retrieval response")
        return result

    def retrieve_optional(self, query: str, context: str, adapter: str = "coding") -> list:
        """Fail open only for unavailable engines; rejected requests remain visible."""
        try:
            return self.retrieve(query, context, adapter)
        except MemoryUnavailable:
            return []


MEMORY_PACKAGE = "https://github.com/naubadnithinkumar/memory-engine/archive/e4bf0a7ad1600498eb5687d9b4e8faece918b605.tar.gz"


def initialize_memory(project) -> str:
    """Initialize project memory without replacing existing configuration or data."""
    path = project.ctxloop_dir / "config.json"
    project.write_default_config()
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict):
        raise ValueError("Invalid project configuration")
    memory = cfg.get("memory", {})
    if not isinstance(memory, dict):
        raise ValueError("Invalid memory configuration")
    if memory.get("enabled") is False:
        return "Memory disabled by existing project configuration"
    client = MemoryClient(project.root)
    try:
        client.request("assessments", limit=1)
    except (MemoryUnavailable, MemoryRequestError):
        npm = shutil.which("npm")
        if not npm:
            raise MemoryUnavailable("Memory setup requires Node.js 22.13+ and npm")
        prefix = project.ctxloop_dir / "memory-runtime"
        prefix.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.run([npm, "install", "--prefix", str(prefix), "--no-audit",
                            "--no-fund", "--ignore-scripts", MEMORY_PACKAGE],
                           cwd=project.root, check=True, timeout=180)
        except (OSError, subprocess.SubprocessError) as exc:
            raise MemoryUnavailable("Memory dependency installation failed") from exc
        client.request("assessments", limit=1)
    cfg["memory"] = {"enabled": True, "context": "project", "skills": True, **memory}
    path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return "Memory Engine initialized (local project storage)"
