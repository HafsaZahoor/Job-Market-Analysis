# Job Market Analytics Platform — Stitch Frontend + Flask + PostgreSQL + n8n + KNIME

This corrected version uses the uploaded **Stitch dashboard design** as the frontend. It does **not** use Streamlit and it is not a simple custom HTML dashboard. The frontend is served by Nginx and connected to Flask API endpoints.

## What this version includes

- Uploaded Stitch-style dashboard frontend
- Flask API backend
- PostgreSQL warehouse with 160 seeded job records
- Online scraper for Rozee / Indeed-style job pages
- Automatic startup scraping attempt when `docker compose up` runs
- Automatic ETL after startup scraping attempt
- Automatic deadline reminder preview when the program runs
- Email deadline reminder support when Gmail/SMTP credentials are configured
- n8n workflow JSON file
- KNIME 5.8 compatible workflow file
- Docker Compose setup for frontend, API, PostgreSQL and n8n

## Important behavior

When you run:

```bash
docker compose up --build
```

The API automatically does this after startup:

1. Try to scrape at least 100 jobs from Rozee online.
2. If scraping is blocked by the website, keep the 160-record backup dataset.
3. Run ETL and load data into PostgreSQL.
4. Check application deadlines.
5. Show reminder in the dashboard and Docker logs.
6. Send email only if SMTP/Gmail app password is configured.

## Run project

```bash
docker compose down -v
docker compose up --build
```

Open:

```text
Frontend Stitch Dashboard: http://localhost:8501
Flask API Health:          http://localhost:5000/api/health
n8n:                       http://localhost:5678
```

## Dashboard login shown in UI

```text
admin / admin123
viewer / viewer123
```

## Test online scraper manually

```powershell
curl -Method POST http://localhost:5000/api/scraper/run `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"source":"rozee","min_records":100}'
```

Then run ETL:

```powershell
curl -Method POST http://localhost:5000/api/etl/run
```

## Test deadline reminder manually

```powershell
curl -Method POST http://localhost:5000/api/reminder/send
```

If Gmail/SMTP is not configured, the response will show reminder preview only.

## Configure Gmail email reminder

Create a `.env` file in the project root:

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_google_app_password
MAIL_FROM=your_email@gmail.com
MAIL_TO=teacher_or_receiver@example.com
```

Then restart:

```bash
docker compose down
docker compose up --build
```

## n8n workflow

Open n8n:

```text
http://localhost:5678
```

Import:

```text
n8n/job_market_complete_one_n8n_workflow.json
```

The workflow flow is:

```text
Schedule / Manual Run → Run Rozee Scraper → Run ETL → Get Dashboard Summary → Get Deadline Alerts → Send Email
```

## KNIME

The KNIME workflow is inside:

```text
knime/Job_Market_ETL_KNIME_5_8_Compatible_Openable_Final.knwf
```

Import it into KNIME 5.8 using:

```text
File → Import KNIME Workflow
```

## Notes about online scraping

Rozee and Indeed can block automated scraping because of bot protection or CAPTCHA. This project tries real online scraping first. If the website blocks scraping, the project still runs using the included 160 job records so your demo does not fail.
