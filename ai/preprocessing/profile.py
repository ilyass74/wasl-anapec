"""Ne retenir du texte libre du CV que les compétences reconnues et affirmées."""

import re
import unicodedata
from functools import lru_cache


def folded(value):
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", value.casefold())
        if not unicodedata.combining(c)
    )


@lru_cache(maxsize=1)
def terms():
    from data.references.occupations import CATALOG

    return sorted(
        {s for _, _, raw in CATALOG for s in raw.split("|")}, key=len, reverse=True
    )


@lru_cache(maxsize=4096)
def skills_in(text):
    source = folded(text)
    found = []
    for skill in terms():
        pattern = r"(?<!\w)" + re.escape(folded(skill)) + r"(?!\w)"
        for match in re.finditer(pattern, source):
            prefix = source[max(0, match.start() - 48) : match.start()]
            if re.search(
                r"(?:sans|aucun[e]?|pas de|no|without|بدون|لا اتقن)\s+(?:\w+\s+){0,3}$",
                prefix,
            ):
                continue
            found.append(skill)
            break
    return tuple(found)


def experience_months(text):
    match = re.search(
        r"(\d{1,2})\s*(ans?|annees?|years?|سنوات|mois|months?|أشهر)", folded(text)
    )
    if not match:
        return None
    value = int(match.group(1))
    return (
        value if match.group(2) in {"mois", "month", "months", "أشهر"} else 12 * value
    )
