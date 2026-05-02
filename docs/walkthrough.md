# Огляд проєкту

Проєкт автоматизує обробку товарів для Prom.ua і працює тільки через Claude API.

## Структура

```text
AUTOMATION/
├── api.py
├── clients/
│   └── client_foxxi.json
├── data/
│   └── automation.db
├── docs/
│   ├── implementation_plan.md
│   ├── product_roadmap.md
│   ├── task.md
│   └── walkthrough.md
├── imports/
│   ├── sample_products.csv
│   └── sample_products.xml
├── modules/
│   ├── __init__.py
│   ├── ai_processor.py
│   ├── catalog_service.py
│   ├── config.py
│   ├── domain.py
│   ├── github_sync.py
│   ├── gsheets_api.py
│   ├── parser.py
│   ├── repository.py
│   ├── sources.py
│   ├── storage.py
│   └── xml_generator.py
├── web/
│   ├── app.js
│   ├── index.html
│   └── styles.css
├── .env.example
├── main.py
├── README.md
└── requirements.txt
```

## Логіка роботи

- `main.py` запускає пайплайн через сервісний шар.
- `modules/config.py` завантажує середовище, конфіг і runtime-перевірки.
- `modules/domain.py` описує модель товару, review-стани та формат експортного рядка.
- `modules/sources.py` завантажує товари з Google Sheets, CSV або XML і приводить їх до єдиного формату.
- `modules/parser.py` доповнює товар даними зі сторінки, якщо використовується URL-джерело.
- `modules/ai_processor.py` генерує через Claude назву, короткий опис, HTML, SEO і параметри.
- `modules/catalog_service.py` керує всім процесом обробки каталогу.
- `modules/repository.py` зберігає товари, клієнтів і pipeline runs.
- `modules/gsheets_api.py` читає Google Sheets і синхронізує `Export`.
- `modules/xml_generator.py` будує YML/XML тільки з publishable товарів.
- `modules/github_sync.py` публікує `feed.xml` у GitHub.
- `api.py` відкриває backend endpoint-и для каталогу, рев’ю, CRUD і pipeline.
- `web/` містить вбудовану admin-панель поверх API.

## Що потрібно для запуску

1. Встановити залежності: `pip install -r requirements.txt`
2. Створити `.env` на основі `.env.example`
3. Додати `ANTHROPIC_API_KEY`
4. Додати `credentials.json`, якщо використовується Google Sheets import/export
5. Заповнити `clients/client_foxxi.json`
6. Запустити `main.py`
7. За потреби підняти API: `uvicorn api:app --reload`

## Варіанти імпорту

- `google_sheets`: сценарій через `google_sheet_id` і вкладку `Import`
- `csv`: локальний файл, шлях задається в `import_path`
- `xml`: локальний XML/YML файл, шлях задається в `import_path`

## Review workflow

- нові товари після генерації мають review-стан `pending`
- оператор може:
  approve
  reject
  request revision
- тільки `approved` товари потрапляють у `Export`, XML/YML та GitHub

## CRUD через API

- `POST /products` створює ручний товар у локальному каталозі
- `PATCH /products/{product_id}` оновлює поля товару
- `DELETE /products/{product_id}` видаляє товар із локального сховища

## Web-admin

- стартує разом із FastAPI
- відкривається на корені `/`
- дає dashboard, products list, review queue, create form та product editor
- dashboard показує кількість товарів, які реально готові до публікації
