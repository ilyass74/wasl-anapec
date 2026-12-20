import unicodedata
from functools import lru_cache

from sklearn.feature_extraction.text import HashingVectorizer

from ai.embeddings.local import ENABLED, embed, version
from ai.preprocessing.profile import skills_in

VERSION = version()
WEIGHTS = {
    "Texte du profil": 30,
    "Compétences": 30,
    "Expérience": 15,
    "Formation": 10,
    "Localisation": 10,
    "Langues": 5,
}
ALIASES = {
    "gestion des stocks": "gestion de stock",
    "inventory management": "gestion de stock",
    "إدارة المخزون": "gestion de stock",
    "accounting": "comptabilité",
    "المحاسبة": "comptabilité",
    "excel avancé": "excel",
    "anglais": "english",
    "الإنجليزية": "english",
    "français": "french",
    "الفرنسية": "french",
}


def norm(value):
    value = " ".join(value.casefold().split())
    value = ALIASES.get(value, value)
    return "".join(
        c for c in unicodedata.normalize("NFKD", value) if not unicodedata.combining(c)
    )


encoder = HashingVectorizer(
    analyzer="char_wb", ngram_range=(3, 5), n_features=32768, alternate_sign=False
)


@lru_cache(maxsize=4096)
def vector(text):
    return encoder.transform([norm(text)])


def similarity(left, right):
    if ENABLED:
        return max(0, min(1, float(embed(left) @ embed(right))))
    return min(1, float(vector(left).multiply(vector(right)).sum()))


def profile_text(row):
    return " ".join([row.title, *row.skills, *skills_in(row.description)]).strip()


def job_text(row):
    return " ".join([row.title, row.description, *row.skills]).strip()


def score(person, job, weights=WEIGHTS, config_id=1):
    skills = {norm(s) for s in person.skills}
    present = [s for s in job.skills if norm(s) in skills]
    missing = [s for s in job.skills if norm(s) not in skills]

    def ratio(actual, required):
        if not required or actual is None:
            return None
        return min(1, actual / required)

    left, right = profile_text(person), job_text(job)
    components = {
        "Texte du profil": similarity(left, right) if left and right else None,
        "Compétences": (
            len(present) / len(job.skills) if job.skills and person.skills else None
        ),
        "Expérience": ratio(person.experience, job.experience),
        "Formation": ratio(person.education, job.education),
        "Localisation": (
            float(norm(person.city) == norm(job.city))
            if person.city and job.city
            else None
        ),
        "Langues": (
            len({norm(x) for x in person.languages} & {norm(x) for x in job.languages})
            / len({norm(x) for x in job.languages})
            if person.languages and job.languages
            else None
        ),
    }
    available = sum(weights[k] for k, v in components.items() if v is not None)
    total = (
        round(
            100
            * sum(weights[k] * v for k, v in components.items() if v is not None)
            / available
        )
        if available
        else None
    )
    return dict(
        preferred_present=[
            s
            for s in (getattr(job, "preferred_skills", None) or [])
            if norm(s) in skills
        ],
        score=total,
        coverage=available,
        components={
            k: round(100 * v, 2) if v is not None else None
            for k, v in components.items()
        },
        weights=weights,
        present=present,
        missing=missing,
        model=VERSION,
        configuration=config_id,
        experience=[person.experience, job.experience],
        education=[person.education, job.education],
        cities=[person.city, job.city],
        languages=[person.languages, job.languages],
        summary=(
            "Compétences communes au profil et à l’offre : "
            f"{len(present)} sur {len(job.skills)}."
            if job.skills
            else "Aucune compétence précisée dans l’offre."
        ),
    )
