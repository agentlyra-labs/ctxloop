"""Optional client for the standalone memory engine protocol v1."""
from __future__ import annotations

import json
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
