import plotly.graph_objects as go
import streamlit as st
from core import *

def render():
    d = load()
    gp = [dict(r) for r in d["gp"]]

    hero(
        "Analisis Lintas Platform",
        "Perbandingan Platform: MAL dan Webtoon",
        "Membandingkan porsi genre dan daya tarik pembaca antara MyAnimeList (members) dan Webtoon Originals (subscriber).",
    )

    with st.container(border=True):
        filter_header("Filter Perbandingan Platform")
        f1, _ = st.columns([1.2, 1.8])
        with f1:
            topn = st.slider("Jumlah genre ditampilkan (MAL vs Webtoon)", 5, len(gp), min(10, len(gp)))

    tm = sum(r["mal_members"] or 0 for r in gp) or 1
    tw = sum(r["webtoon_subscribers"] or 0 for r in gp) or 1
    for r in gp:
        r["share_mal"] = (r["mal_members"] or 0) / tm
        r["share_wt"] = (r["webtoon_subscribers"] or 0) / tw
        r["gap"] = r["share_wt"] - r["share_mal"]
        r["dom"] = "Webtoon" if r["gap"] > 0.01 else ("MAL" if r["gap"] < -0.01 else "Seimbang")
        r["gap_pct"] = r["gap"] * 100

    both = [r for r in gp if (r["mal_members"] or 0) > 0 and (r["webtoon_subscribers"] or 0) > 0]
    wt = sorted([r for r in gp if r["dom"] == "Webtoon"], key=lambda r: -r["gap"])
    ml = sorted([r for r in gp if r["dom"] == "MAL"], key=lambda r: r["gap"])

    kpi_cards([
        ("Genre Dianalisis (MAL × Webtoon)", str(len(both)), "Genre aktif di kedua platform", BLUE, False),
        ("Lebih Kuat di Webtoon", f"{len(wt)} Genre", "Dominan: " + (", ".join(r["genre_name"] for r in wt[:3]) or "-"), ACCENT, True),
        ("Lebih Kuat di MAL", f"{len(ml)} Genre", "Dominan: " + (", ".join(r["genre_name"] for r in ml[:3]) or "-"), BLUE_MID, False),
    ])

    rows = sorted(gp, key=lambda r: r["mal_members"] or 0, reverse=True)[:topn]
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        panel_title("Porsi Genre: MAL vs Webtoon", "Persentase pangsa pembaca (Members MAL vs Subscriber Webtoon)")
        fig = go.Figure()
        fig.add_bar(
            name="MAL",
            y=[r["genre_name"] for r in rows],
            x=[r["share_mal"] * 100 for r in rows],
            orientation="h",
            marker=dict(color=BLUE, cornerradius=4),
            text=[f"{r['share_mal']*100:.1f}%".replace(".", ",") for r in rows],
            textposition="outside",
            cliponaxis=False,
        )
        fig.add_bar(
            name="Webtoon",
            y=[r["genre_name"] for r in rows],
            x=[r["share_wt"] * 100 for r in rows],
            orientation="h",
            marker=dict(color=ACCENT, cornerradius=4),
            text=[f"{r['share_wt']*100:.1f}%".replace(".", ",") for r in rows],
            textposition="outside",
            cliponaxis=False,
        )
        max_share = max([max(r["share_wt"], r["share_mal"]) * 100 for r in rows] or [10])
        fig.update_layout(barmode="group", margin=dict(l=8, r=28, t=8, b=8))
        fig.update_xaxes(range=[0, max_share * 1.25], showticklabels=False, showgrid=False)
        fig.update_yaxes(autorange="reversed")
        chart(style_fig(fig, 80 + 46 * len(rows)))

    with c2, st.container(border=True):
        panel_title("Members (MAL) vs Subscriber (Webtoon)", "Ukuran gelembung mewakili jumlah judul MAL pada genre tersebut")
        mx = max(r["mal_titles"] or 1 for r in rows)
        fig2 = go.Figure(
            go.Scatter(
                x=[(r["mal_members"] or 0) / 1e6 for r in rows],
                y=[(r["webtoon_subscribers"] or 0) / 1e6 for r in rows],
                text=[r["genre_name"] for r in rows],
                mode="markers+text",
                textposition="top center",
                marker=dict(color=BLUE, opacity=0.75, size=[12 + 34 * (r["mal_titles"] or 0) / mx for r in rows]),
                hovertemplate="%{text}<br>MAL: %{x:,.1f} jt<br>Webtoon: %{y:,.1f} jt<extra></extra>",
            )
        )
        fig2.update_layout(xaxis_title="Total members MAL (jt)", yaxis_title="Subscriber Webtoon (jt)")
        chart(style_fig(fig2, 80 + 46 * len(rows)))

    with st.container(border=True):
        panel_title(
            "Tabel Perbandingan Peringkat dan Selisih Porsi Genre (MAL vs Webtoon)",
            "Selisih positif (+) berarti porsi genre lebih kuat di Webtoon, negatif (-) lebih kuat di MAL",
        )
        for r in rows:
            r["gap_txt"] = ("+" if r["gap_pct"] >= 0 else "") + f"{r['gap_pct']:.1f}%".replace(".", ",")
        table(
            rows,
            [
                ("genre_name", "Genre", "text"),
                ("rank_mal", "Peringkat (MAL)", "center"),
                ("rank_webtoon", "Peringkat (Webtoon)", "center"),
                ("gap_txt", "Selisih Porsi (Webtoon - MAL)", "center"),
                ("dom", "Dominasi Platform", "badge"),
            ],
            420,
            csv_name="perbandingan_platform.csv",
        )

    wt_rows = sorted(webtoon_titles(), key=lambda r: r.get("subscribers") or 0, reverse=True)[:10]
    with st.container(border=True):
        panel_title(
            "10 Judul Webtoon Originals Teratas (Webtoon)",
            "Seluruh katalog Webtoon Originals berdasarkan jumlah subscriber (tidak terbatas pada judul yang ada di MAL)",
        )
        wt_cols = [("title", "Judul (Webtoon)", "text")]
        if wt_rows and "genre" in wt_rows[0]:
            wt_cols.append(("genre", "Genre (Webtoon)", "text"))
        elif wt_rows and "genres" in wt_rows[0]:
            wt_cols.append(("genres", "Genre (Webtoon)", "text"))
        wt_cols.extend([
            ("subscribers", "Subscriber (Webtoon)", "compact"),
            ("views", "Views (Webtoon)", "compact"),
            ("status", "Status (Webtoon)", "badge"),
        ])
        table(wt_rows, wt_cols, 420, csv_name="top_10_webtoon_originals.csv")
