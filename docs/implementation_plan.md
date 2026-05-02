# План реалізації Prom Automation

Цей проєкт побудований навколо одного LLM-провайдера: Claude API через бібліотеку `anthropic`.

## Основний потік

1. Зчитати список товарних URL з Google Sheets.
2. Спарсити дані товару з донорської сторінки.
3. Передати сирий опис у Claude для генерації:
   HTML-опису українською мовою та JSON-параметрів.
4. Записати результат у вкладку `Export`.
5. Зібрати повний YML/XML фід для Prom.ua.
6. Оновити `feed.xml` у GitHub-репозиторії.
7. Зберегти товари та історію запусків у SQLite.
8. Відкрити доступ до даних через FastAPI backend.
9. Додати review workflow для модерації результатів генерації.

## Залежності

- `requests`
- `beautifulsoup4`
- `anthropic`
- `google-api-python-client`
- `google-auth-httplib2`
- `google-auth-oauthlib`
- `PyGithub`
- `python-dotenv`
- `fastapi`
- `uvicorn`

## Конфігурація

- `.env` містить `ANTHROPIC_API_KEY`
- `credentials.json` лежить у корені проєкту
- `clients/client_foxxi.json` містить:
  `client_id`, `shop_name`, `company_name`, `google_sheet_id`, `sheet_name_import`, `sheet_name_export`, `github_token`, `github_repo`, `database_path`
- SQLite база створюється автоматично за шляхом `database_path`
- backend запускається через `uvicorn api:app --reload`

## Примітки

- Проєкт працює тільки через Claude API.
- Усі згадки про AI в коді та документації мають означати саме Claude.
- Для простоти конфігурація LLM винесена тільки в `.env`, а не в JSON-конфіг клієнта.
- Поточний backend є мінімальним внутрішнім API-шаром для наступного переходу до SaaS.
- Review workflow уже підготовлений для майбутнього кабінету оператора або контент-менеджера.
