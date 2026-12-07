"""Dashboard KomikNusa (v2) - Streamlit. Data dibaca hanya dari skema mart (role bi_reader)."""
from pathlib import Path
import streamlit as st

st.set_page_config(
    page_title="KomikNusa",
    page_icon=str(Path(__file__).parent / "assets" / "favicon.svg"),
    layout="wide",
)

from core import inject_css, q, last_update
from views import ringkasan, genre, platform, kandidat, kualitas

inject_css()
st.logo(str(Path(__file__).parent / "assets" / "logo.svg"), size="large")

pages = [
    st.Page(ringkasan.render, title="Ringkasan Eksekutif", icon=":material/dashboard:", url_path="ringkasan", default=True),
    st.Page(genre.render, title="Genre dan Demografi", icon=":material/category:", url_path="genre-demografi"),
    st.Page(platform.render, title="Perbandingan Platform", icon=":material/compare_arrows:", url_path="platform"),
    st.Page(kandidat.render, title="Kandidat Manhwa", icon=":material/menu_book:", url_path="kandidat"),
    st.Page(kualitas.render, title="Kualitas & Kamus Data", icon=":material/verified_user:", url_path="kualitas-kamus"),
]
nav = st.navigation(pages)

with st.spinner("Memuat data dashboard..."):
    nav.run()

ts = last_update()
upd_line = f'Diperbarui {ts.strftime("%d/%m/%Y %H:%M")} WITA<br>' if ts else ""
k = q("select total_titles, total_webtoon from mart.mv_overview_kpi")[0]
st.sidebar.markdown(
    '<div class="side-card">'
    '<div class="side-card-head"><span class="dot" style="background:#2f9e6e"></span><b>Sumber Data Aktif</b></div>'
    '<div class="side-card-body">Data mart PostgreSQL<br>'
    f'{upd_line}'
    f'{int(k["total_titles"]):,} MAL &bull; {int(k["total_webtoon"]):,} Webtoon</div>'.replace(",", ".") +
    '<div class="side-card-ver">Dashboard v2</div></div>',
    unsafe_allow_html=True,
)
