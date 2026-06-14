from pathlib import Path
import pandas as pd

REQUIRED_COLUMNS = ["job_title", "company_name", "city", "application_deadline", "source_site", "job_url"]


def pick_input(default_csv="data/raw/rozee_indeed_jobs_160.csv"):
    live = Path("data/raw/live_scraped_jobs.csv")
    if live.exists() and live.stat().st_size > 100:
        return str(live)
    return default_csv


def transform(input_csv=None, output_csv="data/processed/processed_jobs.csv"):
    input_csv = input_csv or pick_input()
    df = pd.read_csv(input_csv)
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")
    df = df.drop_duplicates(subset=["job_url"]).copy()
    df["job_id"] = range(1, len(df) + 1)
    df["job_title"] = df["job_title"].astype(str).str.strip().str.title()
    df["company_name"] = df["company_name"].astype(str).str.strip()
    df["salary_min"] = pd.to_numeric(df.get("salary_min", 0), errors="coerce").fillna(0).astype(int)
    df["salary_max"] = pd.to_numeric(df.get("salary_max", 0), errors="coerce").fillna(0).astype(int)
    df["posted_date"] = pd.to_datetime(df.get("posted_date"), errors="coerce").dt.date
    df["application_deadline"] = pd.to_datetime(df["application_deadline"], errors="coerce").dt.date
    df = df[df["job_title"].ne("") & df["company_name"].ne("")]
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_csv, index=False)
    print(f"ETL complete from {input_csv}: {len(df)} clean records written to {output_csv}")
    return df


if __name__ == "__main__":
    transform()
