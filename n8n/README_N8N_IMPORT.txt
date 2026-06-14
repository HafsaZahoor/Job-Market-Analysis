N8N WORKFLOW IMPORT GUIDE

This project now uses ONE combined n8n workflow instead of three separate JSON workflows.

File to import in n8n:
job_market_complete_one_n8n_workflow.json

What the workflow does:
1. Runs automatically every 12 hours, or manually from n8n.
2. Calls the Flask API to run the Rozee scraper.
3. Runs the ETL pipeline.
4. Fetches dashboard summary.
5. Fetches deadline alerts.
6. Sends summary and deadline emails after SMTP/Gmail credentials are configured.

Important:
- If you run n8n inside Docker Compose, the workflow API URL should stay:
  http://api:5000

- If you run n8n directly on your laptop without Docker, change API URLs to:
  http://localhost:5000

- Replace these email fields inside n8n:
  fromEmail: your Gmail address
  toEmail: teacher/user email
  SMTP credentials: your Gmail App Password
