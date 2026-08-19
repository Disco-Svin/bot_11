from __future__ import annotations

import re
from html import unescape
from urllib.parse import quote_plus

import requests

from . import config

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9,ru;q=0.8",
    }
)

JOB_RE = re.compile(
    r'data-entity-urn="urn:li:jobPosting:(\d+)"[^>]*>.*?'
    r'class="[^"]*base-search-card__title[^"]*"[^>]*>(.*?)</h3>.*?'
    r'class="[^"]*base-search-card__subtitle[^"]*"[^>]*>(.*?)</h4>',
    re.DOTALL | re.IGNORECASE,
)
HREF_RE = re.compile(r"href=\"(https://[^\"]+/jobs/view/[^\"]+)\"")


def _clean(html: str) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html or ""))).strip()


def _search(keywords: str, location: str) -> list[dict]:
    url = (
        "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
        f"?keywords={quote_plus(keywords)}&location={quote_plus(location)}&start=0"
    )
    try:
        response = SESSION.get(url, timeout=25)
        if response.status_code != 200:
            return []
        html = response.text
    except requests.RequestException:
        return []

    jobs: list[dict] = []
    region = "russia" if "russia" in location.lower() else "belarus"
    for match in JOB_RE.finditer(html):
        job_id, title, company = match.groups()
        jobs.append(
            {
                "id": f"li:{job_id}",
                "name": _clean(title),
                "employer": {"name": _clean(company)},
                "area": {"name": location},
                "alternate_url": f"https://www.linkedin.com/jobs/view/{job_id}",
                "description": "",
                "source": "linkedin",
                "search_region": region,
            }
        )
    if not jobs:
        # Fallback: collect view links if markup changed.
        for href in HREF_RE.findall(html)[:20]:
            job_id_match = re.search(r"/jobs/view/(\d+)", href)
            if not job_id_match:
                continue
            job_id = job_id_match.group(1)
            jobs.append(
                {
                    "id": f"li:{job_id}",
                    "name": "LinkedIn vacancy",
                    "employer": {"name": ""},
                    "area": {"name": location},
                    "alternate_url": href.split("?")[0],
                    "description": keywords,
                    "source": "linkedin",
                    "search_region": region,
                }
            )
    return jobs


def collect() -> list[dict]:
    queries = [
        ("content manager", "Minsk, Belarus"),
        ("AI content", "Minsk, Belarus"),
        ("content manager remote", "Russia"),
        ("instructional designer", "Minsk, Belarus"),
    ]
    found: dict[str, dict] = {}
    for keywords, location in queries:
        for job in _search(keywords, location):
            found[job["id"]] = job
    return list(found.values())
