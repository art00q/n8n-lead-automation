# Заявки с формы: скоринг и уведомление

Пет-проект: сценарий n8n, который принимает заявку с формы, проверяет её, оценивает через ИИ и пишет строку в Google Таблицу. Горячие заявки уходят менеджеру в Telegram сразу, остальные — отдельным сообщением на дожимку. Подходит как пример автоматизации для небольшого отдела продаж.

## Задача

С лендинга приходит заявка: имя, контакт, короткое описание задачи. Нужно отсеять пустые и сломанные формы, понять, насколько лид горячий, сохранить всё в таблицу и не заставить менеджера самому открывать каждую строку.

## Схема

```mermaid
flowchart TD
  A[Webhook: заявка с формы] --> B[Нормализация и проверка]
  B -->|ошибка в данных| C[Лог невалидной заявки]
  C --> D[Ответ 400]
  B -->|данные в порядке| E[ИИ-скоринг]
  E -->|ошибка ИИ| F[Оценка unknown]
  E --> G[Разбор оценки]
  F --> G
  G --> H[Строка в Google Таблицу]
  H -->|ошибка записи| I[Лог ошибки и ответ 500]
  H --> J{Оценка hot?}
  J -->|да| K[Telegram менеджеру]
  J -->|warm, cold, unknown| L[Сообщение на дожимку]
  K --> M[Ответ 200]
  L --> M
```

ИИ вызывается через обычный HTTP Request в формате Chat Completions. Базовый URL берётся из `OPENAI_BASE_URL`, поэтому тот же сценарий работает с OpenAI, Groq и OpenRouter — меняются только переменные в `.env`.

Если модель не ответила, заявка всё равно попадает в таблицу с оценкой `unknown`. Ошибки записи в таблицу и отправки в Telegram пишутся в лог, клиент формы получает ответ 500.

## Стек

n8n (Docker), Google Sheets, Telegram Bot API, OpenAI-совместимый API. Для проверки сценария и отправки тестовых заявок достаточно Python 3 из стандартной библиотеки.

## Как запустить

Нужны Docker, ключ OpenAI-совместимого API, Telegram-бот и Google-аккаунт для таблицы.

```bash
cp .env.example .env
# заполните .env
docker compose up -d
```

Интерфейс n8n откроется на [http://localhost:5678](http://localhost:5678). В более новых версиях n8n при первом запуске попросит создать пароль владельца — это нормально, поля `N8N_BASIC_AUTH_*` в этом случае можно не использовать.

### Как импортировать сценарий

1. В n8n: меню → **Import from File** и выберите `workflows/lead-intake-and-scoring.json`.
2. Откройте ноду **Append to Google Sheets** и подключите свой Google-аккаунт. В таблице создайте лист `Leads` (или другое имя, тогда поправьте `GOOGLE_SHEET_NAME`) с колонками:

   `received_at`, `name`, `phone`, `email`, `message`, `source`, `budget`, `score`, `summary`, `reasons`

3. Сохраните сценарий и включите его тумблером Active. Production-URL вебхука: `http://localhost:5678/webhook/lead`. Если запускаете через кнопку Listen for test event в редакторе, путь будет `/webhook-test/lead`.

В нодах используется `$env`, поэтому в `docker-compose.yml` уже стоит `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`. Без этой переменной сценарий не увидит ключи из `.env`.

### Какие креды настроить

| Переменная | Зачем |
| --- | --- |
| `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL` | Скоринг заявки. Для Groq укажите `https://api.groq.com/openai/v1` и модель вроде `llama-3.1-8b-instant`. Для OpenRouter — `https://openrouter.ai/api/v1`. |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Сообщения менеджеру. Токен выдаёт [@BotFather](https://t.me/BotFather), свой chat id можно узнать у [@userinfobot](https://t.me/userinfobot). |
| `GOOGLE_SHEET_ID`, `GOOGLE_SHEET_NAME` | Куда писать строки. Id таблицы — часть URL между `/d/` и `/edit`. Сам доступ n8n получает через OAuth в ноде Google Sheets, не через `.env`. |

### Примеры запросов

Горячая заявка:

```bash
curl -sS -X POST http://localhost:5678/webhook/lead \
  -H "Content-Type: application/json" \
  --data @samples/lead_hot.json
```

То же самое скриптом, без внешних зависимостей:

```bash
python scripts/send_test_lead.py --preset hot
python scripts/send_test_lead.py --preset invalid
python scripts/send_test_lead.py --file samples/lead_warm.json \
  --url http://localhost:5678/webhook-test/lead
```

В `samples/` лежат четыре примера: `lead_hot.json`, `lead_warm.json`, `lead_cold.json` и `lead_invalid.json`. Невалидная заявка должна вернуться с HTTP 400 и списком ошибок.

## Проверка JSON

Скрипт проверяет, что файл сценария парсится и все связи указывают на существующие ноды.

```bash
python scripts/validate_workflow.py
```

Доступ к живому n8n, Google и Telegram для этой проверки не нужен.

## Структура

```
workflows/lead-intake-and-scoring.json  сам сценарий для импорта
scripts/validate_workflow.py            проверка JSON
scripts/send_test_lead.py               отправка тестовой заявки
samples/                                примеры тел запроса и curl
docker-compose.yml                      локальный n8n
```

## Скриншоты

Добавьте сюда скрины после запуска — так портфолио выглядит убедительнее.

- `docs/screenshots/workflow.png` — схема в редакторе n8n
- `docs/screenshots/sheet.png` — строка в Google Таблице
- `docs/screenshots/telegram.png` — уведомление менеджеру

## Лицензия

Проект учебный, можно брать за основу и менять под свою задачу.
