ALTER TABLE games
  ADD COLUMN IF NOT EXISTS end_time TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS rated BOOLEAN,
  ADD COLUMN IF NOT EXISTS ruleset TEXT,
  ADD COLUMN IF NOT EXISTS speed TEXT,
  ADD COLUMN IF NOT EXISTS time_control TEXT;

CREATE INDEX IF NOT EXISTS games_end_time_idx   ON games(end_time);
CREATE INDEX IF NOT EXISTS games_speed_idx      ON games(speed);
CREATE INDEX IF NOT EXISTS games_rated_idx      ON games(rated);
CREATE INDEX IF NOT EXISTS games_ruleset_idx    ON games(ruleset);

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
    g.game_id,
    g.end_time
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
    g.game_id,
    g.end_time
FROM games g;
