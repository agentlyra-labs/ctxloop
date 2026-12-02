import pytest
from graphsnip.memory_eval import ARMS, evaluate

def trials():
    return [dict(task="pagination", repeat=0, model="fixed", revision="abc",
                 arm=arm, passed=arm in ("memory","combined"),
                 input_tokens=100, output_tokens=20, latency_ms=10, cost_usd=0.01)
            for arm in ARMS]

def test_paired_report():
    report = evaluate(trials())
    assert report["matched_trials"] == 1
    assert report["arms"]["combined"]["wins_vs_baseline"] == 1
    assert report["arms"]["baseline"]["pass_rate"] == 0

def test_reject_incomplete_duplicate_and_invalid():
    rows = trials()
    for bad in (rows[:-1], rows + rows[:1], [dict(r, cost_usd=float("nan")) for r in rows]):
        with pytest.raises(ValueError):
            evaluate(bad)
