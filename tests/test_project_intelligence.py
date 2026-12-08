from ctxloop.project_intelligence import discover, write_index, agent_guidance

def test_project_inventory(tmp_path):
    for name in ("docs/architecture/ADR-001.md", "docs/requirements/REQ-001/PRD.md",
                 ".claude/rules/style.md", ".claude/skills/review/SKILL.md",
                 ".claude/agents/ctxloop-implementer.md"):
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("private document body")
    profile = discover(tmp_path)
    assert {x["category"] for x in profile["entries"]} == {"architecture", "requirements", "rules", "workflows"}
    assert "private document body" not in str(profile)
    assert "architecture: 1" in agent_guidance(profile)
    write_index(tmp_path, profile)
    assert (tmp_path / ".ctxloop/project-intelligence.json").is_file()

def test_empty_project(tmp_path):
    assert discover(tmp_path)["entries"] == []
