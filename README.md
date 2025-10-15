# Sales ETL — Day 2 (APIs & Paginated ETL)

This Day-2 project demonstrates building ETL pipelines that extract from public REST APIs (paginated and simple), transform into DataFrames, and load into PostgreSQL.

# Files
- `advanced_etl.py` — paginated Cat Facts ETL with retry & scheduling.
- `paginated_api.py` — paginated POST query (SpaceX launches).
- `rest_countries.py` — simple GET and transform (Rest Countries).
- `.env.example` — copy to `.env` locally (do **not** commit `.env`).
- `.gitignore` — ignore `.env` and other local files.
- `requirements.txt` — dependencies.

# Setup

1. Clone repo and open in VS Code.
2. Copy `.env.example` → `.env` and set values:
