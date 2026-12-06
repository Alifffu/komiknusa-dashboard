import streamlit as st
from core import *

def render():
    d = load()
    gd = d["gd"]
    kpi = d["kpi"]

    hero(
        "Eksplorasi Demografi",
        "Genre dan Demografi Pembaca",
        "Analisis dominasi genre pada setiap segmen demografi di katalog MyAnimeList (MAL) untuk memetakan selera pasar pembaca.",
    )

    demos = sorted({r["demographic_name"] for r in gd if r.get("demographic_name")})
    with st.container(border=True):
        filter_header("Filter Genre & Demografi (MAL)")
        f1, f2 = st.columns(2)
        with f1:
            demo = st.selectbox("Demografi (MAL)", demos, index=demos.index("Seinen") if "Seinen" in demos else 0)
        with f2:
            metric = st.selectbox(
                "Ukuran popularitas (MAL)",
                ["total_members", "total_favorited", "title_count"],
                format_func=lambda x: {
                    "total_members": "Total members (MAL)",
                    "total_favorited": "Total favorited (MAL)",
                    "title_count": "Jumlah judul (MAL)",
                }[x],
            )

    mlabel = {
        "total_members": "total members MAL",
        "total_favorited": "total favorited MAL",
        "title_count": "jumlah judul MAL",
    }[metric]

    rows = sorted([r for r in gd if r["demographic_name"] == demo], key=lambda r: r[metric] or 0, reverse=True)
    if not rows:
        st.info(f"Tidak ada data untuk demografi {demo}.")
        return

    top = rows[0]
    tr = [r for r in titles() if demo in (r["demographics"] or "")]
    sc = [r["score"] for r in tr if r["score"] is not None]
    avg_d = sum(sc) / len(sc) if sc else None
    diff = (avg_d - kpi["avg_score"]) if avg_d is not None else None

    kpi_cards([
        ("Demografi Terpilih (MAL)", demo, f"{n(len(tr))} judul MAL terindeks", BLUE, False),
        ("Genre Teratas (MAL)", top["genre_name"], f"Peringkat #1 di {demo} (MAL)", ACCENT, True),
        ("Members Genre Teratas (MAL)", compact(top["total_members"]), f"{top['genre_name']} pada demografi {demo}", AMBER, False),
        (
            "Rata-rata Score (MAL)",
            dec(avg_d),
            (f"{'Lebih tinggi' if diff >= 0 else 'Lebih rendah'} {dec(abs(diff))} dari rata-rata MAL" if diff is not None else "-"),
            GREEN,
            False,
        ),
    ])

    with st.container(border=True):
        panel_title(f"10 Genre Teratas pada Demografi {demo} (MAL)", f"Berdasarkan {mlabel}")
        t = rows[:10]
        chart(hbar([r["genre_name"] for r in t], [r[metric] for r in t], 400, fmt=(compact if metric != "title_count" else n)))
    with st.container(border=True):
        panel_title(f"Rincian Genre ({demo} • MAL)", "Peringkat, jumlah judul, total members, dan rata-rata score MAL")
        table(
            rows[:10],
            [
                ("rank_in_demographic", "#", "center"),
                ("genre_name", "Genre", "text"),
                ("title_count", "Judul (MAL)", "int"),
                ("total_members", "Members (MAL)", "compact"),
                ("avg_score", "Score (MAL)", "dec"),
            ],
            400,
            csv_name=f"rincian_genre_{demo.lower()}.csv",
        )

    with st.container(border=True):
        st.markdown(
            '<div class="panel-head-row">'
            '<div><div class="ptitle">Peta Panas Genre dan Demografi (Total Members MAL)</div>'
            '<div class="psub" style="margin-bottom:0">Semakin pekat warna biru, semakin besar total members MAL pada irisan tersebut</div></div>'
            '<div class="legend">Rendah <span class="bar"></span> Tinggi</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        gtot = {}
        for r in gd:
            gtot[r["genre_name"]] = gtot.get(r["genre_name"], 0) + (r["total_members"] or 0)
        gens = sorted(gtot, key=lambda g: -gtot[g])[:8]
        val = {(r["demographic_name"], r["genre_name"]): r["total_members"] or 0 for r in gd}
        mx = max(val.get((dm, g), 0) for dm in demos for g in gens) or 1
        h = '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Demografi (MAL)</th>' + "".join(f'<th class="c">{g}</th>' for g in gens) + "</tr></thead><tbody>"
        for dm in demos:
            h += f"<tr><td><b>{dm}</b></td>"
            for g in gens:
                v = val.get((dm, g), 0)
                bg, fg = heat_color(v / mx)
                h += f'<td class="c" style="background:{bg};color:{fg}">{compact(v)}</td>'
            h += "</tr>"
        st.markdown(h + '</tbody></table></div>', unsafe_allow_html=True)
