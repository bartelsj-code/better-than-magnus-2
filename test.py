# test.py
from workers.seeker import ensure_player, crawl_archives

if __name__ == "__main__":
    ensure_player("bartelsj")
    stats = crawl_archives("bartelsj", recent_n=20)  # only last 2 months for speed
    print("Ingested:", stats)

    # Show some edges via the view
    import psycopg
    from infra.db import get_conn
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*) FROM edges_all WHERE outcome='win';
        """)
        print("Win edges:", cur.fetchone()[0])


from infra.db import get_conn

with get_conn() as conn, conn.cursor() as cur:
    cur.execute("SELECT COUNT(*) FROM players;")
    print("players:", cur.fetchone()[0])

    cur.execute("SELECT COUNT(*) FROM games;")
    print("games:", cur.fetchone()[0])

    # edges_all is a VIEW over games; this tells us how many directed edges exist by outcome
    cur.execute("""
        SELECT outcome, COUNT(*)
        FROM edges_all
        GROUP BY outcome
        ORDER BY outcome;
    """)
    rows = cur.fetchall()
    print("edges_all by outcome:", rows)

    # peek a few concrete edges with handles to prove join integrity
    cur.execute("""
        SELECT pw.handle AS winner, pl.handle AS loser, e.game_id
        FROM edges_all e
        JOIN players pw ON pw.id = e.src_id
        JOIN players pl ON pl.id = e.dst_id
        WHERE e.outcome = 'win'
        LIMIT 10;
    """)
    for winner, loser, game_id in cur.fetchall():
        print("win:", winner, "→", loser, "|", game_id)
