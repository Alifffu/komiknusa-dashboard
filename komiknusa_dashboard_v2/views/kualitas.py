import streamlit as st
from core import *

def render():
    d = load()
    dq = d["dq"]
    k = d["kpi"]

    hero(
        "Tata Kelola dan Audit ETL",
        "Pemantauan Kualitas Data",
        "Hasil pemeriksaan otomatis kelengkapan, konsistensi, dan pencocokan entitas pada pipeline data warehouse KomikNusa.",
    )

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
        )

    callout(
        "<b>Catatan Pencocokan Judul Lintas Platform (MAL × Webtoon):</b> pencocokan judul antara MyAnimeList dan Webtoon Originals dilakukan dengan "
        "normalisasi teks judul sehingga hasilnya berupa estimasi. Tim akuisisi disarankan memverifikasi judul kandidat secara manual sebelum kontrak lisensi."
    )
