"""Dashboard KomikNusa (v2) - Streamlit. Data dibaca hanya dari skema mart (role bi_reader)."""
from pathlib import Path
import streamlit as st

st.set_page_config(
    page_title="KomikNusa",
    page_icon=str(Path(__file__).parent / "assets" / "favicon.svg"),
    layout="wide",
)

from core import inject_css, q, last_update
from views import ringkasan, genre, platform, kandidat, kualitas, kamus

inject_css()
st.logo(str(Path(__file__).parent / "assets" / "logo.svg"), size="large")

pages = [
    st.Page(ringkasan.render, title="Ringkasan Eksekutif", icon=":material/dashboard:", url_path="ringkasan", default=True),
    st.Page(genre.render, title="Genre dan Demografi", icon=":material/category:", url_path="genre-demografi"),
    st.Page(platform.render, title="Perbandingan Platform", icon=":material/compare_arrows:", url_path="platform"),
    st.Page(kandidat.render, title="Kandidat Manhwa", icon=":material/menu_book:", url_path="kandidat"),
    st.Page(kualitas.render, title="Kualitas Data", icon=":material/verified_user:", url_path="kualitas-data"),
    st.Page(kamus.render, title="Kamus KPI dan Data", icon=":material/database:", url_path="kamus"),
]
nav = st.navigation(pages)

ts = last_update()
upd_text = f'Data diperbarui {ts.strftime("%d/%m/%Y %H:%M")} WITA' if ts else "Data mart PostgreSQL aktif"
st.markdown(
    '<div class="upd-bar"><div class="upd-inner">'
    '<span class="upd-brand">KomikNusa Analytics</span>'
    f'<span class="upd-pill"><svg viewBox="0 0 24 24" fill="none" stroke="#1d3573" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'
    f'{upd_text}</span></div></div>',
    unsafe_allow_html=True,
)

with st.spinner("Memuat data dashboard..."):
    nav.run()

k = q("select total_titles, total_webtoon from mart.mv_overview_kpi")[0]
st.sidebar.markdown(
    '<div class="side-card">'
    '<div class="side-card-head"><span class="dot" style="background:#2f9e6e"></span><b>Sumber Data Aktif</b></div>'
    '<div class="side-card-body">Data mart PostgreSQL<br>'
    f'{int(k["total_titles"]):,} MAL &bull; {int(k["total_webtoon"]):,} Webtoon</div>'.replace(",", ".") +
    '<div class="side-card-ver">Dashboard v2</div></div>',
    unsafe_allow_html=True,
)
