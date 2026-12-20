from scripts.pipeline import JOBS, plan


def test_change_selection():
    assert plan(["frontend/style.css"]) == ["browser", "delivery"]
    assert plan(["ai/matching/engine.py"]) == list(JOBS)
    assert plan(["docs/API.md"]) == []
    assert plan(["tests/load/atelier.jmx"]) == ["load"]
    assert plan(["frontend/app.js", "backend/app/main.py"]) == list(JOBS)
