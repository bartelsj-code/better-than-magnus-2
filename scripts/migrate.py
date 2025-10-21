# scripts/migrate.py
import sys, pathlib

# Ensure project root is on sys.path (…/better-than-magnus)
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import psycopg
from api.btm_api.settings import Settings

def main():
    settings = Settings()
    mig_dir = ROOT / "infra" / "migrations"
    files = sorted(mig_dir.glob("*.sql"))
    with psycopg.connect(settings.DATABASE_URL, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS citext;")
            for f in files:
                cur.execute(f.read_text())
                print(f"✅ applied {f.name}")

if __name__ == "__main__":
    main()
