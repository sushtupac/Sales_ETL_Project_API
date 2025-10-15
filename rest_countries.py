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
logger = logging.getLogger("rest_countries")

def fetch_and_load_countries():
    url = "https://restcountries.com/v3.1/all?fields=name,region,subregion,population,area"
    logger.info("Requesting %s", url)
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    
    records = []
    for country in data:
        records.append({
            "name": country.get("name", {}).get("common"),
            "region": country.get("region"),
            "subregion": country.get("subregion"),
            "population": country.get("population"),
            "area": country.get("area")
        })
        
    df = pd.DataFrame(records)
    logger.info("Fetched %d countries", len(df))
    
    engine = create_engine(SQLALCHEMY_URL)
    with engine.begin() as conn:
        df.to_sql("rest_countries", conn, if_exists="replace", index=False)
        logger.info("Wrote rest_countreis to DB.")
        
if __name__ == "__main__":
    fetch_and_load_countries()
    