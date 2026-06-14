import os
import smtplib
import subprocess
import threading
import time
from email.message import EmailMessage

from flask import Flask, jsonify, request
from sqlalchemy import create_engine, text

app = Flask(__name__)
DB_URL = os.getenv("DATABASE_URL") or f"postgresql+psycopg2://{os.getenv('POSTGRES_USER','jobuser')}:{os.getenv('POSTGRES_PASSWORD','jobpass')}@{os.getenv('POSTGRES_HOST','postgres')}:{os.getenv('POSTGRES_PORT','5432')}/{os.getenv('POSTGRES_DB','job_market')}"

STARTUP_STATUS = {
    'running': False,
    'finished': False,
    'last_message': 'Startup automation has not started yet.',
    'scraper': None,
    'etl': None,
    'reminder': None
}


def engine():
    return create_engine(DB_URL)


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response


@app.route('/api/<path:path>', methods=['OPTIONS'])
def options(path):
    return ('', 204)


def rows(sql, params=None):
    with engine().connect() as c:
        return [dict(r._mapping) for r in c.execute(text(sql), params or {})]


@app.get('/api/health')
def health():
    try:
        total = rows('SELECT COUNT(*) AS total FROM job_postings')[0]['total']
        return jsonify({'status': 'ok', 'service': 'job-market-api', 'database': 'connected', 'job_records': total})
    except Exception as exc:
        return jsonify({'status': 'error', 'service': 'job-market-api', 'database': 'not connected', 'error': str(exc)}), 500


@app.get('/api/startup/status')
def startup_status():
    return jsonify(STARTUP_STATUS)


@app.get('/api/jobs')
def jobs():
    return jsonify(rows('SELECT * FROM job_postings ORDER BY posted_date DESC, job_id DESC LIMIT 500'))


@app.get('/api/dashboard/summary')
def summary():
    data = rows('SELECT * FROM vw_dashboard_summary')
    return jsonify(data[0] if data else {})


@app.get('/api/skills/top')
def top_skills():
    sql = """
    SELECT trim(skill) skill, count(*) count
    FROM job_postings, regexp_split_to_table(coalesce(skills,''), ',') skill
    WHERE trim(skill) <> ''
    GROUP BY trim(skill)
    ORDER BY count DESC
    LIMIT 15
    """
    return jsonify(rows(sql))


@app.get('/api/deadline-alerts')
def deadlines():
    return jsonify(rows('SELECT job_title, company_name, application_deadline, job_url FROM vw_deadline_alerts LIMIT 50'))


@app.get('/api/analytics/categories')
def categories():
    return jsonify(rows('SELECT * FROM vw_jobs_by_category'))


@app.get('/api/analytics/locations')
def locations():
    return jsonify(rows('SELECT * FROM vw_jobs_by_location'))


@app.post('/api/scraper/run')
def run_scraper():
    payload = request.get_json(silent=True) or {}
    source = payload.get('source', 'rozee')
    min_records = int(payload.get('min_records', 100))
    cmd = ['python', 'scraper/job_scraper.py', '--source', source, '--min-records', str(min_records), '--output', 'data/raw/live_scraped_jobs.csv']
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    return jsonify({
        'source': source,
        'requested_records': min_records,
        'returncode': p.returncode,
        'stdout': p.stdout,
        'stderr': p.stderr,
        'note': 'If returncode is not 0, the website probably blocked scraping. The 160-record backup dataset remains available.'
    })


@app.post('/api/etl/run')
def run_etl():
    p = subprocess.run(['python', 'etl/run_pipeline.py'], capture_output=True, text=True, timeout=240)
    return jsonify({'returncode': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr})


def build_deadline_message(deadline_rows):
    if not deadline_rows:
        return "No job application deadlines are due in the next 3 days."
    lines = ["Job Application Deadline Reminder", "", "The following job deadlines are near:", ""]
    for i, job in enumerate(deadline_rows, 1):
        lines.append(f"{i}. {job['job_title']} - {job['company_name']} - Deadline: {job['application_deadline']}")
        lines.append(f"   Link: {job['job_url']}")
    lines.append("")
    lines.append("Regards,")
    lines.append("Job Market Analytics Platform")
    return "\n".join(lines)


