import streamlit as st
from core import *

def render():
    d = load()
    k = d["kpi"]
    gp = d["gp"]

    hero(
        "Ringkasan Eksekutif",
        "Pasar Komik dan Peluang Lisensi Manhwa",
        "Gambaran umum katalog MyAnimeList dan Webtoon Originals untuk memprioritaskan judul manhwa berpotensi tinggi di KomikNusa.",
        art=True,
    )

    with st.container(border=True):
        filter_header("Filter Halaman Ringkasan")
        f1, _ = st.columns([1, 2])
        with f1:
            metric = st.selectbox("Metrik peringkat genre (MAL)", ["Total members", "Jumlah judul"])

    kpi_cards([
        ("Total Judul (MAL)", n(k["total_titles"]), "Manga dan manhwa", BLUE, False),
        ("Total Manhwa (MAL)", n(k["total_manhwa"]), f"{pct(k['total_manhwa']/k['total_titles'])} dari katalog MAL", BLUE_MID, False),
        ("Manhwa di Webtoon (MAL × Webtoon)", n(k["manhwa_in_webtoon"]), f"{pct(k['manhwa_in_webtoon']/k['total_manhwa'])} dari manhwa MAL (estimasi)", ACCENT, True),
        ("Rata-rata Score (MAL)", dec(k["avg_score"]), "Skala 0 sampai 10", GREEN, False),
        ("Total Members (MAL)", compact(k["total_members"]), "Akumulasi pembaca MAL", AMBER, False),
    ])

    top_mal = max(gp, key=lambda r: r["mal_members"] or 0)
    top_wt = max(gp, key=lambda r: r["webtoon_subscribers"] or 0)
    callout(
        f"<b>Insight Utama:</b> {top_mal['genre_name']} adalah genre terpopuler di MAL ({compact(top_mal['mal_members'])} members), "
        f"sedangkan di Webtoon genre dengan subscriber terbanyak adalah {top_wt['genre_name']} ({compact(top_wt['webtoon_subscribers'])} subscriber)."
    )

    rows = titles()
    agg = {}
    for r in rows:
        for g in genre_split(r["genres"]):
            a = agg.setdefault(g, [0, 0])
            a[0] += r["members"] or 0
            a[1] += 1
    idx = 0 if metric == "Total members" else 1
    top = sorted(agg.items(), key=lambda kv: kv[1][idx], reverse=True)[:10]

    c1, c2 = st.columns([1.15, 1])
    with c1, st.container(border=True):
        panel_title("10 Genre Teratas di MAL", f"Seluruh judul katalog MAL, berdasarkan {metric.lower()}")
        chart(hbar([g for g, _ in top], [v[idx] for _, v in top], 360, fmt=(compact if idx == 0 else n)))
    with c2, st.container(border=True):
        panel_title("Kandidat Manhwa Teratas (MAL × Webtoon)", "Ada di Webtoon, diurutkan berdasarkan members MAL")
        cand = sorted([x for x in d["cand"] if x["in_webtoon_flag"]], key=lambda x: x["members"] or 0, reverse=True)[:7]
        table(
            cand,
            [
                ("title", "Judul", "text"),
                ("score", "Score (MAL)", "dec"),
                ("members", "Members (MAL)", "compact"),
                ("webtoon_status", "Status (Webtoon)", "badge"),
            ],
            360,
        )
