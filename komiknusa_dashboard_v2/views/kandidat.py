import streamlit as st
from core import *

def render():
    d = load()
    cand = d["cand"]

    hero(
        "Kandidat Manhwa untuk Lisensi",
        "Saring kandidat manhwa berdasarkan genre, status Webtoon, dan score minimum MAL, lalu periksa tabel dan rincian lintas platform.",
        art="spark",
    )

    genres = sorted({
        g for r in cand for g in genre_split(r["genres"])
        if g.lower() != "unknown"
    })
    with st.container(border=True):
        filter_header("Filter Kandidat Manhwa")
        f1, f2, f3 = st.columns([1.1, 1.2, 1])
        with f1:
            g_sel = st.selectbox("Genre (MAL)", ["Semua"] + genres)
        with f2:
            status = st.pills(
                "Status rilis (Webtoon)",
                ["ONGOING", "COMPLETED", "HIATUS"],
                selection_mode="multi",
                default=["ONGOING", "COMPLETED", "HIATUS"],
            )
        with f3:
            min_score = st.slider("Score minimal (MAL)", 0.0, 10.0, 7.5, 0.1)

        f4, f5 = st.columns([1.1, 2.2])
        with f4:
            only_wt = st.toggle("Hanya yang ada di Webtoon", value=True)
        with f5:
            search_q = st.text_input("Cari judul manhwa", placeholder="Ketik sebagian judul...")

    r = [x for x in cand if (x["score"] or 0) >= min_score]
    if only_wt:
        r = [x for x in r if x["in_webtoon_flag"]]
        r = [x for x in r if x["webtoon_status"] in status] if status else []
    if g_sel != "Semua":
        r = [x for x in r if g_sel in genre_split(x["genres"])]
    if search_q.strip():
        q_low = search_q.strip().lower()
        r = [x for x in r if q_low in (x["title"] or "").lower()]

    for x in r:
        x["main_genre"] = ", ".join([g for g in genre_split(x["genres"]) if g.lower() != "unknown"][:2]) or "-"

    scored = [x["score"] for x in r if x["score"] is not None]
    kpi_cards([
        ("Kandidat Memenuhi Filter", n(len(r)), f"Dari {n(len(cand))} total manhwa MAL", BLUE, True, "MAL"),
        ("Rata-rata Score", dec(sum(scored) / len(scored)) if scored else "-", f"Filter minimum {dec(min_score)}", GREEN, False, "MAL"),
        ("Total Members", compact(sum(x["members"] or 0 for x in r)), "Akumulasi kandidat terfilter", AMBER, False, "MAL"),
        ("Subscriber", compact(sum(x["webtoon_subscribers"] or 0 for x in r)), "Total pembaca di Webtoon", ACCENT, False, "Webtoon"),
    ])

    if not r:
        st.info("Tidak ada kandidat yang memenuhi kombinasi filter saat ini. Coba turunkan score minimal, ubah genre, atau aktifkan kembali status Webtoon.")
        return

    with st.container(border=True):
        panel_title("10 Kandidat Teratas", "Berdasarkan Members MAL")
        top10 = sorted(r, key=lambda x: x["members"] or 0, reverse=True)[:10]
        chart(hbar([x["title"] for x in top10], [x["members"] or 0 for x in top10], 380, fmt=compact))

    with st.container(border=True):
        panel_title("Daftar Kandidat Manhwa", "Menampilkan hingga 25 judul")
        s1, s2 = st.columns([1.5, 1])
        with s1:
            sort_col = st.selectbox(
                "Urutkan tabel berdasarkan",
                ["members", "score", "webtoon_subscribers", "title"],
                format_func=lambda x: {
                    "members": "Members (MAL)",
                    "score": "Score (MAL)",
                    "webtoon_subscribers": "Subscriber (Webtoon)",
                    "title": "Judul (A-Z)",
                }[x],
            )
        with s2:
            sort_dir = st.segmented_control(
                "Arah urutan",
                ["Terbesar / Z-A", "Terkecil / A-Z"],
                default="Terbesar / Z-A",
            ) or "Terbesar / Z-A"

        reverse_sort = sort_dir == "Terbesar / Z-A"
        r_sorted = sorted(
            r,
            key=lambda x: (x.get(sort_col) or "").lower() if sort_col == "title" else (x.get(sort_col) or -1),
            reverse=reverse_sort,
        )
        display_rows = r_sorted[:25]

        table(
            display_rows,
            [
                ("title", "Judul Manhwa", "text"),
                ("main_genre", "Genre Utama (MAL)", "text"),
                ("score", "Score (MAL)", "dec"),
                ("members", "Members (MAL)", "compact"),
                ("webtoon_subscribers", "Subscriber (Webtoon)", "compact"),
                ("webtoon_status", "Status (Webtoon)", "badge"),
            ],
            420,
            csv_name="daftar_kandidat_manhwa.csv",
        )

    with st.container(border=True):
        panel_title("Detail Manhwa Terpilih (MAL × Webtoon)", "Pilih judul dari daftar untuk membandingkan performa lintas platform")
        pick = st.selectbox("Pilih Judul Manhwa", [x["title"] for x in display_rows])
        row = next(x for x in display_rows if x["title"] == pick)
        st.markdown(f'<div class="psub">Genre MAL: <b>{row["genres"] or "-"}</b></div>', unsafe_allow_html=True)
        a, b = st.columns(2)
        with a:
            st.markdown('<div class="psub"><span class="src-pill src-mal">MyAnimeList (MAL)</span></div>', unsafe_allow_html=True)
            kpi_cards([
                ("Score", dec(row["score"]), f"{n(row['scored_by'])} penilai", GREEN, False, "MAL"),
                ("Members", compact(row["members"]), "Pembaca MAL", BLUE, False, "MAL"),
                ("Favorited", compact(row["favorited"]), "Difavoritkan di MAL", AMBER, False, "MAL"),
            ])
        with b:
            st.markdown('<div class="psub"><span class="src-pill src-wt">Webtoon Originals</span></div>', unsafe_allow_html=True)
            if row["in_webtoon_flag"]:
                kpi_cards([
                    ("Subscribers", compact(row["webtoon_subscribers"]), "Pelanggan Webtoon", ACCENT, True, "Webtoon"),
                    ("Views", compact(row["webtoon_views"]), "Total tayangan", BLUE_MID, False, "Webtoon"),
                    ("Likes", compact(row["webtoon_likes"]), f"Status {row['webtoon_status']}", GREEN, False, "Webtoon"),
                ])
            else:
                st.info("Judul ini belum ditemukan di Webtoon Originals.")
