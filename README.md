# Better Than Magnus

Temporary README.


quick start:

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

set -a; source .env; set +a
python scripts/migrate.py
python test.py
uvicorn api.main:app --reload
