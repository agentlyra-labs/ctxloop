from ctxloop.dashboard import _memory_trace

def test_trace_private_and_escaped():
    rows = [{"kind": "memory", "source": "agent", "included": 1,
             "included_ids": ["<script>"], "retrieved_ids": ["m1"], "skill_ids": ["s1"]}]
    html = _memory_trace(rows, True)
    assert "&lt;script&gt;" in html
    assert "m1" in html and "s1" in html
    assert "m1" not in _memory_trace(rows, False)

def test_legacy_trace_is_explicit():
    assert "Historical aggregate only" in _memory_trace(
        [{"kind": "memory", "source": "cli", "included": 1}], True)
    assert "No memory retrieval" in _memory_trace([], True)
