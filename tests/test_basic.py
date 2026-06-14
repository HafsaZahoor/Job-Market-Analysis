import pandas as pd

def test_dataset_has_100_plus_rows():
    df = pd.read_csv('data/raw/rozee_indeed_jobs_160.csv')
    assert len(df) >= 100
    assert {'job_title','company_name','source_site','job_url'}.issubset(df.columns)
