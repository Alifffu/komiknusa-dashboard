import streamlit as st
from core import *

def render():
    d = load(); cand = d["cand"]
    st.sidebar.markdown("### Filter halaman ini")
    genres = sorted({g.strip() for r in cand if r["genres"] for g in r["genres"].split(";")})
    g_sel = st.sidebar.selectbox("Genre", ["Semua"] + genres)
    only_wt = st.sidebar.toggle("Hanya yang ada di Webtoon", value=True)
    status = st.sidebar.multiselect("Status di Webtoon", ["ONGOING", "COMPLETED", "HIATUS"], default=["ONGOING", "COMPLETED", "HIATUS"])
    min_score = st.sidebar.slider("Score minimal", 0.0, 10.0, 7.5, 0.1)
    sort = st.sidebar.radio("Urutkan", ["members", "score", "webtoon_subscribers"],
                            format_func=lambda x: {"members": "Members MAL", "score": "Score MAL", "webtoon_subscribers": "Subscriber Webtoon"}[x])
    hero("REKOMENDASI AKUISISI", "Kandidat Manhwa", "Daftar manhwa yang layak dipertimbangkan untuk lisensi. Persempit dengan filter, lalu buka detail judul untuk melihat performa di dua platform.")
    r = [x for x in cand if (x["score"] or 0) >= min_score]
    if only_wt: r = [x for x in r if x["in_webtoon_flag"]]
    if only_wt and status: r = [x for x in r if x["webtoon_status"] in status]
    if g_sel != "Semua": r = [x for x in r if g_sel in (x["genres"] or "")]
    r = sorted(r, key=lambda x: x[sort] or 0, reverse=True)
    scored = [x["score"] for x in r if x["score"] is not None]
    kpi_cards([
        ("Kandidat memenuhi filter", n(len(r)), f"dari {n(len(cand))} manhwa", BLUE, True),
        ("Rata-rata score", dec(sum(scored) / len(scored)) if scored else "-", "judul terfilter", GREEN, False),
        ("Total members", compact(sum(x["members"] or 0 for x in r)), "pembaca di MAL", AMBER, False),
        ("Total subscriber Webtoon", compact(sum(x["webtoon_subscribers"] or 0 for x in r)), "pada judul terfilter", ACCENT, False),
    ])
    if not r:
        st.info("Tidak ada kandidat yang memenuhi filter. Turunkan score minimal atau ubah genre.")
        return
    c1, c2 = st.columns([1, 1.25])
    with c1, st.container(border=True):
        panel_title("10 kandidat teratas", {"members": "Members MAL", "score": "Score MAL", "webtoon_subscribers": "Subscriber Webtoon"}[sort])
        t = r[:10]
        st.plotly_chart(hbar([x["title"] for x in t], [x[sort] or 0 for x in t], 420, hover="%{y}: %{x:,.2f}" if sort == "score" else "%{y}: %{x:,.0f}"), width="stretch")
    with c2, st.container(border=True):
        panel_title("Daftar kandidat", "Menampilkan 25 teratas")
        table(r[:25], [("title", "Judul", "text"), ("score", "Score", "dec"), ("members", "Members", "compact"),
                       ("webtoon_status", "Status", "badge"), ("webtoon_subscribers", "Subscriber", "compact")], 420)
    with st.container(border=True):
        panel_title("Detail judul", "Pilih satu judul (drill-down)")
        pick = st.selectbox("Judul", [x["title"] for x in r[:25]], label_visibility="collapsed")
        row = next(x for x in r if x["title"] == pick)
        a, b = st.columns(2)
        with a:
            kpi_cards([("Score MAL", dec(row["score"]), f"{n(row['scored_by'])} penilai", GREEN, False),
                       ("Members MAL", compact(row["members"]), f"{n(row['favorited'])} favorit", BLUE, False)])
            st.caption("Genre: " + (row["genres"] or "-"))
        with b:
            if row["in_webtoon_flag"]:
                kpi_cards([("Subscriber Webtoon", compact(row["webtoon_subscribers"]), f"status {row['webtoon_status']}", ACCENT, True),
                           ("Views Webtoon", compact(row["webtoon_views"]), f"{compact(row['webtoon_likes'])} likes", AMBER, False)])
            else:
                st.info("Judul ini belum ditemukan di Webtoon Originals.")
