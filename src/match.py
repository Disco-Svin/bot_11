from __future__ import annotations

import re
from html import unescape

from . import config

TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")


def strip_html(text: str) -> str:
    text = unescape(TAG_RE.sub(" ", text or ""))
    return SPACE_RE.sub(" ", text).strip()


def _blob(vacancy: dict) -> str:
    parts = [
        vacancy.get("name", ""),
        vacancy.get("employer", {}).get("name", ""),
        vacancy.get("snippet", {}).get("requirement", ""),
        vacancy.get("snippet", {}).get("responsibility", ""),
        vacancy.get("description", ""),
        " ".join(skill.get("name", "") for skill in vacancy.get("key_skills", [])),
    ]
    return strip_html(" ".join(parts)).lower()


def is_ukraine(vacancy: dict) -> bool:
    area = vacancy.get("area") or {}
    area_id = str(area.get("id") or "")
    area_name = (area.get("name") or "").lower()
    if area_id == "5" or area_name in {"украина", "україна", "ukraine"}:
        return True

    employer = (vacancy.get("employer") or {}).get("name") or ""
    address = vacancy.get("address") or {}
    city = (address.get("city") or "").lower()
    raw = " ".join(
        [
            employer.lower(),
            area_name,
            city,
            (vacancy.get("name") or "").lower(),
        ]
    )
    return any(hint in raw for hint in config.UKRAINE_HINTS)


def _is_remote(vacancy: dict) -> bool:
    formats = [
        item.get("id") or item.get("name") or ""
        for item in (vacancy.get("work_format") or [])
    ]
    formats_l = " ".join(str(x).lower() for x in formats)
    schedule = ((vacancy.get("schedule") or {}).get("id") or "").lower()
    name = (vacancy.get("name") or "").lower()
    return (
        "remote" in formats_l
        or "удал" in formats_l
        or schedule == "remote"
        or "remote" in name
        or "удален" in name
    )


def is_russia_not_remote(vacancy: dict) -> bool:
    if vacancy.get("search_region") == "belarus":
        return False
    area = vacancy.get("area") or {}
    area_name = (area.get("name") or "").lower()
    in_belarus = "беларус" in area_name or "минск" in area_name or str(area.get("id") or "") == config.AREA_BELARUS
    if in_belarus:
        return False
    if vacancy.get("search_region") == "russia" or "росси" in area_name:
        return not _is_remote(vacancy)
    return False


def skip_employer(vacancy: dict) -> bool:
    name = ((vacancy.get("employer") or {}).get("name") or "").lower()
    return any(skip in name for skip in config.SKIP_EMPLOYERS)


def score(vacancy: dict) -> tuple[int, list[str]]:
    text = _blob(vacancy)
    total = 0
    why: list[str] = []
    for pattern, weight in config.POSITIVE_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            total += weight
            why.append(pattern.split("|")[0].replace("\\", ""))
    for pattern, weight in config.NEGATIVE_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            total -= weight
    return total, why[:5]


def is_match(vacancy: dict) -> tuple[bool, int, str]:
    if is_ukraine(vacancy) or skip_employer(vacancy) or is_russia_not_remote(vacancy):
        return False, 0, "skip"
    points, why = score(vacancy)
    if points < config.SCORE_THRESHOLD:
        return False, points, "low"
    return True, points, ", ".join(why) or "контент-профиль"
