"""Paired, offline analysis of externally executed memory ablation trials."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import mean

ARMS = ("baseline", "graph", "memory", "combined")
METRICS = ("input_tokens", "output_tokens", "latency_ms", "cost_usd")

def evaluate(rows):
    groups = {}
    for row in rows:
        key = tuple(row[k] for k in ("task", "repeat", "model", "revision"))
        arm = row["arm"]
        if arm not in ARMS or type(row["passed"]) is not bool:
            raise ValueError("Invalid arm or pass result")
        for metric in METRICS:
            value = row[metric]
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError("Invalid metric: " + metric)
        group = groups.setdefault(key, {})
        if arm in group:
            raise ValueError("Duplicate trial arm")
        group[arm] = row
    if not groups or any(set(g) != set(ARMS) for g in groups.values()):
        raise ValueError("Every trial must contain all four matched arms")
    report = {}
    for arm in ARMS:
        trials = [g[arm] for g in groups.values()]
        report[arm] = {
            "trials": len(trials),
            "pass_rate": mean(r["passed"] for r in trials),
            **{k: mean(r[k] for r in trials) for k in METRICS},
            "wins_vs_baseline": sum(g[arm]["passed"] and not g["baseline"]["passed"] for g in groups.values()),
            "losses_vs_baseline": sum(not g[arm]["passed"] and g["baseline"]["passed"] for g in groups.values()),
        }
    return {"matched_trials": len(groups), "arms": report,
            "note": "Descriptive paired results; not proof of statistical significance or causal savings."}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, help="JSONL trial results")
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.results.read_text(encoding="utf-8").splitlines() if line.strip()]
    print(json.dumps(evaluate(rows), indent=2))

if __name__ == "__main__":
    main()
