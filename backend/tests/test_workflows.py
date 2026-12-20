from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from backend.app.database import (
    Application,
    Job,
    Session,
    User,
    engine,
)
from backend.app.main import app
from pipelines.seed import seed


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    engine.dispose()


def sign(c, role):
    assert (
        c.post(
            "/api/v1/auth/login",
            json={"email": role + "@demo.local", "password": "Atelier-Driss-26"},
        ).status_code
        == 200
    )


def call(c, method, path, data=None, code=200):
    res = c.request(method, "/api/v1" + path, json=data)
    assert res.status_code == code, res.text
    return res.json()


def test_hiring_workflow(client):
    c = client
    sign(c, "employer")
    spec = dict(
        title="Analyste des flux",
        city="Rabat",
        description="Suivre les flux et les extractions SQL de l’équipe.",
        skills=["SQL", "Excel"],
        experience=12,
        education=3,
        languages=["Français"],
    )
    job = call(c, "POST", "/jobs", spec)["id"]
    who = call(
        c,
        "POST",
        "/auth/register",
        dict(
            name="Profil essai", email="essai@example.test", password="Essai-local-2026"
        ),
    )
    person = who["candidate_id"]
    pair = dict(job_id=job, candidate_id=person)
    a = call(c, "POST", "/matching/compute", pair)
    assert a["score"] is None
    profile = dict(spec, skills=["Word"])
    call(c, "PUT", f"/candidates/{person}", profile)
    before = call(c, "POST", "/matching/compute", pair)
    call(c, "PUT", f"/candidates/{person}", spec)
    after = call(c, "POST", "/matching/compute", pair)
    assert after["score"] > before["score"] and after["present"] == spec["skills"]
    assert (
        call(c, "GET", f"/matching/{before['id']}/explanation")["score"]
        == before["score"]
    )
    assert (
        call(c, "GET", f"/candidates/{person}/recommendations")["items"][0]["id"] == job
    )
    app_id = call(c, "POST", f"/jobs/{job}/apply")["id"]
    call(c, "POST", f"/jobs/{job}/apply", code=409)
    assert call(c, "POST", f"/jobs/{job}/save")["saved"]
    call(c, "GET", "/candidates/1", code=403)
    call(c, "GET", "/admin/config", code=403)
    call(c, "GET", f"/jobs/{job}/candidates", code=403)
    sign(c, "employer")
    assert call(c, "GET", f"/jobs/{job}/candidates")["items"][0]["id"] == person
    call(c, "PATCH", f"/applications/{app_id}", {"status": "Entretien prévu"})
    call(c, "GET", "/jobs/2/candidates", code=403)
    call(c, "GET", "/candidates/1", code=403)
    sign(c, "advisor")
    assert call(c, "GET", f"/applications/{app_id}")["status"] == "Entretien prévu"
    assert call(c, "GET", f"/matching/{after['id']}/explanation")["missing"] == []
    call(c, "POST", f"/matching/{after['id']}/feedback", {"decision": "À proposer"})
    assert "À proposer" in call(c, "GET", "/audit")[0]["action"]


def test_admin(client):
    sign(client, "admin")
    cfg = call(client, "GET", "/admin/config")
    call(client, "POST", "/admin/config", {"weights": {}}, 422)
    new = call(client, "POST", "/admin/config", {"weights": cfg["weights"]})
    assert new["id"] > cfg["id"]


def test_seed_and_integrity(client):
    with Session() as db:
        count = db.scalar(select(func.count(User.id)))
        seed(db)
        assert count == db.scalar(select(func.count(User.id)))
        assert db.scalar(select(func.count(Job.id))) >= 32
        assert len(set(db.scalars(select(Application.status)))) == 5
    sign(client, "advisor")
    a = call(client, "GET", "/applications?limit=2")
    b = call(client, "GET", "/applications?limit=2&offset=2")
    assert a["items"][0]["id"] != b["items"][0]["id"]
    assert all(
        x["status"] == "À examiner"
        for x in call(client, "GET", "/applications?status=À%20examiner")["items"]
    )


def test_auth_upload(client):
    sign(client, "candidate")
    assert (
        client.post(
            "/api/v1/cv/extract", files={"file": ("bad.pdf", b"abc")}
        ).status_code
        == 422
    )
    call(client, "POST", "/auth/logout")
    call(client, "GET", "/applications", code=401)


def test_import_replay(client):
    from backend.app.catalog import CandidateSkill
    from backend.app.database import Imported
    from pipelines.ingest import ingest

    fixture = Path("data/synthetic/import-example.json")
    assert ingest(fixture) == ingest(fixture) == 1
    with Session() as db:
        source = db.get(Imported, "atelier-001")
        assert (
            len(
                list(
                    db.scalars(
                        select(CandidateSkill.skill_id).where(
                            CandidateSkill.candidate_id == source.candidate_id
                        )
                    )
                )
            )
            == 2
        )