def send_email_if_configured(subject, body):
    smtp_host = os.getenv('SMTP_HOST')
    smtp_port = int(os.getenv('SMTP_PORT', '465'))
    smtp_user = os.getenv('SMTP_USER')
    smtp_password = os.getenv('SMTP_PASSWORD')
    mail_from = os.getenv('MAIL_FROM') or smtp_user
    mail_to = os.getenv('MAIL_TO')

    if not all([smtp_host, smtp_user, smtp_password, mail_from, mail_to]):
        return {
            'sent': False,
            'reason': 'SMTP/Gmail credentials are not configured. Showing reminder preview only.',
            'required_env': ['SMTP_HOST', 'SMTP_PORT', 'SMTP_USER', 'SMTP_PASSWORD', 'MAIL_FROM', 'MAIL_TO']
        }

    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = mail_from
    msg['To'] = mail_to
    msg.set_content(body)
    with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=30) as server:
        server.login(smtp_user, smtp_password)
        server.send_message(msg)
    return {'sent': True, 'to': mail_to}


@app.post('/api/reminder/send')
def send_deadline_reminder():
    deadline_rows = rows('SELECT job_title, company_name, application_deadline, job_url FROM vw_deadline_alerts LIMIT 50')
    body = build_deadline_message(deadline_rows)
    result = send_email_if_configured('Job Application Deadline Reminder', body)
    return jsonify({'deadline_count': len(deadline_rows), 'email': result, 'preview': body})


def startup_automation():
    # Runs automatically when docker compose up starts the API.
    # 1) try online scraping, 2) run ETL/load, 3) show/send deadline reminder.
    time.sleep(8)
    STARTUP_STATUS.update({'running': True, 'finished': False, 'last_message': 'Startup automation started: online scraper is running.'})
    try:
        scraper = subprocess.run(
            ['python', 'scraper/job_scraper.py', '--source', 'rozee', '--min-records', '100', '--output', 'data/raw/live_scraped_jobs.csv'],
            capture_output=True, text=True, timeout=240
        )
        STARTUP_STATUS['scraper'] = {'returncode': scraper.returncode, 'stdout': scraper.stdout[-4000:], 'stderr': scraper.stderr[-4000:]}
        if scraper.returncode == 0:
            STARTUP_STATUS['last_message'] = 'Online Rozee scraping completed. Running ETL now.'
        else:
            STARTUP_STATUS['last_message'] = 'Online scraping was blocked or returned no data. Running ETL with 160-record backup dataset.'

        etl = subprocess.run(['python', 'etl/run_pipeline.py'], capture_output=True, text=True, timeout=240)
        STARTUP_STATUS['etl'] = {'returncode': etl.returncode, 'stdout': etl.stdout[-4000:], 'stderr': etl.stderr[-4000:]}

        deadline_rows = rows('SELECT job_title, company_name, application_deadline, job_url FROM vw_deadline_alerts LIMIT 20')
        body = build_deadline_message(deadline_rows)
        email_result = send_email_if_configured('Job Application Deadline Reminder', body)
        STARTUP_STATUS['reminder'] = {'deadline_count': len(deadline_rows), 'email': email_result, 'preview': body}
        STARTUP_STATUS.update({'running': False, 'finished': True, 'last_message': f'Startup automation complete. Deadline reminders found: {len(deadline_rows)}.'})

        print('\n========== STARTUP ONLINE SCRAPE + ETL + DEADLINE REMINDER ==========', flush=True)
        print(f"Scraper return code: {scraper.returncode}", flush=True)
        print(f"ETL return code: {etl.returncode}", flush=True)
        print(body, flush=True)
        print(f"Email result: {email_result}", flush=True)
        print('=====================================================================\n', flush=True)
    except Exception as exc:
        STARTUP_STATUS.update({'running': False, 'finished': True, 'last_message': f'Startup automation failed: {exc}'})
        print(f'Startup automation failed: {exc}', flush=True)


threading.Thread(target=startup_automation, daemon=True).start()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
