# Kamus Data Mart KomikNusa

Dashboard hanya membaca skema `mart` (role `bi_reader`). Genre pada kolom `genres` dipisahkan tanda "; ".

| View | Isi | Grain |
|---|---|---|
| `mv_overview_kpi` | KPI ringkas: total judul, manhwa, webtoon, rata-rata score, total members | 1 baris |
| `mv_title_detail` | Detail setiap judul MAL (score, members, genre, demografi, tema) | 1 baris per judul |
| `mv_genre_demographic` | Total members, favorit, dan rata-rata score per genre dan demografi | genre x demografi |
| `mv_genre_platform` | Perbandingan genre pada MAL dan Webtoon beserta peringkat | 1 baris per genre |
| `mv_manhwa_candidate` | Kandidat manhwa dengan statistik MAL dan Webtoon | 1 baris per manhwa |
| `mv_webtoon_title` | Statistik judul Webtoon Originals | 1 baris per judul Webtoon |
| `mv_data_quality` | Hasil pemeriksaan kualitas data (PASS/WARN/FAIL) | 1 baris per aturan |
| `v_etl_terakhir` | Waktu ETL sukses terakhir (WITA) | 1 baris |
