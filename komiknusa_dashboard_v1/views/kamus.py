import streamlit as st
from core import *

KPI = [
    {"k": "Total Judul MAL", "d": "Jumlah judul manga dan manhwa pada data MyAnimeList.", "s": "mart.mv_overview_kpi"},
    {"k": "Total Manhwa", "d": "Jumlah judul bertipe manhwa; menjadi populasi kandidat lisensi.", "s": "mart.mv_overview_kpi"},
    {"k": "Manhwa di Webtoon", "d": "Manhwa MAL yang judulnya cocok dengan Webtoon Originals (estimasi).", "s": "mart.mv_manhwa_candidate"},
    {"k": "Rata-rata Score", "d": "Rata-rata score MAL pada judul yang memiliki score.", "s": "mart.mv_overview_kpi"},
    {"k": "Total Members", "d": "Jumlah pembaca yang menambahkan judul ke daftar mereka di MAL.", "s": "mart.mv_genre_demographic"},
    {"k": "Porsi genre", "d": "Total members (MAL) atau subscriber (Webtoon) suatu genre dibagi totalnya.", "s": "mart.mv_genre_platform"},
    {"k": "Selisih porsi", "d": "Porsi Webtoon dikurangi porsi MAL; positif berarti genre lebih kuat di Webtoon.", "s": "mart.mv_genre_platform"},
]
VIEWS = [
    {"v": "mv_overview_kpi", "d": "Ringkasan angka utama", "g": "1 baris"},
    {"v": "mv_genre_demographic", "d": "Ukuran popularitas per genre dan demografi, beserta peringkat", "g": "genre x demografi"},
    {"v": "mv_genre_platform", "d": "Perbandingan genre pada MAL dan Webtoon", "g": "1 baris per genre"},
    {"v": "mv_manhwa_candidate", "d": "Manhwa MAL dan statistik Webtoon-nya", "g": "1 baris per manhwa"},
    {"v": "mv_title_detail", "d": "Detail seluruh judul MAL", "g": "1 baris per judul"},
    {"v": "mv_webtoon_title", "d": "Detail judul Webtoon", "g": "1 baris per judul"},
    {"v": "mv_data_quality", "d": "Hasil pemeriksaan kualitas data", "g": "1 baris per aturan"},
]

def render():
    hero("INFORMASI", "Kamus KPI dan Data", "Definisi indikator yang tampil pada dashboard dan sumber datanya di data mart.")
    with st.container(border=True):
        panel_title("Definisi KPI")
        table(KPI, [("k", "Indikator", "text"), ("d", "Definisi", "text"), ("s", "Sumber", "text")], 420)
    with st.container(border=True):
        panel_title("Daftar view pada skema mart", "Dashboard hanya membaca skema ini")
        table(VIEWS, [("v", "View", "text"), ("d", "Isi", "text"), ("g", "Grain", "text")], 420)
    callout("Alur data: sumber Excel masuk ke skema <b>stg</b>, dibersihkan dan dimodelkan di skema <b>dw</b> (skema galaksi), lalu disajikan "
            "ke dashboard melalui skema <b>mart</b>. Akses dashboard memakai role <b>bi_reader</b> yang hanya boleh SELECT pada mart.")
