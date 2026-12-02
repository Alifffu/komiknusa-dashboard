import streamlit as st
from core import *

def render():
    d = load(); gd = d["gd"]; kpi = d["kpi"]
    sidebar_title("Filter halaman ini")
    demos = sorted({r["demographic_name"] for r in gd})
    demo = st.sidebar.selectbox("Demografi", demos, index=demos.index("Seinen") if "Seinen" in demos else 0)
    metric = st.sidebar.selectbox("Ukuran popularitas", ["total_members", "total_favorited", "title_count"],
                                  format_func=lambda x: {"total_members": "Total members", "total_favorited": "Total favorited", "title_count": "Jumlah judul"}[x])
    mlabel = {"total_members": "total members", "total_favorited": "total favorited", "title_count": "jumlah judul"}[metric]
    hero("Halaman 2 • Rute A: Eksplorasi Demografi", "Genre dan Demografi Pembaca",
         "Analisis dominasi genre pada setiap segmen demografi untuk memetakan selera pasar pembaca.")
    rows = sorted([r for r in gd if r["demographic_name"] == demo], key=lambda r: r[metric] or 0, reverse=True)
    top = rows[0]
    tr = [r for r in titles() if demo in (r["demographics"] or "")]
    sc = [r["score"] for r in tr if r["score"] is not None]
    avg_d = sum(sc) / len(sc) if sc else None
    diff = (avg_d - kpi["avg_score"]) if avg_d is not None else None
    kpi_cards([
        ("Demografi Terpilih", demo, f"{n(len(tr))} judul terindeks", BLUE, False),
        ("Genre Teratas", top["genre_name"], f"Peringkat #1 di {demo}", ACCENT, True),
        ("Members Genre Teratas", compact(top["total_members"]), f"{top['genre_name']} pada demografi {demo}", AMBER, False),
        ("Rata-rata Score", dec(avg_d), (f"{'Lebih tinggi' if diff >= 0 else 'Lebih rendah'} {dec(abs(diff))} dari rata-rata" if diff is not None else "-"), GREEN, False),
    ])
    c1, c2 = st.columns([1.2, 1])
    with c1, st.container(border=True):
        panel_title(f"10 Genre Teratas pada Demografi {demo}", f"Berdasarkan {mlabel}")
        t = rows[:10]
        st.plotly_chart(hbar([r["genre_name"] for r in t], [r[metric] for r in t], 420, fmt=(compact if metric != "title_count" else n)), width="stretch")
    with c2, st.container(border=True):
        panel_title(f"Rincian Genre ({demo})", "Peringkat, jumlah judul, total members, dan rata-rata score")
        table(rows[:10], [("rank_in_demographic", "#", "center"), ("genre_name", "Genre", "text"), ("title_count", "Judul", "int"),
                          ("total_members", "Members", "compact"), ("avg_score", "Score", "dec")], 420)
    with st.container(border=True):
        panel_title("Peta Panas Genre dan Demografi (Total Members)", "Semakin pekat warna biru, semakin besar total members pada irisan tersebut")
        gtot = {}
        for r in gd: gtot[r["genre_name"]] = gtot.get(r["genre_name"], 0) + (r["total_members"] or 0)
        gens = sorted(gtot, key=lambda g: -gtot[g])[:8]
        val = {(r["demographic_name"], r["genre_name"]): r["total_members"] or 0 for r in gd}
        mx = max(val.get((dm, g), 0) for dm in demos for g in gens) or 1
        h = '<div class="tbl-wrap"><table class="tbl"><tr><th>Demografi</th>' + "".join(f'<th class="c">{g}</th>' for g in gens) + "</tr>"
        for dm in demos:
            h += f"<tr><td><b>{dm}</b></td>"
            for g in gens:
                v = val.get((dm, g), 0); bg, fg = heat_color(v / mx)
                h += f'<td class="c" style="background:{bg};color:{fg}">{compact(v)}</td>'
            h += "</tr>"
        st.markdown(h + '</table></div><div class="legend">Rendah <span class="bar"></span> Tinggi</div>', unsafe_allow_html=True)
