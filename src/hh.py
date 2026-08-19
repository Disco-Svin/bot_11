from __future__ import annotations

import re
import time
from html import unescape
from typing import Any
from urllib.parse import urlencode

import requests

from . import config

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": UA,
        "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml",
    }
)

ZWSP = re.compile(r"[\u200b-\u200f\u2060\ufeff]")
TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")


def strip_tags(text: str) -> str:
    text = unescape(TAG_RE.sub(" ", text or ""))
    text = ZWSP.sub("", text)
    return SPACE_RE.sub(" ", text).strip()


def _qa_text(block: str, qa: str) -> str:
    match = re.search(
        rf'data-qa="{re.escape(qa)}[^"]*"[^>]*>([\s\S]*?)</(?:a|span|div)>',
        block,
    )
    return strip_tags(match.group(1)) if match else ""


def parse_cards(html: str, host: str) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    seen: set[str] = set()
    host_re = r"(?:[a-z0-9-]+\.)?(?:hh\.ru|rabota\.by)"
    blocks = html.split('data-qa="vacancy-serp__vacancy"')[1:]
    for block in blocks:
        title_match = re.search(
            rf'data-qa="serp-item__title[^"]*"[^>]*href="((?:https?:)?//{host_re}/vacancy/(\d+)[^"]*)"[\s\S]*?>([\s\S]*?)</a>',
            block,
        )
        if not title_match:
            continue
        vacancy_id = title_match.group(2)
        if vacancy_id in seen:
            continue
        seen.add(vacancy_id)
        title = strip_tags(title_match.group(3))
        if not title:
            continue
        remote = bool(re.search(r"удал[её]н|remote", block, re.IGNORECASE))
        salary = ""
        salary_match = re.search(
            r"(?:от|до)?\s?[\d\s\u00a0\u202f]{3,}(?:\s?[–—-]\s?[\d\s\u00a0\u202f]{3,})?\s?(?:₽|руб|€|\$|USD|EUR|BYN)",
            block,
            re.IGNORECASE,
        )
        if salary_match:
            salary = strip_tags(salary_match.group(0))
        jobs.append(
            {
                "id": vacancy_id,
                "name": title,
                "employer": {
                    "name": _qa_text(block, "vacancy-serp__vacancy-employer-text")
                    or _qa_text(block, "vacancy-serp__vacancy-employer")
                },
                "area": {"name": _qa_text(block, "vacancy-serp__vacancy-address")},
                "alternate_url": f"https://{host}/vacancy/{vacancy_id}",
                "snippet": {
                    "responsibility": _qa_text(
                        block, "vacancy-serp__vacancy_snippet_responsibility"
                    ),
                    "requirement": _qa_text(
                        block, "vacancy-serp__vacancy_snippet_requirement"
                    ),
                },
                "schedule": {"id": "remote" if remote else "", "name": "удалённая" if remote else ""},
                "work_format": [{"id": "REMOTE"}] if remote else [],
                "salary_text": salary,
                "source": host,
            }
        )
    return jobs


def _search(host: str, text: str, area: str, extra: dict | None = None) -> list[dict]:
    params = {
        "text": text,
        "area": area,
        "search_period": str(config.LOOKBACK_DAYS),
        "items_on_page": "50",
        "page": "0",
        "order_by": "publication_time",
    }
    if extra:
        params.update(extra)
    url = f"https://{host}/search/vacancy?{urlencode(params)}"
    response = SESSION.get(url, timeout=30, allow_redirects=True)
    final = response.url or ""
    if re.search(r"/vpnche{1,2}ck", final):
        raise RuntimeError(f"{host} показал VPN-заглушку")
    if response.status_code in {403, 451}:
        raise RuntimeError(f"{host} ответил {response.status_code}")
    response.raise_for_status()
    return parse_cards(response.text, host)


def collect() -> list[dict]:
    found: dict[str, dict] = {}
    hosts_areas = [
        ("rabota.by", config.AREA_BELARUS, "belarus", {}),
        ("hh.ru", config.AREA_BELARUS, "belarus", {}),
        ("hh.ru", config.AREA_RUSSIA, "russia", {"schedule": "remote"}),
        ("rabota.by", config.AREA_RUSSIA, "russia", {"schedule": "remote"}),
    ]
    errors: list[str] = []
    for host, area, region, extra in hosts_areas:
        for query in config.SEARCH_QUERIES:
            try:
                items = _search(host, query, area, extra)
            except Exception as exc:
                errors.append(f"{host}: {exc}")
                break
            for item in items:
                item = dict(item)
                item["search_region"] = region
                found.setdefault(str(item["id"]), item)
            time.sleep(0.6)
    if not found and errors:
        raise RuntimeError("; ".join(dict.fromkeys(errors)))
    return list(found.values())


def details(vacancy_id: str, host: str = "rabota.by") -> dict:
    url = f"https://{host}/vacancy/{vacancy_id}"
    response = SESSION.get(url, timeout=30)
    response.raise_for_status()
    html = response.text
    desc_match = re.search(
        r'data-qa="vacancy-description"[^>]*>([\s\S]*?)</div>',
        html,
    )
    title_match = re.search(
        r'data-qa="vacancy-title"[^>]*>([\s\S]*?)</h[12]>',
        html,
    )
    company_match = re.search(
        r'data-qa="vacancy-company-name"[^>]*>([\s\S]*?)</a>',
        html,
    )
    return {
        "id": vacancy_id,
        "name": strip_tags(title_match.group(1)) if title_match else "",
        "employer": {"name": strip_tags(company_match.group(1)) if company_match else ""},
        "description": strip_tags(desc_match.group(1)) if desc_match else strip_tags(html[:12000]),
        "alternate_url": url,
    }


def merge_details(item: dict, full: dict) -> dict:
    merged = dict(item)
    if full.get("description"):
        merged["description"] = full["description"]
    if full.get("name") and not merged.get("name"):
        merged["name"] = full["name"]
    if full.get("employer", {}).get("name"):
        merged.setdefault("employer", {})
        if not merged["employer"].get("name"):
            merged["employer"]["name"] = full["employer"]["name"]
    return merged
