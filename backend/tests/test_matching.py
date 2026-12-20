from types import SimpleNamespace

from ai.matching.engine import score
from ai.preprocessing.profile import experience_months, skills_in


def row(**updates):
    d = {
        "title": "Gestionnaire de stock",
        "description": "",
        "skills": ["Inventaire", "Gestion de stock"],
        "city": "Rabat",
        "experience": 12,
        "education": 2,
        "languages": ["Français"],
    }
    return SimpleNamespace(**(d | updates))


def test_multilingual_alias_and_evidence():
    result = score(
        row(skills=["إدارة المخزون"], experience=None),
        row(skills=["inventory management"]),
    )
    assert result["components"]["Compétences"] == 100
    assert result["components"]["Expérience"] is None
    assert result["coverage"] == 85


def test_cv_extraction_and_identity_exclusion():
    assert "Python" not in skills_in("Je travaille sans Python.")
    assert "SQL" in skills_in("Utilisation de SQL pour le reporting.")
    assert experience_months("3 ans de pratique") == 36
    both = dict(skills=["SQL"])
    a = score(row(description="Salma, 32 ans, SQL", **both), row())
    b = score(row(description="Anas, 49 ans, SQL", **both), row())
    assert a == b


def test_unknown_all_components():
    result = score(
        row(
            title="",
            description="",
            skills=[],
            city="",
            experience=None,
            education=None,
            languages=[],
        ),
        row(),
    )
    assert result["score"] is None and result["coverage"] == 0
