"""Local activity metadata only; never store tool arguments or outputs."""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from collections import deque

def emit(root, category, action, status, reason=None):
    try:
        path = Path(root) / "activity.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        row = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "category": category, "action": action, "status": status}
        if reason in {"eligible", "duplicate", "unsafe_content", "missing_evidence", "insufficient_reusable_learning"}:
            row["reason"] = reason
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.write(fd, (json.dumps(row) + "\n").encode())
        finally:
            os.close(fd)
    except OSError:
        pass

def recent(root, limit=50):
    rows = deque(maxlen=max(1, min(limit, 1000)))
    try:
        with (Path(root) / "activity.jsonl").open(encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                    if isinstance(row, dict):
                        rows.append(row)
                except ValueError:
                    pass
    except OSError:
        pass
    return list(rows)

def follow(root, limit=50):
    path = Path(root) / "activity.jsonl"
    while not path.exists():
        time.sleep(.5)
    with path.open(encoding="utf-8") as f:
        lines = deque(f, maxlen=max(1, min(limit, 1000)))
        while True:
            for line in lines:
                try:
                    row = json.loads(line)
                    if isinstance(row, dict):
                        yield row
                except ValueError:
                    pass
            lines = []
            pos = f.tell()
            line = f.readline()
            if line.endswith("\n"):
                lines = [line]
            else:
                f.seek(pos)
                time.sleep(.5)
