import html
import streamlit as st
from core import *

def _toggle_sort(col):
    if st.session_state.get("cand_sort_col") == col:
        st.session_state["cand_sort_desc"] = not st.session_state.get("cand_sort_desc", True)
    else:
        st.session_state["cand_sort_col"] = col
        st.session_state["cand_sort_desc"] = col not in ("title", "main_genre", "webtoon_status")

def render():
    d = load()
    cand = d["cand"]

    hero(
        "Seleksi dan Rincian Kandidat",
        "Kandidat Manhwa untuk Lisensi",
        "Saring kandidat manhwa berdasarkan genre, status Webtoon, dan score minimum MAL, lalu klik baris pada tabel untuk memeriksa rincian lintas platform.",
    )

    # Filter di area konten (bukan di sidebar), dan kecualikan nilai 'Unknown' yang kosong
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
            status = st.multiselect(
                "Status rilis (Webtoon)",
                ["ONGOING", "COMPLETED", "HIATUS"],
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
        if status:
            r = [x for x in r if x["webtoon_status"] in status]
        else:
            r = []
    if g_sel != "Semua":
        r = [x for x in r if g_sel in genre_split(x["genres"])]
    if search_q.strip():
        q_low = search_q.strip().lower()
        r = [x for x in r if q_low in (x["title"] or "").lower()]

    for x in r:
        x["main_genre"] = ", ".join([g for g in genre_split(x["genres"]) if g.lower() != "unknown"][:2]) or "-"

    st.session_state.setdefault("cand_sort_col", "members")
    st.session_state.setdefault("cand_sort_desc", True)
    sort_col = st.session_state["cand_sort_col"]
    sort_desc = st.session_state["cand_sort_desc"]

    def _sort_key(row):
        val = row.get(sort_col)
        if sort_col in ("title", "main_genre", "webtoon_status"):
            return (val or "").lower()
        return val if val is not None else -1

    r = sorted(r, key=_sort_key, reverse=sort_desc)
    scored = [x["score"] for x in r if x["score"] is not None]

    kpi_cards([
        ("Kandidat Memenuhi Filter (MAL)", n(len(r)), f"Dari {n(len(cand))} total manhwa MAL", BLUE, True),
        ("Rata-rata Score (MAL)", dec(sum(scored) / len(scored)) if scored else "-", f"Filter minimum {dec(min_score)}", GREEN, False),
        ("Total Members (MAL)", compact(sum(x["members"] or 0 for x in r)), "Akumulasi kandidat terfilter", AMBER, False),
        ("Subscriber (Webtoon)", compact(sum(x["webtoon_subscribers"] or 0 for x in r)), "Total pembaca di Webtoon", ACCENT, False),
    ])

    if not r:
        st.info("Tidak ada kandidat yang memenuhi kombinasi filter saat ini. Coba turunkan score minimal, ubah genre, atau aktifkan kembali status Webtoon.")
        return

    chart_metric = sort_col if sort_col in ("members", "score", "webtoon_subscribers") else "members"
    chart_label = {"members": "Members MAL", "score": "Score MAL", "webtoon_subscribers": "Subscriber Webtoon"}[chart_metric]
    chart_rows = sorted(r, key=lambda x: x[chart_metric] or 0, reverse=True)[:10]

    c1, c2 = st.columns([1, 1.45])
    with c1, st.container(border=True):
        panel_title("10 Kandidat Teratas", f"Berdasarkan {chart_label}")
        chart(
            hbar(
                [x["title"] for x in chart_rows],
                [x[chart_metric] or 0 for x in chart_rows],
                440,
                fmt=(dec if chart_metric == "score" else compact),
            )
        )

    with c2, st.container(border=True):
        panel_title("Daftar Kandidat Manhwa", "Menampilkan hingga 25 judul • Klik header kolom untuk urutkan, klik judul untuk buka detail")
        display_rows = r[:25]
        titles_list = [x["title"] for x in display_rows]
        if st.session_state.get("cand_selected_title") not in titles_list:
            st.session_state["cand_selected_title"] = titles_list[0]
        selected_title = st.session_state["cand_selected_title"]

        col_spec = [2.3, 1.35, 0.85, 1.0, 1.05]
        headers = [
            ("title", "Judul"),
            ("main_genre", "Genre (MAL)"),
            ("score", "Score (MAL)"),
            ("members", "Members (MAL)"),
            ("webtoon_status", "Status (Webtoon)"),
        ]
        hcols = st.columns(col_spec)
        for hc, (ckey, clabel) in zip(hcols, headers):
            arrow = ("↓" if sort_desc else "↑") if sort_col == ckey else "↕"
            with hc:
                st.button(
                    f"{clabel} {arrow}",
                    key=f"sort_hdr_{ckey}",
                    on_click=_toggle_sort,
                    args=(ckey,),
                    use_container_width=True,
                )

        with st.container(height=380, border=False):
            for idx, item in enumerate(display_rows):
                is_sel = item["title"] == selected_title
                rcols = st.columns(col_spec)
                with rcols[0]:
                    if st.button(
                        item["title"],
                        key=f"cand_row_{idx}_{item['title']}",
                        type=("primary" if is_sel else "secondary"),
                        use_container_width=True,
                    ):
                        st.session_state["cand_selected_title"] = item["title"]
                        st.rerun()
                with rcols[1]:
                    st.markdown(f'<div style="padding-top:6px;font-size:.83rem;color:{MUTED}">{html.escape(item["main_genre"])}</div>', unsafe_allow_html=True)
                with rcols[2]:
                    st.markdown(f'<div style="padding-top:6px;font-size:.84rem;font-weight:600;text-align:right;font-variant-numeric:tabular-nums">{dec(item["score"])}</div>', unsafe_allow_html=True)
                with rcols[3]:
                    st.markdown(f'<div style="padding-top:6px;font-size:.84rem;font-weight:600;text-align:right;font-variant-numeric:tabular-nums">{compact(item["members"])}</div>', unsafe_allow_html=True)
                with rcols[4]:
                    st_val = item.get("webtoon_status")
                    badge_html = (
                        f'<span class="badge {BADGE.get(str(st_val), "b-info")}">{html.escape(str(st_val))}</span>'
                        if st_val else "-"
                    )
                    st.markdown(f'<div style="padding-top:5px;text-align:center">{badge_html}</div>', unsafe_allow_html=True)

    row = next(x for x in display_rows if x["title"] == st.session_state["cand_selected_title"])
    with st.container(border=True):
        panel_title(
            f"Detail Manhwa Terpilih: {row['title']}",
            f"Perbandingan performa lintas platform (MAL × Webtoon) • Genre MAL: {row['genres'] or '-'}",
        )
        a, b = st.columns(2)
        with a:
            st.markdown('<div class="psub"><b>Statistik MyAnimeList (MAL)</b></div>', unsafe_allow_html=True)
            kpi_cards([
                ("Score (MAL)", dec(row["score"]), f"{n(row['scored_by'])} penilai", GREEN, False),
                ("Members (MAL)", compact(row["members"]), "Pembaca MAL", BLUE, False),
                ("Favorited (MAL)", compact(row["favorited"]), "Difavoritkan di MAL", AMBER, False),
            ])
        with b:
            st.markdown('<div class="psub"><b>Statistik Webtoon Originals</b></div>', unsafe_allow_html=True)
            if row["in_webtoon_flag"]:
                kpi_cards([
                    ("Subscribers (Webtoon)", compact(row["webtoon_subscribers"]), "Pelanggan Webtoon", ACCENT, True),
                    ("Views (Webtoon)", compact(row["webtoon_views"]), "Total tayangan", BLUE_MID, False),
                    ("Likes (Webtoon)", compact(row["webtoon_likes"]), f"Status {row['webtoon_status']}", GREEN, False),
                ])
            else:
                st.info("Judul ini belum ditemukan di Webtoon Originals.")
