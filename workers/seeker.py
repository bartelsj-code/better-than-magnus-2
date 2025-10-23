# workers/seeker.py
from datetime import datetime, timezone
from infra.db import get_conn
from infra.chess_api_client import SeekerHTTP, fetch_player_profile
from data.players import upsert_player
from typing import Iterable
from psycopg.rows import dict_row
from infra.chess_api_client import fetch_archive_list, fetch_month_games 
from psycopg import sql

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


def _get_or_create_player_id(cur, handle: str) -> int:
    handle = handle.lower()
    cur.execute(
        "INSERT INTO players(handle, is_valid) VALUES (%s, TRUE) "
        "ON CONFLICT (handle) DO NOTHING RETURNING id;",
        (handle,),
    )
    if cur.rowcount:
        return cur.fetchone()["id"]
    cur.execute("SELECT id FROM players WHERE handle = %s;", (handle,))
    return cur.fetchone()["id"]

def upsert_game(cur, g) -> None:
    """g should have: game_id, white, black, result, rated, rules, speed, time_control, end_time (dt or None)"""
    white_id = _get_or_create_player_id(cur, g.white)
    black_id = _get_or_create_player_id(cur, g.black)
    cur.execute(
        """
        INSERT INTO games (game_id, white_id, black_id, result, rated, ruleset, speed, time_control, end_time)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (game_id) DO NOTHING;
        """,
        (
            g.game_id,
            white_id,
            black_id,
            g.result,                 # '1-0' | '0-1' | '1/2-1/2'
            bool(g.rated),
            g.rules,                  # e.g. 'chess' or 'chess960'
            g.speed,                  # 'bullet'|'blitz'|'rapid'|'daily'
            g.time_control or "",
            g.end_time,               # datetime or None
        ),
    )

def crawl_month(handle: str, year: int, month: int, *, limit=None) -> int:
    """Fetch one month’s games for handle and insert them. Returns inserted count (best effort)."""
    from infra.chess_api_client import SeekerHTTP  # import here to avoid circulars
    http = SeekerHTTP(user_agent="BTM/0.1 (dev)")
    games = fetch_month_games(http, handle, year, month)
    if limit is not None:
        games = games[:limit]
    inserted = 0
    with get_conn() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            for g in games:
                # ensure end_time is a datetime (client can also provide it already)
                if getattr(g, "end_time", None) is None and hasattr(g, "end_epoch"):
                    g.end_time = datetime.fromtimestamp(g.end_epoch, tz=timezone.utc)
                upsert_game(cur, g)
                inserted += 1
        conn.commit()
    return inserted

def crawl_archives(handle: str, *, recent_n: int | None = 2) -> dict:
    """Fetch archive list, then pull recent_n months (or all if None)."""
    from infra.chess_api_client import SeekerHTTP
    http = SeekerHTTP(user_agent="BTM/0.1 (dev)")
    out = fetch_archive_list(http, handle)  # {'months': [(YYYY,MM), ...], ...}
    yms = [f"{y:04d}/{m:02d}" for (y, m) in out.get("months", [])]
    if recent_n:
        yms = yms[-recent_n:]
    total = 0
    for ym in yms:
        y, m = map(int, ym.split("/"))
        total += crawl_month(handle, y, m)
    return {"months": len(yms), "games_seen": total}