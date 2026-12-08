from ctxloop.activity import emit, recent, follow

def test_activity(tmp_path):
    assert recent(tmp_path) == []
    emit(tmp_path, "learning", "qualification", "rejected", "duplicate")
    emit(tmp_path, "memory", "search", "completed", "private text")
    rows = recent(tmp_path)
    assert rows[0]["reason"] == "duplicate"
    assert "reason" not in rows[1]
    assert recent(tmp_path, 1) == rows[-1:]
    stream = follow(tmp_path, 1)
    try:
        assert next(stream) == rows[-1]
        emit(tmp_path, "graph", "build", "completed")
        assert next(stream)["category"] == "graph"
    finally:
        stream.close()
