from __future__ import annotations

import html
import time
from datetime import date

from . import config, hh, linkedin, match, store
from .telegram import send_message


def _salary(vacancy: dict) -> str:
    if vacancy.get("salary_text"):
        return vacancy["salary_text"]
    salary = vacancy.get("salary") or {}
    if not salary:
        return "не указана"
    parts = []
    if salary.get("from"):
        parts.append(f"от {salary['from']}")
    if salary.get("to"):
        parts.append(f"до {salary['to']}")
    currency = salary.get("currency") or ""
    return (" ".join(parts) + f" {currency}").strip()


def _place(vacancy: dict) -> str:
    area = (vacancy.get("area") or {}).get("name") or "—"
    formats = vacancy.get("work_format") or []
    names = [item.get("name") for item in formats if item.get("name")]
    schedule = (vacancy.get("schedule") or {}).get("name")
    extra = ", ".join(names) or schedule or ""
    return f"{area}" + (f" · {extra}" if extra else "")


def _format(vacancy: dict, points: int, why: str) -> str:
    title = html.escape(vacancy.get("name") or "Вакансия")
    company = html.escape((vacancy.get("employer") or {}).get("name") or "—")
    url = vacancy.get("alternate_url") or vacancy.get("url") or ""
    return (
        f"<b>{title}</b>\n"
        f"🏢 {company}\n"
        f"📍 {html.escape(_place(vacancy))}\n"
        f"💰 {_salary(vacancy)}\n"
        f"🔗 {html.escape(url)}\n"
        f"<i>почему: {html.escape(why)} · {points}</i>"
    )


def _enrich(item: dict) -> dict:
    if str(item.get("id", "")).startswith("li:"):
        return item
    try:
        full = hh.merge_details(
            item,
            hh.details(str(item["id"]), item.get("source") or "rabota.by"),
        )
        time.sleep(0.45)
        return full
    except Exception:
        return item


def run() -> int:
    seen = store.load()
    raw: list[dict] = []
    errors: list[str] = []
    try:
        raw.extend(hh.collect())
    except Exception as exc:
        errors.append(f"hh/rabota: {exc}")
    try:
        raw.extend(linkedin.collect())
    except Exception as exc:
        errors.append(f"linkedin: {exc}")

    if not raw and errors:
        send_message("Поиск сегодня не удался:\n" + "\n".join(errors[:3]))
        raise RuntimeError("; ".join(errors))

    matches: list[tuple[int, dict, str]] = []
    for item in raw:
        vacancy_id = str(item.get("id"))
        if vacancy_id.isdigit():
            vacancy_id = f"hh:{vacancy_id}"
        fp = store.fingerprint(
            (item.get("employer") or {}).get("name") or "",
            item.get("name") or "",
        )
        if store.already_sent(seen, vacancy_id, fp):
            continue
        pre_ok, pre_points, _ = match.is_match(item)
        if pre_points < 4 and not pre_ok:
            continue
        full = _enrich(item)
        ok, points, why = match.is_match(full)
        if not ok:
            continue
        matches.append((points, full, why))

    matches.sort(key=lambda row: row[0], reverse=True)
    top = matches[: config.MAX_SEND]
    today = date.today().isoformat()

    if not top:
        send_message(f"Вакансии за {today}: новых подходящих нет.")
        return 0

    send_message(f"Вакансии за {today}: {len(top)} новых")
    for points, vacancy, why in top:
        send_message(_format(vacancy, points, why))
        vacancy_id = str(vacancy.get("id"))
        if vacancy_id.isdigit():
            vacancy_id = f"hh:{vacancy_id}"
        fp = store.fingerprint(
            (vacancy.get("employer") or {}).get("name") or "",
            vacancy.get("name") or "",
        )
        store.mark_sent(seen, vacancy_id, fp)

    leftover = len(matches) - len(top)
    if leftover > 0:
        send_message(f"Ещё {leftover} подошли по фильтру — пришлю завтра, если не закроются.")

    store.save(seen)
    return len(top)


if __name__ == "__main__":
    run()
