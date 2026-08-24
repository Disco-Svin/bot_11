# Сводка тендеров 3D → Telegram

Cursor-агент ищет тендеры и **не** ходит в Telegram API напрямую (секреты в cloud VM недоступны).

Цепочка:

1. Агент пишет готовую сводку в `reports/outbox.md`, дописывает id в `reports/sent.md`.
2. Коммитит и пушит эти файлы.
3. Workflow `.github/workflows/send-telegram.yml` на push `reports/outbox.md` шлёт текст **двум** получателям.

## Секреты GitHub Actions

| Secret | Назначение |
|--------|------------|
| `TENDER_TELEGRAM_BOT_TOKEN` | токен бота (только доставка) |
| `TELEGRAM_CHAT_ID` | первый получатель |
| `TELEGRAM_CHAT_ID1` | второй получатель |

Бот сам ничего не ищет — только доставляет текст из `outbox.md`.

## Ручной прогон workflow

Actions → **Send tender digest to Telegram** → Run workflow.
