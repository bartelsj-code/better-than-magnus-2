# infra/db.py
import os
import psycopg

# DEFAULT_DSN = "postgresql://appuser:apppass@127.0.0.1:5432/btm"

def get_conn():
    dsn = os.getenv("DATABASE_URL")#, DEFAULT_DSN)
    try:
        return psycopg.connect(dsn, autocommit=False)
    except Exception as e:
        # Optional: make failures obvious
        raise RuntimeError(f"Failed to connect to Postgres with DSN '{dsn}': {e}")
