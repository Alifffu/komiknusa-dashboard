-- 02_mart.sql : data mart (materialized view) untuk Power BI. Jalankan sekali; ETL me-refresh-nya.
-- Dijalankan sebagai postgres; objek dimiliki etl_user (agar ETL bisa REFRESH).
SET ROLE etl_user;

DROP MATERIALIZED VIEW IF EXISTS mart.mv_overview_kpi CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mart.mv_genre_demographic CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mart.mv_title_detail CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mart.mv_manhwa_candidate CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mart.mv_genre_platform CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mart.mv_webtoon_title CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mart.mv_data_quality CASCADE;

-- Pertanyaan 1: genre apa yang total members-nya tertinggi pada tiap demografi
CREATE MATERIALIZED VIEW mart.mv_genre_demographic AS
SELECT g.genre_name, d.demographic_name, f.title_count, f.total_members,
       f.total_favorited, f.avg_score,
       RANK() OVER (PARTITION BY d.demographic_name ORDER BY f.total_members DESC) AS rank_in_demographic
FROM dw.fact_genre_demographic f
JOIN dw.dim_genre g USING (genre_key)
JOIN dw.dim_demographic d USING (demographic_key);

-- Detail judul MAL (satu baris per judul) dengan genre/tema/demografi/penulis sebagai teks
CREATE MATERIALIZED VIEW mart.mv_title_detail AS
SELECT t.title_key, t.mal_id, t.title, t.item_type, t.status, t.serialization,
       t.in_webtoon_flag, t.mal_link,
       f.score, f.scored_by, f.ranked, f.popularity, f.members, f.favorited,
       f.chapters, f.volumes,
       ds.full_date AS start_date, ds.year AS start_year, ds.decade AS start_decade,
       (SELECT string_agg(g.genre_name, '; ' ORDER BY g.genre_name) FROM dw.bridge_title_genre b JOIN dw.dim_genre g USING (genre_key) WHERE b.title_key = t.title_key) AS genres,
       (SELECT string_agg(d.demographic_name, '; ' ORDER BY d.demographic_name) FROM dw.bridge_title_demographic b JOIN dw.dim_demographic d USING (demographic_key) WHERE b.title_key = t.title_key) AS demographics,
       (SELECT string_agg(h.theme_name, '; ' ORDER BY h.theme_name) FROM dw.bridge_title_theme b JOIN dw.dim_theme h USING (theme_key) WHERE b.title_key = t.title_key) AS themes
FROM dw.dim_title t
JOIN dw.fact_title_stats f USING (title_key)
JOIN dw.dim_date ds ON ds.date_key = f.start_date_key;

-- Pertanyaan 2 dan 3: manhwa MAL beserta popularitas di Webtoon
CREATE MATERIALIZED VIEW mart.mv_manhwa_candidate AS
SELECT t.title_key, t.mal_id, t.title, f.score, f.scored_by, f.members, f.favorited,
       t.in_webtoon_flag, w.webtoon_title_id, w.status AS webtoon_status,
       fw.subscribers AS webtoon_subscribers, fw.views AS webtoon_views, fw.likes AS webtoon_likes,
       (SELECT string_agg(g.genre_name, '; ' ORDER BY g.genre_name) FROM dw.bridge_title_genre b JOIN dw.dim_genre g USING (genre_key) WHERE b.title_key = t.title_key) AS genres,
       (SELECT string_agg(d.demographic_name, '; ' ORDER BY d.demographic_name) FROM dw.bridge_title_demographic b JOIN dw.dim_demographic d USING (demographic_key) WHERE b.title_key = t.title_key) AS demographics
FROM dw.dim_title t
JOIN dw.fact_title_stats f USING (title_key)
LEFT JOIN dw.dim_webtoon w ON w.title_key = t.title_key
LEFT JOIN dw.fact_webtoon_stats fw ON fw.webtoon_key = w.webtoon_key
WHERE t.item_type = 'Manhwa';

-- Pertanyaan 4: genre populer di MAL vs Webtoon (dim_genre bersama)
CREATE MATERIALIZED VIEW mart.mv_genre_platform AS
WITH mal AS (
  SELECT b.genre_key, COUNT(*) AS mal_titles, SUM(f.members) AS mal_members, AVG(f.score) AS mal_avg_score
  FROM dw.bridge_title_genre b JOIN dw.fact_title_stats f USING (title_key)
  GROUP BY b.genre_key),
wt AS (
  SELECT genre_key, COUNT(*) AS webtoon_titles, SUM(subscribers) AS webtoon_subscribers,
         SUM(views) AS webtoon_views, SUM(likes) AS webtoon_likes
  FROM dw.fact_webtoon_stats GROUP BY genre_key)
SELECT g.genre_name,
       COALESCE(mal.mal_titles,0) AS mal_titles, COALESCE(mal.mal_members,0) AS mal_members,
       ROUND(mal.mal_avg_score,2) AS mal_avg_score,
       COALESCE(wt.webtoon_titles,0) AS webtoon_titles, COALESCE(wt.webtoon_subscribers,0) AS webtoon_subscribers,
       COALESCE(wt.webtoon_views,0) AS webtoon_views, COALESCE(wt.webtoon_likes,0) AS webtoon_likes,
       RANK() OVER (ORDER BY COALESCE(mal.mal_members,0) DESC) AS rank_mal,
       RANK() OVER (ORDER BY COALESCE(wt.webtoon_subscribers,0) DESC) AS rank_webtoon
FROM dw.dim_genre g
LEFT JOIN mal USING (genre_key)
LEFT JOIN wt USING (genre_key);

-- Detail judul Webtoon
CREATE MATERIALIZED VIEW mart.mv_webtoon_title AS
SELECT w.webtoon_key, w.webtoon_title_id, w.title, w.status, w.weekdays,
       g.genre_name, f.subscribers, f.views, f.likes, f.episode_length_est,
       (w.title_key IS NOT NULL) AS matched_in_mal, t.mal_id, t.item_type AS mal_item_type
FROM dw.dim_webtoon w
JOIN dw.fact_webtoon_stats f USING (webtoon_key)
JOIN dw.dim_genre g USING (genre_key)
LEFT JOIN dw.dim_title t ON t.title_key = w.title_key;

-- Kartu KPI (satu baris)
CREATE MATERIALIZED VIEW mart.mv_overview_kpi AS
SELECT
  (SELECT COUNT(*) FROM dw.dim_title)                                   AS total_titles,
  (SELECT COUNT(*) FROM dw.dim_title WHERE item_type = 'Manhwa')        AS total_manhwa,
  (SELECT COUNT(*) FROM dw.dim_webtoon)                                 AS total_webtoon,
  (SELECT COUNT(*) FROM dw.dim_title WHERE in_webtoon_flag)             AS manhwa_in_webtoon,
  (SELECT ROUND(AVG(score),2) FROM dw.fact_title_stats)                 AS avg_score,
  (SELECT SUM(members) FROM dw.fact_title_stats)                        AS total_members,
  (SELECT ROUND(100.0*COUNT(*) FILTER (WHERE score IS NULL)/NULLIF(COUNT(*),0),1) FROM dw.fact_title_stats) AS pct_score_null;

-- Kualitas data terakhir (dari log ETL)
CREATE MATERIALIZED VIEW mart.mv_data_quality AS
SELECT dimension, rule_name, rows_checked, rows_failed, metric_pct, status, action_taken, logged_at
FROM dw.etl_dq_log
WHERE run_id = (SELECT MAX(run_id) FROM dw.etl_dq_log);

GRANT SELECT ON ALL TABLES IN SCHEMA mart TO bi_reader;
RESET ROLE;
