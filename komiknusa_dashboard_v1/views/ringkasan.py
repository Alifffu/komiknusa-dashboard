import streamlit as st
from core import *

def render():
    d = load(); k = d["kpi"]; gp = d["gp"]
    hero("RINGKASAN EKSEKUTIF", "Pasar Komik dan Peluang Lisensi Manhwa",
         "Untuk tim akuisisi KomikNusa. Menjawab genre dan demografi mana yang paling diminati, serta manhwa mana yang layak dilisensi.")
    kpi_cards([
        ("Total Judul MAL", n(k["total_titles"]), "manga dan manhwa", BLUE, False),
        ("Total Manhwa", n(k["total_manhwa"]), "kandidat lisensi", BLUE_MID, False),
        ("Manhwa di Webtoon", n(k["manhwa_in_webtoon"]), f"{pct(k['manhwa_in_webtoon']/k['total_manhwa'])} dari manhwa", ACCENT, True),
        ("Rata-rata Score", dec(k["avg_score"]), f"{pct(k['pct_score_null']/100)} judul belum punya score", GREEN, False),
        ("Total Members", compact(k["total_members"]), "pembaca terdaftar di MAL", AMBER, False),
    ])
    top_mal = max(gp, key=lambda r: r["mal_members"] or 0)
    top_wt = max(gp, key=lambda r: r["webtoon_subscribers"] or 0)
    callout(f"<b>{top_mal['genre_name']}</b> adalah genre terpopuler di MAL ({compact(top_mal['mal_members'])} members), "
            f"sedangkan di Webtoon genre dengan subscriber terbanyak adalah <b>{top_wt['genre_name']}</b> ({compact(top_wt['webtoon_subscribers'])} subscriber).")

    c1, c2 = st.columns([1.15, 1])
    with c1, st.container(border=True):
        sel = st.segmented_control("Ukuran", ["Members", "Jumlah judul"], default="Members", key="rk_metric", label_visibility="collapsed")
        key, lab = ("mal_members", "members") if sel != "Jumlah judul" else ("mal_titles", "judul")
        panel_title("10 genre teratas di MAL", f"Berdasarkan total {lab}")
        top = sorted(gp, key=lambda r: r[key] or 0, reverse=True)[:10]
        st.plotly_chart(hbar([r["genre_name"] for r in top], [r[key] for r in top], 360), width="stretch")
    with c2, st.container(border=True):
        panel_title("Kandidat manhwa teratas", "Ada di Webtoon, urut members")
        cand = sorted([x for x in d["cand"] if x["in_webtoon_flag"]], key=lambda x: x["members"] or 0, reverse=True)[:7]
        table(cand, [("title", "Judul", "text"), ("score", "Score", "dec"), ("members", "Members", "compact"),
                     ("webtoon_status", "Status", "badge")], 330)
