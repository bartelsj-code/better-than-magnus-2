CREATE EXTENSION IF NOT EXISTS citext;

CREATE TABLE IF NOT EXISTS players (
    id          BIGSERIAL PRIMARY KEY,
    handle      CITEXT UNIQUE NOT NULL,
    is_valid    BOOLEAN NOT NULL DEFAULT FALSE,
    last_seen_at    TIMESTAMPTZ

);

CREATE TABLE IF NOT EXISTS edges_recent (
    src_id    BIGINT NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    dst_id    BIGINT NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    game_date DATE   NOT NULL,
    PRIMARY KEY (src_id, dst_id, game_date)
);

CREATE INDEX IF NOT EXISTS edges_recent_src_idx ON edges_recent (src_id, game_date DESC);
CREATE INDEX IF NOT EXISTS edges_recent_dst_idx ON edges_recent (dst_id, game_date DESC);


CREATE TABLE IF NOT EXISTS api_archives (
  player_id     BIGINT NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  ym            CHAR(7) NOT NULL,  -- 'YYYY-MM'
  etag          TEXT,
  last_modified TEXT,
  checked_at    TIMESTAMPTZ DEFAULT now(),
  PRIMARY KEY (player_id, ym)
);