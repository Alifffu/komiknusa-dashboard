import streamlit as st
from core import *

KPI = [
    {"k": "Total Judul (MAL)", "d": "Jumlah judul manga dan manhwa pada data MyAnimeList.", "s": "MAL"},
    {"k": "Total Manhwa (MAL)", "d": "Jumlah judul bertipe manhwa; menjadi populasi kandidat lisensi.", "s": "MAL"},
    {"k": "Total Members (MAL)", "d": "Jumlah pengguna MAL yang menambahkan judul ke daftar mereka.", "s": "MAL"},
    {"k": "Rata-rata Score (MAL)", "d": "Rerata score pengguna (0 sampai 10) dengan mengabaikan nilai kosong.", "s": "MAL"},
    {"k": "Manhwa di Webtoon (MAL × Webtoon)", "d": "Manhwa MAL yang judulnya cocok dengan Webtoon Originals (estimasi).", "s": "MAL + Webtoon"},
    {"k": "Subscriber (Webtoon)", "d": "Total pelanggan pada halaman seri Webtoon Originals.", "s": "Webtoon"},
    {"k": "Porsi Genre (MAL vs Webtoon)", "d": "Total members (MAL) atau subscriber (Webtoon) suatu genre dibagi totalnya.", "s": "MAL + Webtoon"},
    {"k": "Selisih Porsi (Webtoon - MAL)", "d": "Porsi Webtoon dikurangi porsi MAL; positif berarti genre lebih kuat di Webtoon.", "s": "MAL + Webtoon"},
]

VIEWS = [
    {"v": "mv_overview_kpi", "d": "Ringkasan angka utama", "g": "1 baris"},
    {"v": "mv_genre_demographic", "d": "Popularitas per genre dan demografi, beserta peringkat", "g": "Genre x Demografi"},
    {"v": "mv_genre_platform", "d": "Perbandingan genre pada MAL dan Webtoon", "g": "1 baris / genre"},
    {"v": "mv_manhwa_candidate", "d": "Manhwa MAL dan statistik Webtoon-nya", "g": "1 baris / manhwa"},
    {"v": "mv_title_detail", "d": "Detail seluruh judul MAL", "g": "1 baris / judul"},
    {"v": "mv_webtoon_title", "d": "Detail judul Webtoon", "g": "1 baris / judul"},
    {"v": "mv_data_quality", "d": "Hasil pemeriksaan kualitas data", "g": "1 baris / aturan"},
]

def render():
    d = load()
    dq = d["dq"]
    k = d["kpi"]

    hero(
        "Tata Kelola, Kualitas & Kamus Data",
        "Kualitas Data dan Kamus KPI",
        "Pemantauan otomatis kelengkapan data ETL serta referensi definisi indikator dan view pada data mart PostgreSQL KomikNusa.",
    )

    tab1, tab2 = st.tabs(["Kualitas Data", "Kamus KPI & Data Mart"])

    with tab1:
        cnt = lambda s: sum(1 for r in dq if r["status"] == s)
        tot = max(len(dq), 1)
        kpi_cards([
            ("Aturan PASS (Data Mart)", str(cnt("PASS")), f"{pct(cnt('PASS')/tot)} pemeriksaan lolos", GREEN, False),
            ("Aturan WARN (Data Mart)", str(cnt("WARN")), "Perlu perhatian tim data", AMBER, True),
            ("Aturan FAIL (Data Mart)", str(cnt("FAIL")), "Tidak ada kegagalan kritis" if cnt("FAIL") == 0 else "Perlu tindakan segera", RED, False),
            ("Score Kosong (MAL)", pct(k["pct_score_null"] / 100), "Dari seluruh judul katalog MAL", BLUE, False),
        ])
        with st.container(border=True):
            panel_title("Hasil Pemeriksaan Kualitas Data (Staging & Data Mart)", "Audit baris pada lapisan staging dan data warehouse")
            table(
                dq,
                [
                    ("dimension", "Dimensi", "text"),
                    ("rule_name", "Aturan Pemeriksaan", "text"),
                    ("rows_checked", "Baris Diperiksa", "int"),
                    ("rows_failed", "Baris Gagal", "int"),
                    ("metric_pct", "Persentase (%)", "dec"),
                    ("status", "Status", "badge"),
                    ("action_taken", "Tindakan", "text"),
                ],
                460,
                csv_name="kualitas_data.csv",
            )
        callout(
            "<b>Catatan Pencocokan Judul Lintas Platform (MAL × Webtoon):</b> pencocokan judul antara MyAnimeList dan Webtoon Originals dilakukan dengan "
            "normalisasi teks judul sehingga hasilnya berupa estimasi. Tim akuisisi disarankan memverifikasi judul kandidat secara manual sebelum kontrak lisensi."
        )

    with tab2:
        with st.container(border=True):
            panel_title("Alur Data Warehouse (stg, dw, mart)", "Tiga lapisan pemrosesan ETL di PostgreSQL sebelum ditampilkan di dashboard")
            st.markdown(
                '<div class="flow">'
                '<div class="step"><span class="num">1</span><h4>stg (Staging)</h4><small>Ekstraksi mentah</small><p>Menampung data mentah dari MyAnimeList dan Webtoon Originals tanpa mengubah struktur asli.</p></div>'
                '<div class="step"><span class="num">2</span><h4>dw (Data Warehouse)</h4><small>Pembersihan dan relasi</small><p>Normalisasi judul, tabel dimensi dan bridge, serta pencocokan lintas platform dalam skema galaksi.</p></div>'
                '<div class="step"><span class="num">3</span><h4>mart (Data Mart)</h4><small>Agregasi siap baca</small><p>Materialized view teragregasi yang dibaca langsung oleh setiap halaman dashboard KomikNusa.</p></div>'
                '</div>',
                unsafe_allow_html=True,
            )
        with st.container(border=True):
            panel_title("Definisi KPI dan Sumber Data", "Standar perhitungan metrik utama di seluruh halaman")
            table(KPI, [("k", "Indikator", "text"), ("d", "Definisi", "text"), ("s", "Sumber Data", "center")], 460, csv_name="kamus_kpi.csv")
        with st.container(border=True):
            panel_title("Daftar View pada Data Mart PostgreSQL", "View PostgreSQL dan tingkat granularitasnya (dashboard hanya membaca skema mart)")
            table(VIEWS, [("v", "Nama View", "text"), ("d", "Isi Ringkas", "text"), ("g", "Grain", "text")], 460, csv_name="daftar_view_mart.csv")
