import plotly.graph_objects as go
import streamlit as st
from core import *

def render():
    d = load(); gd = d["gd"]
    st.sidebar.markdown("### Filter halaman ini")
    demos = sorted({r["demographic_name"] for r in gd})
    demo = st.sidebar.selectbox("Demografi", demos, index=demos.index("Seinen") if "Seinen" in demos else 0)
    metric = st.sidebar.radio("Ukuran popularitas", ["total_members", "total_favorited", "title_count"],
                              format_func=lambda x: {"total_members": "Total members", "total_favorited": "Total favorited", "title_count": "Jumlah judul"}[x])
    hero("ANALISIS PASAR", "Genre dan Demografi", "Genre apa yang paling diminati pada tiap segmen pembaca? Gunakan filter di kiri untuk berpindah segmen.")
    rows = sorted([r for r in gd if r["demographic_name"] == demo], key=lambda r: r[metric] or 0, reverse=True)
    top = rows[0]
    kpi_cards([
        ("Demografi", demo, "segmen yang dipilih", BLUE, False),
        ("Genre teratas", top["genre_name"], f"berdasarkan {metric.replace('_', ' ')}", ACCENT, True),
        ("Members genre teratas", compact(top["total_members"]), "total pembaca", AMBER, False),
        ("Rata-rata score", dec(top["avg_score"]), f"genre {top['genre_name']}", GREEN, False),
    ])
    c1, c2 = st.columns([1.2, 1])
    with c1, st.container(border=True):
        panel_title(f"10 genre teratas pada demografi {demo}", {"total_members": "Total members", "total_favorited": "Total favorited", "title_count": "Jumlah judul"}[metric])
        t = rows[:10]
        st.plotly_chart(hbar([r["genre_name"] for r in t], [r[metric] for r in t], 400), width="stretch")
    with c2, st.container(border=True):
        panel_title("Rincian genre", "Peringkat dalam demografi")
        table(rows, [("rank_in_demographic", "#", "int"), ("genre_name", "Genre", "text"), ("title_count", "Judul", "int"),
                     ("total_members", "Members", "compact"), ("avg_score", "Score", "dec")], 400)
    with st.container(border=True):
        panel_title("Peta panas genre dan demografi", "Total members; semakin biru semakin besar")
        demos_h = [x for x in demos]
        genres = sorted({r["genre_name"] for r in gd}, key=lambda g: -sum(r["total_members"] or 0 for r in gd if r["genre_name"] == g))[:12]
        z = [[next((r["total_members"] for r in gd if r["genre_name"] == g and r["demographic_name"] == dm), 0) for dm in demos_h] for g in genres]
        fig = go.Figure(go.Heatmap(z=z, x=demos_h, y=genres, colorscale=[[0, "#f3f6fc"], [1, BLUE]],
                                   hovertemplate="%{y} - %{x}: %{z:,.0f}<extra></extra>", colorbar=dict(title="Members")))
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(style_fig(fig, 420), width="stretch")
