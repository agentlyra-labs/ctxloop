"""Opt-in context routing; separate from model-tier routing."""
import json
import time
from ctxloop.baseline import query_terms
from ctxloop.tokens import count_tokens

QUESTIONS = {"strategy": {"type": "choice", "instructions": "Choose repository discovery strategy, preserving correctness and minimizing context.",
    "criteria": {"native": "localized change, known file, simple UI or configuration edit",
                 "hybrid": "uncertain location, targeted symbols plus native search",
                 "ctxloop": "cross-file dependencies, impact analysis, unfamiliar architecture or reusable patterns"}}}
_agent = None

def predict(state):
    global _agent
    if _agent is None:
        import laya
        _agent = laya.Agent("convaiinnovations/laya")
    return _agent.predict(state, QUESTIONS)["answers"]["strategy"]

def route(engine, task, predictor=None):
    start = time.monotonic()
    baseline, files = engine.base.grep_read(query_terms(task))
    budget = min(4000, int(baseline * .75))
    state = json.dumps({"task": task[:2000], "estimated_native_tokens": baseline,
                        "matching_files": len(files)})
    proposed = None
    reason = "model_unavailable"
    try:
        answer = (predictor or predict)(state)
        proposed = answer.get("choice")
        if answer.get("abstain") or answer.get("route") == "review":
            reason = "model_abstained"
        elif proposed in QUESTIONS["strategy"]["criteria"]:
            reason = "model_choice"
        else:
            reason = "invalid_choice"
    except Exception:
        pass
    selected = proposed if reason == "model_choice" else "native"
    if budget < 600:
        selected, reason = "native", "insufficient_budget"
    if selected == "hybrid":
        budget = min(budget, 1000)
    # Advice only: the caller may request a pack after receiving this decision.
    result = {"strategy": selected, "proposed": proposed, "reason": reason,
              "native_estimate": baseline, "pack_budget": budget if selected != "native" else 0,
              "backend": "laya-classic", "latency_ms": round((time.monotonic()-start)*1000)}
    result["advice"] = ("Use native search and targeted reads." if selected == "native" else
                        "Request ctxloop_pack with pack_budget; use native tools if context is insufficient.")
    engine.ledger.record(kind="context_route", source=engine.source, session=engine.session, **result)
    return result
