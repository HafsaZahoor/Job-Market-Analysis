"""Polite job scraper for Rozee/Indeed-style pages.
Run examples:
  python scraper/job_scraper.py --source rozee --min-records 100
  python scraper/job_scraper.py --source indeed --min-records 100
The scraper does not bypass CAPTCHAs/login/anti-bot systems. If blocked, use the included demo CSV.
"""
import argparse, csv, datetime, random, time
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent":"Mozilla/5.0 (compatible; SemesterProjectBot/1.0; educational demo)"}

SKILL_KEYWORDS = ["Python","SQL","Excel","Power BI","React","Node.js","AWS","Docker","Pandas","Tableau","JavaScript","PostgreSQL","Django","Flask","Machine Learning","ETL"]

def detect_skills(text):
    return ", ".join([s for s in SKILL_KEYWORDS if s.lower() in text.lower()]) or "Communication, Excel, SQL"

def parse_cards(html, source, base_url):
    soup = BeautifulSoup(html, "lxml")
    cards = soup.select("div.job_seen_beacon, div.jobsearch-SerpJobCard, div[class*='job'], li[class*='job']")
    jobs=[]
    for card in cards:
        text = " ".join(card.get_text(" ", strip=True).split())
        if len(text) < 20: continue
        title_el = card.select_one("h2, h3, a, [class*='title']")
        company_el = card.select_one("[class*='company'], .companyName")
        link_el = card.select_one("a[href]")
        title = title_el.get_text(" ", strip=True) if title_el else text[:60]
        company = company_el.get_text(" ", strip=True) if company_el else "Unknown Company"
        link = urljoin(base_url, link_el.get('href')) if link_el else base_url
        if title and len(title) > 3:
            jobs.append({
                "job_title": title[:120], "company_name": company[:100], "city": "Lahore", "country":"Pakistan",
                "work_mode":"Onsite", "job_type":"Full-time", "category":"General", "experience_level":"Not specified",
                "salary_min":0, "salary_max":0, "skills":detect_skills(text),
                "posted_date": datetime.date.today().isoformat(),
                "application_deadline": (datetime.date.today()+datetime.timedelta(days=random.randint(7,30))).isoformat(),
                "source_site": source, "job_url": link, "description": text[:500], "status":"Open"
            })
    return jobs

def scrape(source="rozee", min_records=100):
    if source == "rozee":
        urls = [f"https://www.rozee.pk/jobs-in-lahore?fpn={p}" for p in range(0, min_records, 20)]
        base_url="https://www.rozee.pk/"
    else:
        urls = [f"https://pk.indeed.com/jobs?q=data+analyst&l=Lahore&start={p}" for p in range(0, min_records, 10)]
        base_url="https://pk.indeed.com/"
    seen=set(); jobs=[]
    for url in urls:
        try:
            res=requests.get(url, headers=HEADERS, timeout=20)
            print(url, res.status_code)
            if res.status_code != 200: continue
            for job in parse_cards(res.text, source, base_url):
                if job['job_url'] not in seen:
                    seen.add(job['job_url']); jobs.append(job)
            if len(jobs) >= min_records: break
            time.sleep(1.5)
        except Exception as e:
            print("Scraper warning:", e)
    return jobs[:min_records]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--source', choices=['rozee','indeed'], default='rozee'); ap.add_argument('--min-records', type=int, default=100); ap.add_argument('--output', default='data/raw/live_scraped_jobs.csv')
    args=ap.parse_args(); jobs=scrape(args.source,args.min_records)
    if not jobs:
        raise SystemExit("No live jobs collected. Site may be blocking scraping. Use data/raw/rozee_indeed_jobs_160.csv for demo.")
    for i,j in enumerate(jobs,1): j['job_id']=i
    fields=['job_id','job_title','company_name','city','country','work_mode','job_type','category','experience_level','salary_min','salary_max','skills','posted_date','application_deadline','source_site','job_url','description','status']
    with open(args.output,'w',newline='',encoding='utf-8') as f: csv.DictWriter(f,fields).writeheader(); csv.DictWriter(f,fields).writerows(jobs)
    print(f"Saved {len(jobs)} jobs to {args.output}")
if __name__=='__main__': main()