def test_account_scope(client):
    sign(client, "admin")
    new = call(
        client,
        "POST",
        "/admin/users",
        dict(
            name="Compte entreprise",
            email="second@example.test",
            password="Diffusion-locale-26",
            role="employer",
            company_id=2,
        ),
    )
    call(
        client,
        "POST",
        "/auth/login",
        {"email": "second@example.test", "password": "Diffusion-locale-26"},
    )
    assert all(job["company_id"] == 2 for job in call(client, "GET", "/jobs")["items"])
    call(client, "GET", "/jobs/1/candidates", code=403)
    call(client, "GET", "/admin/users", code=403)
    sign(client, "admin")
    changed = call(
        client, "PATCH", f"/admin/users/{new['id']}/role", {"role": "advisor"}
    )
    assert changed["company_id"] is None


def test_filtered_export_and_existing_application(client):
    import csv
    import io

    sign(client, "employer")
    criteria = {"status": "À examiner", "limit": 100}
    registry = client.get("/api/v1/applications", params=criteria).json()
    assert registry["items"]
    criteria["city"] = registry["items"][0]["city"]
    expected = client.get("/api/v1/applications", params=criteria).json()
    response = client.get("/api/v1/report.csv", params=criteria)
    entries = list(
        csv.reader(io.StringIO(response.content.decode("utf-8-sig")), delimiter=";")
    )
    assert [int(r[0]) for r in entries[1:]] == [r["id"] for r in expected["items"]]
    sign(client, "candidate")
    application = call(client, "GET", "/applications")["items"][0]
    offer = call(client, "GET", f"/jobs/{application['job_id']}")
    assert offer["application_id"] == application["id"]
    call(client, "GET", "/report.csv", code=403)


def test_scheduled_interview_and_scope(client):
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    sign(client, "employer")
    row = call(client, "GET", "/applications?status=À%20examiner")["items"][0]
    path = f"/applications/{row['id']}"
    date = (datetime.now(ZoneInfo("Africa/Casablanca")) + timedelta(days=4)).replace(
        hour=11, minute=0, second=0, microsecond=0, tzinfo=None
    )
    changes = dict(
        expected_updated=row["updated"],
        status="Entretien prévu",
        appointment=date.isoformat(),
        location="Agence, salle 2",
    )
    call(client, "PATCH", path, {**changes, "location": ""}, 422)
    call(client, "PATCH", path, {**changes, "appointment": "2001-01-01T11:00"}, 422)
    result = call(client, "PATCH", path, changes)
    assert result["location"] == changes["location"] and result["appointment"]
    assert result["history"][1]["status"] == "À examiner"
    call(client, "PATCH", path, changes, 409)
    assert any(
        x["id"] == row["id"]
        for x in call(client, "GET", "/analytics/overview")["upcoming"]
    )
    sign(client, "candidate")
    call(client, "PATCH", path, changes, 403)
    sign(client, "advisor")
    item = call(client, "GET", path)
    assert item["appointment"] == result["appointment"]
    changed = call(
        client, "PATCH", path, dict(status="En étude", expected_updated=item["updated"])
    )
    assert not changed["appointment"] and not changed["location"]
    assert len(changed["history"]) == 3
    assert all(
        x["id"] != row["id"]
        for x in call(client, "GET", "/analytics/overview")["upcoming"]
    )


def test_per_vacancy_counts_and_export(client):
    import csv
    import io

    sign(client, "employer")
    jobs = call(client, "GET", "/jobs")["items"]
    job = next(j for j in jobs if j["applications"])
    q = f"?job_id={job['id']}"
    data = call(client, "GET", "/applications" + q)
    assert all(a["job_id"] == job["id"] for a in data["items"])
    assert sum(data["counts"].values()) == data["total"] == job["applications"]
    exported = client.get("/api/v1/report.csv" + q)
    records = list(
        csv.DictReader(io.StringIO(exported.content.decode("utf-8-sig")), delimiter=";")
    )
    assert len(records) == data["total"]
    assert all(r["Poste"] == job["title"] for r in records)
    assert not call(client, "GET", "/applications?job_id=2")["items"]


