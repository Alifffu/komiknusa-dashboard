# KomikNusa: Data Warehouse dan Dashboard Akuisisi Konten

Proyek UAS Business Intelligence (jalur MTI). KomikNusa adalah platform komik berbayar per chapter (perusahaan fiktif) yang perlu memutuskan manhwa mana yang dilisensi. Proyek ini membangun data warehouse dari data MyAnimeList dan Webtoon Originals, lalu menyajikannya dalam dashboard untuk tim akuisisi konten.

- Dashboard (Streamlit): https://komiknusa-dashboard-v2.streamlit.app/
- Kuesioner SUS v1: https://docs.google.com/forms/d/e/1FAIpQLSchFzIl8a86WfH8nUfk2FodLRFWfxHswDV-eMkQ7EDQY_SSQw/viewform
- Kuesioner SUS v2: https://docs.google.com/forms/d/e/1FAIpQLSezjs31QNznX0Ucc-xNgvkVytnW5T5R-c1DWsvHXg0f1nb2Qw/viewform

## Arsitektur

Excel (MAL 13.177 judul, Webtoon 2.187 judul) -> `stg` (Bronze) -> `dw` (Silver, galaxy schema, SCD tipe 1) -> `mart` (Gold, materialized view) -> Dashboard Streamlit.

- Database: PostgreSQL 17 di Neon (cloud).
- ETL: Python 3.11 (extract, 13 aturan transformasi, load, refresh mart, 24 validasi). Hasil validasi terakhir: 24 PASS, 0 FAIL (`docs/validasi_etl_20261202.txt`).
- RBAC: `etl_user` (semua skema) dan `bi_reader` (hanya SELECT pada skema `mart`). Dashboard memakai `bi_reader`.

## Struktur repositori

| Lokasi | Isi |
|---|---|
| `etl/` | `etl.py`, `init_db.py` (membaca SQL dari folder `sql/` di root), `requirements.txt`, `.env.example`, `run_etl.bat` |
| `sql/` | `00_setup.sql` (skema dan role), `01_ddl.sql` (tabel), `02_mart.sql` (data mart), `03_info_etl.sql` (waktu pembaruan data) |
| `data/raw/` | Dua file Excel sumber (MAL dan Webtoon Originals) |
| `komiknusa_dashboard_v1/` | Dashboard versi 1 (sebelum evaluasi SUS) |
| `komiknusa_dashboard_v2/` | Dashboard versi 2 (setelah perbaikan berdasarkan SUS) |
| `docs/` | Hasil validasi ETL dan kamus data |
| `docs/mti/` | Skrip pembuat kuesioner SUS (Google Apps Script) dan hasil SUS v1 & v2 |
| `.streamlit/config.toml` | Pengaturan tema (satu tema terang) |

## Menjalankan ETL

1. Salin `etl/.env.example` menjadi `etl/.env`, lalu isi host, user, dan password database. File `.env` tidak boleh di-commit.
2. `python -m pip install -r etl/requirements.txt`
3. `python etl/init_db.py` (membuat skema, tabel, dan data mart; sekali saja)
4. `python etl/etl.py` (menjalankan ETL dan validasi)

## Menjalankan dashboard

Isi koneksi `bi_reader` pada `.streamlit/secrets.toml` (lihat `secrets.toml.example`), lalu jalankan `python -m streamlit run komiknusa_dashboard_v2/app.py`. Di Streamlit Community Cloud, isi kredensial melalui menu Secrets.

## Evaluasi SUS

Dashboard v1 diuji pada 20 responden dengan skor SUS rata-rata 63,4 (kategori marginal). Temuan utama: kontras sidebar, navigasi kurang menonjol, sumber data pada KPI tidak jelas, dan detail judul sulit dibuka. Setelah perbaikan pada dashboard v2, evaluasi ulang pada 20 responden berpasangan menghasilkan skor SUS rata-rata 79,5 (kategori acceptable, naik 16,1 poin).
