import csv
from unittest.mock import MagicMock, patch

import pytest
import yaml
from fastapi.testclient import TestClient

from ai.train import examples, validate
from backend.app import orientation
from backend.app.main import app
from performance.check_results import check


def test_api_before_training():
    client = TestClient(app)
    assert client.get("/").status_code == 200
    with patch.object(orientation, "get_model") as load:
        model = MagicMock()
        model[0].vocabulary_ = {"sql": 1}
        model.predict.return_value = ["Ingénieur data"]
        load.return_value = model, "test"
        assert client.get("/health").json() == {"status": "UP", "sha256": "test"}
        result = client.post("/predict", json={"skills": [" SQL "]})
        assert result.json() == {"prediction": "Ingénieur data"}
        model.predict.assert_called_once_with([{"sql": 1}])
        for body in ({}, {"skills": []}, {"skills": [" "]}, {"skills": ["unknown"]}):
            assert client.post("/predict", json=body).status_code == 422
        metrics = client.get("/metrics")
        assert metrics.status_code == 200
        assert "wasl_predictions_total{" in metrics.text
        assert 'handler="/predict"' in metrics.text


def test_model_absent_or_tampered(tmp_path, monkeypatch):
    monkeypatch.setattr(orientation, "ROOT", tmp_path)
    orientation.get_model.cache_clear()
    client = TestClient(app)
    assert client.get("/health").status_code == 503
    (tmp_path / "model.joblib").write_bytes(b"wrong")
    (tmp_path / "model.sha256").write_text("bad")
    assert client.post("/predict", json={"skills": ["SQL"]}).status_code == 503


def test_f1_gate_and_sample_uniqueness():
    rows, labels = examples()
    assert len({tuple(sorted(row)) for row in rows}) == len(labels)
    validate(0.90)
    for score in (0.899, float("nan")):
        with pytest.raises(ValueError):
            validate(score)
    with pytest.raises(ValueError):
        validate(1, threshold=1.01)


@pytest.mark.parametrize(
    "errors,p95,count,passes",
    [
        (2, 500, 200, True),
        (3, 500, 200, False),
        (0, 501, 200, False),
        (0, 50, 199, False),
        (0, 0, 0, False),
    ],
)
def test_jmeter_gate(tmp_path, errors, p95, count, passes):
    path = tmp_path / "test.jtl"
    with path.open("w", newline="", encoding="utf8") as out:
        writer = csv.writer(out)
        writer.writerow(["label", "responseCode", "success", "elapsed"])
        for i in range(count):
            writer.writerow(["Orientation", 200, i >= errors, p95 if i >= 189 else 5])
    if passes:
        assert check(path) == (0.01, 500)
    else:
        with pytest.raises(ValueError):
            check(path)


def test_dependency_chain():
    with open(".github/workflows/ci-cd.yml", encoding="utf8") as stream:
        jobs = yaml.safe_load(stream)["jobs"]
    assert jobs["sonarqube"]["needs"] == ["quality", "tests"]
    assert jobs["training"]["needs"] == "sonarqube"
    assert jobs["performance"]["needs"] == "training"
    assert jobs["deploy"]["needs"] == "performance"
    assert "refs/heads/main" in jobs["deploy"]["if"]
    for job in jobs.values():
        assert not job.get("continue-on-error")
        assert not any(step.get("continue-on-error") for step in job["steps"])


def test_quality_gate_policy():
    from scripts.check_sonar import validate as check_policy

    conditions = [
        {"metric": "new_coverage", "op": "LT", "error": "80"},
        {"metric": "new_duplicated_lines_density", "op": "GT", "error": "3"},
        {"metric": "new_vulnerabilities", "op": "GT", "error": "0"},
        {"metric": "new_bugs", "op": "GT", "error": "0"},
    ]
    check_policy(conditions)
    for i, weak in enumerate(("79", "4", "1", "1")):
        altered = conditions.copy()
        altered[i] = dict(conditions[i], error=weak)
        with pytest.raises(ValueError):
            check_policy(altered)
    with pytest.raises(ValueError):
        check_policy(conditions[1:])
    check_policy(
        conditions[:2] + [{"metric": "new_violations", "op": "GT", "error": "0"}]
    )


def test_sonar_full_scan_rejects_missing_and_failing_measures():
    from scripts.check_sonar import check_measures

    rows = [
        {"metric": "coverage", "value": "80"},
        {"metric": "duplicated_lines_density", "value": "3"},
        {"metric": "bugs", "value": "0"},
        {"metric": "vulnerabilities", "value": "0"},
    ]
    check_measures(rows)
    for i, value in enumerate(("79.9", "3.01", "1", "1")):
        with pytest.raises(ValueError):
            check_measures(rows[:i] + rows[i + 1 :])
        with pytest.raises(ValueError):
            check_measures(rows[:i] + [dict(rows[i], value=value)] + rows[i + 1 :])
