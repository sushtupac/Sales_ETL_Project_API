import os
import logging
from dotenv import load_dotenv
import requests
import pandas as pd
from sqlalchemy import create_engine

load_dotenv()

DB_USER = os.getenv("POSTGRES_USER")
DB_PASS = os.getenv("POSTGRES_PASSWORD")
DB_NAME = os.getenv("POSTGRES_DB")
DB_HOST = os.getenv("POSTGRES_HOST") or "localhost"
DB_PORT = os.getenv("POSTGRES_PORT") or "5432"

SQLALCHEMY_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}/{DB_NAME}"

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("paginated_api")

def fetch_spacex_launches(batch_limit=100):
    url = "https://api.spacexdata.com/v4/launches/query"
    headers = {"Content-Type": "application/json"}
    
    payload = {
        "query": {},
        "options": {"limit": batch_limit, "page":1}
    }
    
    all_docs = []
    while True:
        logger.info("REquesting page %s", payload["options"]["page"])
        res = requests.post(url, json=payload, headers=headers, timeout=20)
        res.raise_for_status()
        out = res.json()
        docs = out.get("docs", [])
        for doc in docs:
            all_docs.append({
                "name": doc.get("name"),
                "date_utc": doc.get("date_utc"),
                "success": doc.get("success"),
                "details": doc.get("details"),
                "rocket": doc.get("rocket")
            })
        
        if not out.get("hasNextPage", False):
            logger.info("No more pages.")
            break
        payload["options"]["page"] += 1
        
    if not all_docs:
        logger.warning("No launches fetched.")
        return
    
    df = pd.DataFrame(all_docs)
    logger.info("Fetched %d launch records", len(df))
    
    engine = create_engine(SQLALCHEMY_URL)
    with engine.begin() as conn:
        df.to_sql("spacex_launches", conn, if_exists="replace", index=False)
        logger.info("Wrote spacex_launches to DB.")

if __name__ == "__main__":
    fetch_spacex_launches()    
