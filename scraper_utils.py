"""
BeautifulSoup HTML extraction helper for SkillBridge.
Supports extracting skill keywords from pasted or structured job-description HTML snippets
without external network dependencies when running offline.
"""

from bs4 import BeautifulSoup
from gap_engine import SKILL_ALIASES, SKILL_CATALOG, normalize_skill_name


KNOWN_SKILL_TERMS = sorted(
    set(list(SKILL_ALIASES.keys()) + [k.lower() for k in SKILL_CATALOG.keys()]),
    key=len,
    reverse=True,
)


def extract_skills_from_jd_html(html_or_text: str) -> list[str]:
    """
    Parse HTML or plain-text job description snippets using BeautifulSoup
    and extract normalized industry skill tokens.
    """
    if not html_or_text or not html_or_text.strip():
        return []

    soup = BeautifulSoup(html_or_text, "html.parser")
    plain_text = soup.get_text(separator=" ").lower()

    found: list[str] = []
    seen: set[str] = set()
    for term in KNOWN_SKILL_TERMS:
        if term in plain_text:
            norm = normalize_skill_name(term)
            key = norm.lower()
            if key not in seen:
                seen.add(key)
                found.append(norm)
    return found
