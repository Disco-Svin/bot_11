from __future__ import annotations

import json
import re
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "seen.json"


def _empty() -> dict:
    return {"ids": [], "fingerprints": []}


def load() -> dict:
    if not DATA_PATH.exists():
        return _empty()
    try:
        data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return _empty()
    data.setdefault("ids", [])
    data.setdefault("fingerprints", [])
    return data


def save(data: dict) -> None:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def fingerprint(employer: str, title: str) -> str:
    text = f"{employer}|{title}".lower()
    text = re.sub(r"[^a-zа-яё0-9|]+", " ", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip()


def already_sent(data: dict, vacancy_id: str, fp: str) -> bool:
    return vacancy_id in data["ids"] or fp in data["fingerprints"]


def mark_sent(data: dict, vacancy_id: str, fp: str) -> None:
    if vacancy_id not in data["ids"]:
        data["ids"].append(vacancy_id)
    if fp not in data["fingerprints"]:
        data["fingerprints"].append(fp)
