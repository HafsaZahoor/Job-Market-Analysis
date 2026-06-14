import os
import pandas as pd
from sqlalchemy import create_engine, text

DB_URL = os.getenv("DATABASE_URL") or f"postgresql+psycopg2://{os.getenv('POSTGRES_USER','jobuser')}:{os.getenv('POSTGRES_PASSWORD','jobpass')}@{os.getenv('POSTGRES_HOST','localhost')}:{os.getenv('POSTGRES_PORT','5432')}/{os.getenv('POSTGRES_DB','job_market')}"
COLUMNS = [
    'job_id','job_title','company_name','city','country','work_mode','job_type','category',
    'experience_level','salary_min','salary_max','skills','posted_date','application_deadline',
    'source_site','job_url','description','status'
]


def load(csv_path="data/processed/processed_jobs.csv"):
    engine = create_engine(DB_URL)
    df = pd.read_csv(csv_path)
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = None
    df = df[COLUMNS]
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM job_postings"))
        df.to_sql("job_postings", conn, if_exists="append", index=False)
    print(f"Loaded {len(df)} rows to PostgreSQL without dropping views")


if __name__ == "__main__":
    load()
