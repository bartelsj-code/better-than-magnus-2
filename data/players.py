# data/players.py
from typing import Optional
from datetime import datetime
from psycopg import Connection

def upsert_player(conn: Connection, handle: str, *, is_valid: Optional[bool], last_seen_at: Optional[datetime]) -> int:
    """
    Idempotently create/update a player by handle and return player_id.
    - handle is case-insensitive (CITEXT in schema).
    - is_valid: True if account not closed, False if closed, None if unknown (leave as-is).
    - last_seen_at: if provided, updates to the greatest known value.
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO players (handle, is_valid, last_seen_at)
            VALUES (LOWER(%s), %s, %s)
            ON CONFLICT (handle) DO UPDATE
            SET
              -- only overwrite is_valid when we have a definite value
              is_valid = COALESCE(EXCLUDED.is_valid, players.is_valid),
              -- keep the freshest timestamp if provided
              last_seen_at = GREATEST(COALESCE(players.last_seen_at, '-infinity'),
                                      COALESCE(EXCLUDED.last_seen_at, '-infinity'))
            RETURNING id;
            """,
            (handle, is_valid, last_seen_at)
        )
        (player_id,) = cur.fetchone()
        return player_id
