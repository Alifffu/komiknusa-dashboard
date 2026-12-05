-- 01_ddl.sql : semua tabel (galaxy schema KomikNusa). Aman dijalankan ulang.
-- Dijalankan sebagai postgres, tetapi seluruh objek dimiliki etl_user.
SET ROLE etl_user;

-------------------------------------------------------------------------
-- LOG ETL (schema dw)
-------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dw.etl_run_log (
  run_id        BIGSERIAL PRIMARY KEY,
  started_at    TIMESTAMP NOT NULL DEFAULT now(),
  finished_at   TIMESTAMP,
  status        VARCHAR(12) NOT NULL DEFAULT 'RUNNING',   -- RUNNING / SUCCESS / FAILED
  current_stage VARCHAR(30),
  note          TEXT
);
CREATE TABLE IF NOT EXISTS dw.etl_error_log (
  error_id      BIGSERIAL PRIMARY KEY,
  run_id        BIGINT REFERENCES dw.etl_run_log(run_id),
  logged_at     TIMESTAMP NOT NULL DEFAULT now(),
  stage         VARCHAR(30) NOT NULL,
  error_type    VARCHAR(60) NOT NULL,
  message       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dw.etl_dq_log (
  dq_id         BIGSERIAL PRIMARY KEY,
  run_id        BIGINT REFERENCES dw.etl_run_log(run_id),
  logged_at     TIMESTAMP NOT NULL DEFAULT now(),
  dimension     VARCHAR(30) NOT NULL,       -- Kelengkapan, Keunikan, Validitas, ...
  rule_name     VARCHAR(120) NOT NULL,
  rows_checked  INTEGER,
  rows_failed   INTEGER,
  metric_pct    NUMERIC(6,2),
  status        VARCHAR(10) NOT NULL,       -- PASS / WARN / FAIL
  action_taken  VARCHAR(120)
);
CREATE TABLE IF NOT EXISTS dw.etl_validation_log (
  val_id        BIGSERIAL PRIMARY KEY,
  run_id        BIGINT REFERENCES dw.etl_run_log(run_id),
  logged_at     TIMESTAMP NOT NULL DEFAULT now(),
  check_name    VARCHAR(120) NOT NULL,
  source_value  NUMERIC,
  target_value  NUMERIC,
  status        VARCHAR(10) NOT NULL
);

-------------------------------------------------------------------------
-- STAGING (schema stg): data mentah apa adanya (teks) + kolom audit
-------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS stg.stg_mal_titles (
  id TEXT, title TEXT, item_type TEXT, score TEXT, scored_by TEXT, ranked TEXT,
  popularity TEXT, members TEXT, favorited TEXT, chapters TEXT, volumes TEXT,
  status TEXT, start_date TEXT, end_date TEXT, authors TEXT, serialization TEXT,
  genres TEXT, themes TEXT, demographic TEXT, in_webtoon TEXT, mal_link TEXT,
  load_ts TIMESTAMP DEFAULT now(), source_file TEXT, run_id BIGINT
);
CREATE TABLE IF NOT EXISTS stg.stg_mal_bridge (
  bridge_type TEXT, id TEXT, value TEXT,           -- genre / theme / demographic
  load_ts TIMESTAMP DEFAULT now(), source_file TEXT, run_id BIGINT
);
CREATE TABLE IF NOT EXISTS stg.stg_webtoon (
  title_id TEXT, title TEXT, genre TEXT, authors TEXT, weekdays TEXT, length TEXT,
  subscribers TEXT, rating TEXT, views TEXT, likes TEXT, status TEXT, synopsis TEXT,
  load_ts TIMESTAMP DEFAULT now(), source_file TEXT, run_id BIGINT
);

-------------------------------------------------------------------------
-- DIMENSI (schema dw)
-------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dw.dim_date (
  date_key  INTEGER PRIMARY KEY,                 -- YYYYMMDD; -1 = Unknown Date
  full_date DATE,
  month     SMALLINT, quarter SMALLINT, year SMALLINT, decade SMALLINT
);
CREATE TABLE IF NOT EXISTS dw.dim_title (
  title_key       SERIAL PRIMARY KEY,
  mal_id          INTEGER NOT NULL UNIQUE,
  title           VARCHAR(500) NOT NULL,
  item_type       VARCHAR(20),
  status          VARCHAR(30),
  serialization   VARCHAR(200),
  in_webtoon_flag BOOLEAN NOT NULL DEFAULT FALSE,
  mal_link        VARCHAR(300)
);
CREATE TABLE IF NOT EXISTS dw.dim_genre (
  genre_key  SERIAL PRIMARY KEY,
  genre_name VARCHAR(60) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS dw.dim_theme (
  theme_key  SERIAL PRIMARY KEY,
  theme_name VARCHAR(60) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS dw.dim_demographic (
  demographic_key  SERIAL PRIMARY KEY,
  demographic_name VARCHAR(30) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS dw.dim_author (
  author_key  SERIAL PRIMARY KEY,
  author_name VARCHAR(300) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS dw.dim_webtoon (
  webtoon_key      SERIAL PRIMARY KEY,
  webtoon_title_id INTEGER NOT NULL UNIQUE,
  title            VARCHAR(500) NOT NULL,
  status           VARCHAR(20),
  weekdays         VARCHAR(120),
  title_key        INTEGER REFERENCES dw.dim_title(title_key)   -- NULL bila tidak cocok dengan MAL
);

-------------------------------------------------------------------------
-- BRIDGE (many-to-many), PK komposit
-------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dw.bridge_title_genre (
  title_key INTEGER NOT NULL REFERENCES dw.dim_title(title_key),
  genre_key INTEGER NOT NULL REFERENCES dw.dim_genre(genre_key),
  PRIMARY KEY (title_key, genre_key)
);
CREATE TABLE IF NOT EXISTS dw.bridge_title_theme (
  title_key INTEGER NOT NULL REFERENCES dw.dim_title(title_key),
  theme_key INTEGER NOT NULL REFERENCES dw.dim_theme(theme_key),
  PRIMARY KEY (title_key, theme_key)
);
CREATE TABLE IF NOT EXISTS dw.bridge_title_demographic (
  title_key       INTEGER NOT NULL REFERENCES dw.dim_title(title_key),
  demographic_key INTEGER NOT NULL REFERENCES dw.dim_demographic(demographic_key),
  PRIMARY KEY (title_key, demographic_key)
);
CREATE TABLE IF NOT EXISTS dw.bridge_title_author (
  title_key  INTEGER NOT NULL REFERENCES dw.dim_title(title_key),
  author_key INTEGER NOT NULL REFERENCES dw.dim_author(author_key),
  PRIMARY KEY (title_key, author_key)
);

-------------------------------------------------------------------------
-- FAKTA
-------------------------------------------------------------------------
-- grain: satu baris per judul MAL
CREATE TABLE IF NOT EXISTS dw.fact_title_stats (
  stats_key      BIGSERIAL PRIMARY KEY,
  title_key      INTEGER NOT NULL REFERENCES dw.dim_title(title_key),
  start_date_key INTEGER NOT NULL REFERENCES dw.dim_date(date_key),
  end_date_key   INTEGER NOT NULL REFERENCES dw.dim_date(date_key),
  score NUMERIC(4,2), scored_by INTEGER, ranked INTEGER, popularity INTEGER,
  members INTEGER, favorited INTEGER, chapters INTEGER, volumes INTEGER
);
-- grain: satu baris per kombinasi genre x demografi
CREATE TABLE IF NOT EXISTS dw.fact_genre_demographic (
  genre_key       INTEGER NOT NULL REFERENCES dw.dim_genre(genre_key),
  demographic_key INTEGER NOT NULL REFERENCES dw.dim_demographic(demographic_key),
  title_count     INTEGER NOT NULL,
  total_members   BIGINT,
  total_favorited BIGINT,
  avg_score       NUMERIC(4,2),
  PRIMARY KEY (genre_key, demographic_key)
);
-- grain: satu baris per judul Webtoon
CREATE TABLE IF NOT EXISTS dw.fact_webtoon_stats (
  webtoon_stats_key  BIGSERIAL PRIMARY KEY,
  webtoon_key        INTEGER NOT NULL REFERENCES dw.dim_webtoon(webtoon_key),
  genre_key          INTEGER NOT NULL REFERENCES dw.dim_genre(genre_key),
  snapshot_date_key  INTEGER NOT NULL REFERENCES dw.dim_date(date_key),
  subscribers BIGINT, views BIGINT, likes BIGINT,
  episode_length_est INTEGER                      -- estimasi, belum terverifikasi
);

-- indeks pada foreign key
CREATE INDEX IF NOT EXISTS ix_fts_title  ON dw.fact_title_stats(title_key);
CREATE INDEX IF NOT EXISTS ix_fts_start  ON dw.fact_title_stats(start_date_key);
CREATE INDEX IF NOT EXISTS ix_fws_web    ON dw.fact_webtoon_stats(webtoon_key);
CREATE INDEX IF NOT EXISTS ix_fws_genre  ON dw.fact_webtoon_stats(genre_key);
CREATE INDEX IF NOT EXISTS ix_btg_genre  ON dw.bridge_title_genre(genre_key);
CREATE INDEX IF NOT EXISTS ix_btt_theme  ON dw.bridge_title_theme(theme_key);
CREATE INDEX IF NOT EXISTS ix_btd_demo   ON dw.bridge_title_demographic(demographic_key);
CREATE INDEX IF NOT EXISTS ix_bta_author ON dw.bridge_title_author(author_key);

RESET ROLE;
