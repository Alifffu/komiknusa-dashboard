-- Informasi waktu pembaruan data terakhir untuk dashboard (waktu Makassar / WITA).
-- Waktu pada dw.etl_run_log disimpan tanpa zona; ditafsirkan memakai TimeZone sesi yang sama dengan saat ETL ditulis.
CREATE OR REPLACE VIEW mart.v_etl_terakhir AS
SELECT run_id,
       (finished_at AT TIME ZONE current_setting('TimeZone')) AT TIME ZONE 'Asia/Makassar' AS diperbarui_wita
FROM dw.etl_run_log
WHERE status = 'SUCCESS'
ORDER BY finished_at DESC
LIMIT 1;
GRANT SELECT ON mart.v_etl_terakhir TO bi_reader;
