from fastapi import FastAPI
import psycopg
import redis.asyncio as redis
from .btm_api.settings import Settings

settings = Settings()
app = FastAPI()

@app.get("/health")
async def health():
    # Postgres check
    try:
        async with await psycopg.AsyncConnection.connect(settings.DATABASE_URL) as conn:
            async with conn.cursor() as cur:
                await cur.execute("SELECT 1;")
                await cur.fetchone()
        db_ok = True
    except Exception:
        db_ok = False

    # Redis check
    try:
        r = redis.from_url(settings.REDIS_URL, decode_responses=True)
        redis_ok = await r.ping()
    except Exception:
        redis_ok = False

    return {"ok": bool(db_ok and redis_ok), "postgres": db_ok, "redis": bool(redis_ok)}
