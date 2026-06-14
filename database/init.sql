CREATE TABLE IF NOT EXISTS job_postings (
    job_id INTEGER PRIMARY KEY,
    job_title TEXT NOT NULL, company_name TEXT NOT NULL, city TEXT, country TEXT,
    work_mode TEXT, job_type TEXT, category TEXT, experience_level TEXT,
    salary_min INTEGER, salary_max INTEGER, skills TEXT, posted_date DATE,
    application_deadline DATE, source_site TEXT, job_url TEXT UNIQUE, description TEXT, status TEXT
);

CREATE OR REPLACE VIEW vw_dashboard_summary AS
SELECT COUNT(*) total_jobs, COUNT(DISTINCT company_name) total_companies,
       COUNT(*) FILTER (WHERE work_mode='Remote') remote_jobs,
       COUNT(*) FILTER (WHERE application_deadline BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '7 day') near_deadline_jobs,
       ROUND(AVG(NULLIF((salary_min+salary_max)/2,0)),2) avg_salary
FROM job_postings;

CREATE OR REPLACE VIEW vw_jobs_by_category AS SELECT category, COUNT(*) job_count FROM job_postings GROUP BY category ORDER BY job_count DESC;
CREATE OR REPLACE VIEW vw_jobs_by_location AS SELECT city, COUNT(*) job_count FROM job_postings GROUP BY city ORDER BY job_count DESC;
CREATE OR REPLACE VIEW vw_deadline_alerts AS SELECT * FROM job_postings WHERE application_deadline BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '3 day' ORDER BY application_deadline;
CREATE OR REPLACE VIEW vw_top_companies AS SELECT company_name, COUNT(*) job_count FROM job_postings GROUP BY company_name ORDER BY job_count DESC LIMIT 15;
