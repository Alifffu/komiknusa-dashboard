import html
import streamlit as st
from core import *

def render():
    d = load(); cand = d["cand"]
    sidebar_title("Filter halaman ini")
    genres = sorted({g for r in cand for g in genre_split(r["genres"])})
    g_sel = st.sidebar.selectbox("Genre", ["Semua"] + genres)
    only_wt = st.sidebar.toggle("Hanya yang ada di Webtoon", value=True)
    status = st.sidebar.multiselect("Status di Webtoon", ["ONGOING", "COMPLETED", "HIATUS"], default=["ONGOING", "COMPLETED", "HIATUS"])
    min_score = st.sidebar.slider("Score minimal", 0.0, 10.0, 7.5, 0.1)
    sort = st.sidebar.selectbox("Urutkan berdasarkan", ["members", "score", "webtoon_subscribers"],
                                format_func=lambda x: {"members": "Members MAL", "score": "Score MAL", "webtoon_subscribers": "Subscriber Webtoon"}[x])
    slabel = {"members": "Members MAL", "score": "Score MAL", "webtoon_subscribers": "Subscriber Webtoon"}[sort]
    hero("Halaman 4 • Rute B: Seleksi dan Drill-Down", "Kandidat Manhwa untuk Lisensi",
         "Saring kandidat berdasarkan genre, status rilis, dan score minimum, lalu periksa detail performa lintas platform sebelum negosiasi lisensi.")
    r = [x for x in cand if (x["score"] or 0) >= min_score]
    if only_wt:
        r = [x for x in r if x["in_webtoon_flag"]]
        if status: r = [x for x in r if x["webtoon_status"] in status]
    if g_sel != "Semua": r = [x for x in r if g_sel in genre_split(x["genres"])]
    r = sorted(r, key=lambda x: x[sort] or 0, reverse=True)
    scored = [x["score"] for x in r if x["score"] is not None]
    kpi_cards([
        ("Kandidat Memenuhi Filter", n(len(r)), f"Dari {n(len(cand))} total manhwa", BLUE, True),
        ("Rata-rata Score", dec(sum(scored) / len(scored)) if scored else "-", f"Filter minimum {dec(min_score)}", GREEN, False),
        ("Total Members MAL", compact(sum(x["members"] or 0 for x in r)), "Akumulasi kandidat terfilter", AMBER, False),
        ("Subscriber Webtoon", compact(sum(x["webtoon_subscribers"] or 0 for x in r)), "Total pembaca di Webtoon", ACCENT, False),
    ])
    if not r:
        st.info("Tidak ada kandidat yang memenuhi filter. Turunkan score minimal atau ubah genre.")
        return
    for x in r: x["main_genre"] = ", ".join(genre_split(x["genres"])[:2]) or "-"
    c1, c2 = st.columns([1, 1.3])
    with c1, st.container(border=True):
        panel_title("10 Kandidat Teratas", f"Berdasarkan {slabel}")
        t = r[:10]
        st.plotly_chart(hbar([x["title"] for x in t], [x[sort] or 0 for x in t], 440, fmt=(dec if sort == "score" else compact)), width="stretch")
    with c2, st.container(border=True):
        panel_title("Daftar Kandidat", "Menampilkan 25 teratas")
        table(r[:25], [("title", "Judul Manhwa", "text"), ("main_genre", "Genre Utama", "text"), ("score", "Score", "dec"),
                       ("members", "Members", "compact"), ("webtoon_status", "Status", "badge")], 440)
    with st.container(border=True):
        panel_title("Detail Judul Terpilih (Drill-Down)", "Pilih satu judul untuk membandingkan performa di MAL dan Webtoon")
        pick = st.selectbox("Judul", [x["title"] for x in r[:25]], label_visibility="collapsed")
        row = next(x for x in r if x["title"] == pick)
        a, b = st.columns(2)
        with a:
            st.markdown(f'<div class="psub"><b>Statistik MyAnimeList (MAL)</b> | Genre: {html.escape(row["genres"] or "-")}</div>', unsafe_allow_html=True)
            kpi_cards([("Score MAL", dec(row["score"]), f"{n(row['scored_by'])} penilai", GREEN, False),
                       ("Members", compact(row["members"]), "Pembaca MAL", BLUE, False),
                       ("Favorited", compact(row["favorited"]), "Difavoritkan", AMBER, False)])
        with b:
            st.markdown('<div class="psub"><b>Statistik Webtoon Originals</b></div>', unsafe_allow_html=True)
            if row["in_webtoon_flag"]:
                kpi_cards([("Subscribers", compact(row["webtoon_subscribers"]), "Pelanggan", ACCENT, True),
                           ("Views", compact(row["webtoon_views"]), "Total tayangan", BLUE_MID, False),
                           ("Likes", compact(row["webtoon_likes"]), f"Status {row['webtoon_status']}", GREEN, False)])
            else:
                st.info("Judul ini belum ditemukan di Webtoon Originals.")
