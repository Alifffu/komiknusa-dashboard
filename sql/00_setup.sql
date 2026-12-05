-- 00_setup.sql : schema dan role (RBAC). Jalankan SEKALI sebagai user postgres.
-- Ganti password sebelum dijalankan. Kalau sudah pernah dijalankan, lewati file ini.
CREATE SCHEMA IF NOT EXISTS stg;
CREATE SCHEMA IF NOT EXISTS dw;
CREATE SCHEMA IF NOT EXISTS mart;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'etl_user') THEN
    CREATE ROLE etl_user LOGIN PASSWORD 'ganti_password_etl';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'bi_reader') THEN
    CREATE ROLE bi_reader LOGIN PASSWORD 'ganti_password_bi';
  END IF;
END $$;

-- Agar admin boleh SET ROLE etl_user (diperlukan pada PostgreSQL 16+ di layanan cloud)
GRANT etl_user TO CURRENT_USER WITH SET TRUE;
GRANT ALL ON SCHEMA stg, dw, mart TO etl_user;   -- ETL: baca/tulis semua schema
GRANT USAGE ON SCHEMA mart TO bi_reader;         -- BI: hanya schema mart
