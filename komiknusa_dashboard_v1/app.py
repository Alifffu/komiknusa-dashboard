"""Dashboard BI KomikNusa - Streamlit. Data dibaca hanya dari skema mart (role bi_reader)."""
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="KomikNusa BI", page_icon=":material/menu_book:", layout="wide")

from core import inject_css
from views import ringkasan, genre, platform, kandidat, kualitas, kamus

inject_css()
st.logo(str(Path(__file__).parent / "assets" / "logo.svg"), size="large")

pages = [
    st.Page(ringkasan.render, title="Ringkasan Eksekutif", icon=":material/dashboard:", url_path="ringkasan", default=True),
    st.Page(genre.render, title="Genre dan Demografi", icon=":material/groups:", url_path="genre-demografi"),
    st.Page(platform.render, title="Perbandingan Platform", icon=":material/compare_arrows:", url_path="platform"),
    st.Page(kandidat.render, title="Kandidat Manhwa", icon=":material/menu_book:", url_path="kandidat"),
    st.Page(kualitas.render, title="Kualitas Data", icon=":material/verified:", url_path="kualitas-data"),
    st.Page(kamus.render, title="Kamus KPI dan Data", icon=":material/library_books:", url_path="kamus"),
]
nav = st.navigation(pages)
nav.run()

st.sidebar.markdown(
    '<div class="side-card"><b>KomikNusa</b><br>Divisi Akuisisi Konten<br>Sumber: MyAnimeList dan Webtoon Originals '
    '(data mart PostgreSQL)</div>', unsafe_allow_html=True)
