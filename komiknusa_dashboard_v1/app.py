"""Dashboard KomikNusa (v1) - Streamlit. Data dibaca hanya dari skema mart (role bi_reader)."""
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="KomikNusa", page_icon=":material/menu_book:", layout="wide")

from core import inject_css, q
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
nav.run()

k = q("select total_titles, total_webtoon from mart.mv_overview_kpi")[0]
st.sidebar.markdown(
    '<div class="side-card"><span class="dot" style="background:#2f9e6e;margin-right:6px"></span><b>Sumber Data Aktif</b><br>'
    f'Data mart PostgreSQL<br>{int(k["total_titles"]):,} MAL | {int(k["total_webtoon"]):,} Webtoon<br>'.replace(",", ".") +
    '<span style="color:#2e51a2;font-weight:700">Dashboard v1</span></div>', unsafe_allow_html=True)