def test_employer_records_and_shortlist(client):
    sign(client, "employer")
    who = call(client, "GET", "/auth/me")
    company = f"/companies/{who['company_id']}"
    detail = call(client, "GET", company)
    values = {"city": "Safi", "sector": "Industrie", "activity": "Maintenance"}
    call(client, "PUT", company, values)
    assert call(client, "GET", company)["activity"] == values["activity"]
    call(client, "PUT", company, detail)
    call(client, "GET", "/companies/9999", code=403)
    call(client, "PUT", "/companies/9999", values, 403)
    jobs = call(client, "GET", "/jobs?status=Ouverte")["items"]
    job = f"/jobs/{jobs[0]['id']}"
    base = job + "/shortlist"
    for _ in range(2):
        assert call(client, "PUT", base + "/2")["selected"]
    ids = [row["id"] for row in call(client, "GET", base)]
    assert ids.count(2) == 1
    for _ in range(2):
        assert not call(client, "DELETE", base + "/2")["selected"]
    call(client, "PUT", base + "/99999", code=404)
    compare = job + "/comparison?first=1&second="
    assert [r["id"] for r in call(client, "GET", compare + "2")] == [1, 2]
    call(client, "GET", compare + "1", code=422)
    assert isinstance(call(client, "GET", "/decisions"), list)
    call(client, "GET", "/admin/operations", code=403)
    assert call(client, "GET", "/analytics/overview")["jobs"] > 0
    sign(client, "advisor")
    call(client, "DELETE", base + "/2", code=403)
    assert call(client, "GET", base) == []


def test_candidate_career_and_saved_jobs(client):
    sign(client, "candidate")
    me = call(client, "GET", "/auth/me")
    profile = f"/candidates/{me['candidate_id']}"
    assert call(client, "GET", profile)["id"] == me["candidate_id"]
    career = profile + "/career"
    item = dict(
        kind="Diplôme",
        title="Gestion",
        organization="OFPPT",
        started="2020-09-01",
        ended="2022-06-30",
    )
    call(client, "POST", career, dict(item, ended="2018-01-01"), 422)
    saved = call(client, "POST", career, item)
    assert saved in call(client, "GET", career)
    assert isinstance(call(client, "GET", profile + "/notifications"), list)
    call(client, "GET", "/candidates/99999/notifications", code=403)
    call(client, "GET", "/candidates/99999/career", code=404)
    refs = call(client, "GET", "/references")
    assert "SQL" in refs["skills"]
    job = call(client, "GET", "/jobs?limit=1")["items"][0]
    path = f"/jobs/{job['id']}"
    initial = call(client, "GET", path)["saved"]
    assert call(client, "POST", path + "/save")["saved"] != initial
    ids = [j["id"] for j in call(client, "GET", "/jobs?saved=true")["items"]]
    assert (job["id"] in ids) != initial
    assert call(client, "POST", path + "/save")["saved"] == initial
    call(client, "GET", path + "/shortlist", code=403)
    call(client, "GET", "/companies/1", code=403)
    call(client, "GET", "/candidates", code=403)
    call(client, "GET", "/decisions", code=403)


def test_maintenance_audit_and_recovery(client, monkeypatch):
    from pipelines import maintenance

    sign(client, "admin")
    report = maintenance.run()
    assert report["examines"] >= 122
    assert report["vecteurs_actualises"] == 0

    def abort(db):
        raise RuntimeError("interruption de test")

    monkeypatch.setattr(maintenance, "refresh", abort)
    with pytest.raises(RuntimeError):
        maintenance.run()
    runs = call(client, "GET", "/admin/operations")["runs"]
    assert runs[0]["state"] == "Échec"
    assert runs[0]["report"] == {"erreur": "RuntimeError"}
    assert runs[1]["state"] == "Terminée"
    assert runs[1]["report"] == report
    assert call(client, "GET", "/health")["database"] == "disponible"


def test_filters_and_vacancy_deadlines(client):
    sign(client, "advisor")
    refs = call(client, "GET", "/references")
    filters = "?city=Rabat&region=" + refs["regions"]["Rabat"] + "&q=a"
    for path in ("/jobs", "/candidates", "/applications"):
        rows = call(client, "GET", path + filters)["items"]
        assert all(row["city"] == "Rabat" for row in rows)
        call(client, "GET", path + "?limit=101", code=422)
    call(client, "GET", "/applications/9999999", code=404)
    call(client, "PATCH", "/applications/9999999", {"status": "Retenue"}, 404)
    sign(client, "employer")
    spec = dict(
        title="Gestionnaire de parc",
        city="Safi",
        description="Suivi des mouvements du parc de véhicules.",
        skills=["Excel"],
        experience=24,
        education=2,
        languages=["Français"],
    )
    call(client, "POST", "/jobs", dict(spec, deadline="2000-01-01"), 422)
    job = call(client, "POST", "/jobs", spec)
    path = f"/jobs/{job['id']}"
    closed = call(client, "PUT", path, dict(spec, status="Clôturée"))
    assert closed["status"] == "Clôturée"
    sign(client, "candidate")
    call(client, "POST", path + "/apply", code=409)
    call(client, "PUT", path, spec, 403)
    call(client, "GET", "/jobs/9999999", code=404)
