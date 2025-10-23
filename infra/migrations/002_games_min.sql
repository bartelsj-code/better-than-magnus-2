DROP VIEW IF EXISTS edges_all CASCADE;



CREATE TABLE IF NOT EXISTS games (
    game_id      TEXT PRIMARY KEY,
    white_id     BIGINT NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    black_id     BIGINT NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    result       CHAR(7) NOT NULL,   -- '1-0' | '0-1' | '1/2-1/2'
    rated        BOOLEAN,
    ruleset      TEXT,               -- 'chess', 'chess960', etc.
    speed        TEXT,               -- 'bullet', 'blitz', 'rapid', 'daily'
    time_control TEXT                      -- optional PGN
);

CREATE INDEX IF NOT EXISTS games_white_idx ON games (white_id);
CREATE INDEX IF NOT EXISTS games_black_idx ON games (black_id);
CREATE INDEX IF NOT EXISTS games_result_idx ON games (result);

CREATE OR REPLACE VIEW edges_all AS
SELECT
    g.white_id AS src_id,
    g.black_id AS dst_id,
    CASE
        WHEN g.result = '1-0'       THEN 'win'
        WHEN g.result = '0-1'       THEN 'loss'
        WHEN g.result = '1/2-1/2'   THEN 'draw'
    END AS outcome,
    g.rated,
    g.ruleset,
    g.speed,
    g.time_control,
    g.game_id
FROM games g
UNION ALL
SELECT
    g.black_id AS src_id,
    g.white_id AS dst_id,
    CASE
        WHEN g.result = '0-1'       THEN 'win'
        WHEN g.result = '1-0'       THEN 'loss'
        WHEN g.result = '1/2-1/2'   THEN 'draw'
    END AS outcome,
    g.rated,
    g.ruleset,
    g.speed,
    g.time_control,
    g.game_id
FROM games g;