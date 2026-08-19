# Valeria job bot

Каждый день GitHub Actions ищет вакансии под профиль Валерии (контент / AI / мобильные приложения) и присылает **только новые** в Telegram.

## Что делает

- Ищет на hh.ru / rabota.by (официальный API HeadHunter) и публичные вакансии LinkedIn.
- Беларусь: офис, гибрид и удалёнка.
- Россия: только удалёнка.
- Украинские компании и локации пропускает.
- Уже отправленные вакансии больше не шлёт (`data/seen.json`).

Расписание: **каждый день в 09:00 по Минску** (`06:00 UTC`). Запуск вручную тоже есть: Actions → Daily job search → Run workflow.

## Секреты репозитория

Settings → Secrets and variables → Actions:

| Name | Value |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | токен бота от @BotFather |
| `TELEGRAM_CHAT_ID` | `257252911` |

Токен в репозиторий не кладётся.

## Локальный запуск

```bash
python -m pip install -r requirements.txt
copy .env.example .env
python -m src.run
```

В `.env` укажи токен. Файл в git не попадает.
