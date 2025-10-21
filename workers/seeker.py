# workers/seeker.py
from datetime import datetime, timezone
from infra.db import get_conn
from infra.chess_api_client import SeekerHTTP, fetch_player_profile
from data.players import upsert_player

http = SeekerHTTP("BetterThanMagnus/0.5 (+contact: you@example.com)")

def ensure_player(handle: str) -> int:
    info = fetch_player_profile(http, handle)
    is_valid = info["is_valid"]
    profile = info["profile"] or {}
    last_seen = profile.get("last_online")
    last_seen_at = (
        datetime.fromtimestamp(last_seen, tz=timezone.utc)
        if isinstance(last_seen, (int, float))
        else None
    )
    with get_conn() as conn:
        pid = upsert_player(conn, handle, is_valid=is_valid, last_seen_at=last_seen_at)
        conn.commit()
        return pid
