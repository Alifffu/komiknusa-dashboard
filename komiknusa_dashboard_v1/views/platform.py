import plotly.graph_objects as go
import streamlit as st
from core import *

def render():
    d = load(); gp = d["gp"]
    st.sidebar.markdown("### Filter halaman ini")
    topn = st.sidebar.slider("Jumlah genre ditampilkan", 5, len(gp), min(12, len(gp)))
    hero("PERBANDINGAN PLATFORM", "MyAnimeList dan Webtoon", "Genre mana yang kuat di komunitas pembaca MAL, dan genre mana yang kuat di platform webtoon? Selisihnya menunjukkan peluang akuisisi.")
    tm = sum(r["mal_members"] or 0 for r in gp); tw = sum(r["webtoon_subscribers"] or 0 for r in gp)
    for r in gp:
        r["share_mal"] = (r["mal_members"] or 0) / tm
        r["share_wt"] = (r["webtoon_subscribers"] or 0) / tw
        r["gap"] = r["share_wt"] - r["share_mal"]
    rows = sorted(gp, key=lambda r: r["mal_members"] or 0, reverse=True)[:topn]
    up = max(gp, key=lambda r: r["gap"]); dn = min(gp, key=lambda r: r["gap"])
    kpi_cards([
        ("Genre dianalisis", str(len(gp)), "genre bersama (conformed)", BLUE, False),
        ("Lebih kuat di Webtoon", up["genre_name"], f"selisih porsi {pct(up['gap'])}", ACCENT, True),
        ("Lebih kuat di MAL", dn["genre_name"], f"selisih porsi {pct(dn['gap'])}", BLUE_MID, False),
    ])
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        panel_title("Porsi genre: MAL vs Webtoon", "Persentase terhadap total members dan total subscriber")
        fig = go.Figure()
        fig.add_bar(name="MAL (members)", y=[r["genre_name"] for r in rows], x=[r["share_mal"] * 100 for r in rows], orientation="h", marker=dict(color=BLUE, cornerradius=4))
        fig.add_bar(name="Webtoon (subscriber)", y=[r["genre_name"] for r in rows], x=[r["share_wt"] * 100 for r in rows], orientation="h", marker=dict(color=ACCENT, cornerradius=4))
        fig.update_layout(barmode="group", xaxis_title="Porsi (%)"); fig.update_yaxes(autorange="reversed")
        st.plotly_chart(style_fig(fig, 460), width="stretch")
    with c2, st.container(border=True):
        panel_title("Members MAL vs subscriber Webtoon", "Ukuran gelembung = jumlah judul MAL")
        mx = max(r["mal_titles"] or 1 for r in rows)
        fig2 = go.Figure(go.Scatter(x=[r["mal_members"] for r in rows], y=[r["webtoon_subscribers"] for r in rows],
                                    text=[r["genre_name"] for r in rows], mode="markers+text", textposition="top center",
                                    marker=dict(color=BLUE, opacity=.75, size=[12 + 34 * (r["mal_titles"] or 0) / mx for r in rows]),
                                    hovertemplate="%{text}<br>MAL: %{x:,.0f}<br>Webtoon: %{y:,.0f}<extra></extra>"))
        fig2.update_layout(xaxis_title="Members MAL", yaxis_title="Subscriber Webtoon")
        st.plotly_chart(style_fig(fig2, 460), width="stretch")
    with st.container(border=True):
        panel_title("Tabel perbandingan genre", "Peringkat dan selisih porsi (positif = lebih kuat di Webtoon)")
        for r in rows: r["gap_pct"] = r["gap"] * 100
        table(rows, [("genre_name", "Genre", "text"), ("rank_mal", "Peringkat MAL", "int"), ("rank_webtoon", "Peringkat Webtoon", "int"),
                     ("mal_members", "Members MAL", "compact"), ("webtoon_subscribers", "Subscriber Webtoon", "compact"), ("gap_pct", "Selisih porsi (poin %)", "dec")], 380)
