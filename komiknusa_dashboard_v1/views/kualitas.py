import streamlit as st
from core import *

def render():
    d = load(); dq = d["dq"]; k = d["kpi"]
    hero("TATA KELOLA DATA", "Kualitas Data", "Hasil pemeriksaan kualitas data pada proses ETL terakhir. Status WARN tidak menghentikan proses karena menunjukkan keterbatasan data sumber.")
    cnt = lambda s: sum(1 for r in dq if r["status"] == s)
    kpi_cards([("Aturan PASS", str(cnt("PASS")), "lolos pemeriksaan", GREEN, False),
               ("Aturan WARN", str(cnt("WARN")), "perlu dilaporkan", AMBER, True),
               ("Aturan FAIL", str(cnt("FAIL")), "gagal", RED, False),
               ("Score kosong", pct(k["pct_score_null"] / 100), "dari seluruh judul MAL", BLUE, False)])
    with st.container(border=True):
        panel_title("Hasil pemeriksaan kualitas data", "Sumber: mart.mv_data_quality")
        table(dq, [("dimension", "Dimensi", "text"), ("rule_name", "Aturan", "text"), ("rows_checked", "Diperiksa", "int"),
                   ("rows_failed", "Gagal", "int"), ("metric_pct", "Persen", "dec"), ("status", "Status", "badge"), ("action_taken", "Tindakan", "text")], 420)
    callout("Pencocokan manhwa MAL dengan Webtoon dilakukan berdasarkan judul yang dinormalisasi, sehingga hasilnya berupa estimasi. "
            "Sampel hasil pencocokan perlu ditinjau manual untuk menilai kemungkinan false positive.")
