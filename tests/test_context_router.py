from types import SimpleNamespace
from ctxloop.context_router import route

def engine(tokens):
    return SimpleNamespace(base=SimpleNamespace(grep_read=lambda terms: (tokens, ["a.py"])),
                           ledger=SimpleNamespace(record=lambda **kw: None),
                           source="agent", session="test")

def test_routes():
    for strategy in ("native", "hybrid", "ctxloop"):
        result = route(engine(4000), "change feature", lambda _: {"choice": strategy})
        assert result["strategy"] == strategy
        assert result["pack_budget"] == {"native": 0, "hybrid": 1000, "ctxloop": 3000}[strategy]

def test_guard_and_abstention():
    assert route(engine(500), "edit", lambda _: {"choice": "ctxloop"})["strategy"] == "native"
    assert route(engine(4000), "edit", lambda _: {"choice": "ctxloop", "abstain": True})["strategy"] == "native"
    assert route(engine(4000), "edit", lambda _: {"choice": "ctxloop", "route": "review"})["strategy"] == "native"
