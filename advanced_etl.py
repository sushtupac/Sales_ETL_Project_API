import os
import time
import logging
from dotenv import load_dotenv
import requests
import pandas as pd
from sqlalchemy import create_engine, text
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from apscheduler.schedulers.blocking import BlockingScheduler

load_dotenv()
DB_USER = os.getenv("POSTGRES_USER")
DB_PASS = os.getenv("POSTGRES_PASSWORD")
DB_NAME = os.getenv("POSTGRES_DB")
DB_HOST = os.getenv("POSTGRES_HOST") 
DB_PORT = os.getenv("POSTGRES_PORT") 

SQLALCHEMY_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

#logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("advanced_etl")

#rate limit (requests per second)
MAX_REQUESTS_PER_SECOND = 1
RATE_LIMIT_DELAY = 1 / MAX_REQUESTS_PER_SECOND

# retry for requests
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(requests.exceptions.RequestException)
)

def fetch_catfact_page(page: int):
    url = f"http://catfact.ninja/facts?page={page}"
    logger.debug(f"Fetching {url}")
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    time.sleep(RATE_LIMIT_DELAY)
    return resp.json()


def etl_datafacts():
    logger.info("Starting ETL for Cat Facts (catfact.ninja)")
    all_rows = []
    page = 1
    while True:
        try:
            data = fetch_catfact_page(page)
        except Exception as e:
            logger.error("FAiled to fetch page $s: $s", page, e)
            break
        
        facts = data.get("data", [])
        if not facts:
            logger.info("No facts found on page %s - stopping", page)
            break
        
        for f in facts:
            # each fact dict contains 'fact' and 'length' fields typically
            all_rows.append({
                "fact": f.get("fact"),
                "length": f.get("length"),
                "source_page": page
            })
            
        # catfact.ninja returns 'next_page_url' when more pages exist
        if not data.get("next_page_url"):
            break
        page += 1
        
    if not all_rows:
        logger.info("No rows extracted.")
        return
    
    df = pd.DataFrame(all_rows)
    logger.info("Extracted %d rows. Preparing to load to Postgres.", len(df))
    
    engine = create_engine(SQLALCHEMY_URL)
    
    # write landing table (replace) and then create analytics summary
    with engine.begin() as conn:
        df.to_sql('landing_catfacts', conn, if_exists='replace', index=False)
        logger.info("Wrote landing_catfacts (%d rows) to DB.", len(df))
        
        # create analytics table: average length and total facts
        conn.execute(text("""
            DROP TABLE IF EXISTS catfacts_analytics;
            CREATE TABLE catfacts_analytics AS
            SELECT
                COUNT(fact) AS total_facts,
                ROUND(AVG(LENGTH(fact))::numeric, 2) AS avg_length
            FROM landing_catfacts;
        """))
        logger.info("Created/updated catfacts_analytics table.")
        
def run_scheduler():
    scheduler = BlockingScheduler()
    # run hourly (change as needed)
    scheduler.add_job(etl_datafacts, 'interval', hours=1, next_run_time=None)
    logger.info("Starting scheduler - ETL job scheduled every 1 hour.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")
        
if __name__ == "__main__":
    # if called directly, run a non-off ETL then exit.
    # (Change to run_scheduler() if you want a long-running scheduler)
    etl_datafacts()    