"""Utilitas bersama: koneksi database (hanya skema mart), format angka, CSS, dan komponen tampilan."""
import csv
import html
import io
import os
from decimal import Decimal

import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

BLUE = "#2e51a2"
BLUE_DARK = "#1d3573"
BLUE_MID = "#6f8ed0"
BLUE_SOFT = "#dbe4f7"
ACCENT = "#f08a4b"
GREEN = "#2f9e6e"
RED = "#d6485f"
AMBER = "#e0a21b"
INK = "#0B1C30"
MUTED = "#445066"

PLOT_CFG = {"displayModeBar": False, "scrollZoom": False}

# ------------------------------------------------------------------ database
def _cfg():
    try:
        s = st.secrets["db"]
        return dict(host=s["host"], port=str(s.get("port", 5432)), db=s["name"], user=s["user"],
                    pw=s["password"], ssl=s.get("sslmode", ""))
    except Exception:
        return dict(host=os.getenv("PGHOST", "localhost"), port=os.getenv("PGPORT", "5432"),
                    db=os.getenv("PGDATABASE", "komiknusa"), user=os.getenv("PGUSER", "bi_reader"),
                    pw=os.getenv("PGPASSWORD", ""), ssl=os.getenv("PGSSLMODE", ""))

@st.cache_resource
def engine():
    c = _cfg()
    query = {"sslmode": c["ssl"]} if c["ssl"] else {}
    query["connect_timeout"] = "20"
    return create_engine(URL.create("postgresql+psycopg2", username=c["user"], password=c["pw"] or None,
                                    host=c["host"], port=int(c["port"]), database=c["db"], query=query),
                         pool_pre_ping=True)

def _v(x):
    return float(x) if isinstance(x, Decimal) else x

@st.cache_data(ttl=600, show_spinner=False)
def q(sql):
    """Hasil query sebagai list of dict (tanpa pandas)."""
    with engine().connect() as c:
        res = c.execute(text(sql))
        cols = list(res.keys())
        return [{k: _v(v) for k, v in zip(cols, r)} for r in res.fetchall()]

def load():
    return dict(
        kpi=q("select * from mart.mv_overview_kpi")[0],
        gd=q("select * from mart.mv_genre_demographic"),
        gp=q("select * from mart.mv_genre_platform"),
        cand=q("select * from mart.mv_manhwa_candidate"),
        dq=q("select dimension, rule_name, rows_checked, rows_failed, metric_pct, status, action_taken from mart.mv_data_quality"),
    )

def titles():
    return q("select item_type, score, members, genres, demographics from mart.mv_title_detail")

def webtoon_titles():
    return q("select * from mart.mv_webtoon_title")

def last_update():
    """Waktu ETL sukses terakhir (WITA); None bila view belum dibuat."""
    try:
        r = q("select diperbarui_wita from mart.v_etl_terakhir")
        return r[0]["diperbarui_wita"] if r else None
    except Exception:
        return None

def genre_split(s):
    return [g.strip() for g in (s or "").split(";") if g.strip()]

# ------------------------------------------------------------------ format
def n(v):
    return "-" if v is None else f"{int(round(v)):,}".replace(",", ".")

def dec(v, d=2):
    return "-" if v is None else f"{v:.{d}f}".replace(".", ",")

def compact(v):
    if v is None: return "-"
    a = abs(v)
    if a >= 1e9: return f"{v/1e9:.1f} M".replace(".", ",")
    if a >= 1e6: return f"{v/1e6:.1f} jt".replace(".", ",")
    if a >= 1e3: return f"{v/1e3:.1f} rb".replace(".", ",")
    return n(v)

def pct(v, d=1):
    return "-" if v is None else f"{v*100:.{d}f}%".replace(".", ",")

# ------------------------------------------------------------------ tampilan
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Wix+Madefor+Display:wght@600;700;800&family=Instrument+Sans:wght@400;500;600;700&display=swap');

:root {{ color-scheme: light; }}

@keyframes knFadeUp {{
  from {{ opacity: 0; transform: translateY(6px); }}
  to {{ opacity: 1; transform: translateY(0); }}
}}

html, body, [class*="css"], .stApp {{
  font-family: 'Instrument Sans', 'Segoe UI', system-ui, sans-serif;
  color: {INK};
  background-color: #f3f6fc;
}}
.stApp {{ background: #f3f6fc; }}
.block-container,
div[data-testid="stMainBlockContainer"] {{
  padding-top: 4.5rem !important;
  padding-bottom: 3rem !important;
  max-width: 1360px;
}}

/* Always-visible sidebar collapse button + larger brand logo */
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] {{
  opacity: 1 !important;
  visibility: visible !important;
}}
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button {{
  opacity: 1 !important;
  visibility: visible !important;
  background: #ffffff !important;
  border: 1px solid #b9c9ee !important;
}}
[data-testid="stSidebarHeader"] [data-testid="stLogo"],
[data-testid="stSidebarHeader"] img {{
  height: 2.65rem !important;
  width: auto !important;
}}
header[data-testid="stHeader"] {{
  background: #ffffff !important;
  border-bottom: 1px solid #d5dff2 !important;
  box-shadow: 0 2px 8px rgba(29, 53, 115, 0.04);
}}
header[data-testid="stHeader"] button,
[data-testid="collapsedControl"] button,
[data-testid="stSidebarCollapseButton"] button {{
  background: #eef3fc !important;
  color: {BLUE_DARK} !important;
  border: 1px solid #b9c9ee !important;
  border-radius: 10px !important;
  transition: background 180ms ease, transform 180ms ease;
}}
header[data-testid="stHeader"] button:hover,
[data-testid="collapsedControl"] button:hover {{
  background: {BLUE_SOFT} !important;
}}
header[data-testid="stHeader"] svg,
[data-testid="collapsedControl"] svg {{
  fill: {BLUE_DARK} !important;
  color: {BLUE_DARK} !important;
}}

/* Sticky solid top bar for Data Diperbarui */
.upd-bar {{
  position: sticky;
  top: 3.85rem;
  z-index: 40;
  background: #ffffff;
  border: 1px solid #d5dff2;
  border-radius: 16px;
  padding: 10px 16px;
  margin: 0 0 16px 0;
  box-shadow: 0 4px 14px rgba(29, 53, 115, 0.05);
}}
.upd-inner {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}}
.upd-brand {{
  font-family: 'Wix Madefor Display', 'Instrument Sans', sans-serif;
  font-size: .92rem;
  font-weight: 700;
  color: {BLUE_DARK};
  letter-spacing: -.1px;
}}
.upd-pill {{
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: #eef3fc;
  color: {BLUE_DARK};
  border: 1px solid #d5dff2;
  border-radius: 999px;
  padding: 5px 14px;
  font-size: .82rem;
  font-weight: 600;
}}
.upd-pill svg {{ width: 15px; height: 15px; flex: 0 0 auto; }}

/* Sidebar: high contrast WCAG AA + prominent navigation */
section[data-testid="stSidebar"] {{
  background: #eef3fc !important;
  border-right: 1px solid #d5dff2 !important;
  color: {INK} !important;
}}
section[data-testid="stSidebar"] * {{
  color: {INK};
}}
.side-nav-label {{
  font-size: .74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: .8px;
  color: {BLUE_DARK} !important;
  padding: 4px 8px 6px 8px;
  margin-bottom: 4px;
}}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] {{
  padding-top: 0;
}}
section[data-testid="stSidebar"] a,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{
  border-radius: 12px !important;
  padding: 9px 12px !important;
  margin: 3px 6px !important;
  background: transparent;
  border: 1px solid transparent;
  transition: background 180ms ease, border-color 180ms ease, transform 180ms ease;
}}
section[data-testid="stSidebar"] a *,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] *,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] p {{
  color: {BLUE_DARK} !important;
  font-size: .92rem !important;
  font-weight: 600 !important;
}}
section[data-testid="stSidebar"] a svg,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] svg {{
  color: {BLUE} !important;
  fill: {BLUE} !important;
}}
section[data-testid="stSidebar"] a:hover,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {{
  background: {BLUE_SOFT} !important;
  border-color: #b9c9ee !important;
  transform: translateX(2px);
}}
section[data-testid="stSidebar"] a[aria-current="page"],
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{
  background: linear-gradient(135deg, {BLUE} 0%, {BLUE_DARK} 100%) !important;
  border-color: {BLUE} !important;
  box-shadow: 0 4px 12px rgba(46, 81, 162, 0.24);
}}
section[data-testid="stSidebar"] a[aria-current="page"] *,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] *,
section[data-testid="stSidebar"] a[aria-current="page"] svg,
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] svg {{
  color: #ffffff !important;
  fill: #ffffff !important;
  font-weight: 700 !important;
}}

/* Sidebar card */
.side-card {{
  background: #ffffff;
  border: 1px solid #d5dff2;
  border-radius: 16px;
  padding: 14px 16px;
  font-size: .83rem;
  color: {MUTED};
  margin-top: 16px;
  line-height: 1.55;
  box-shadow: 0 2px 10px rgba(29, 53, 115, 0.04);
}}
.side-card-head {{
  display: flex;
  align-items: center;
  gap: 8px;
  color: {BLUE_DARK};
  margin-bottom: 4px;
}}
.side-card-head b {{ color: {BLUE_DARK} !important; font-size: .86rem; }}
.side-card-body {{ color: {MUTED} !important; }}
.side-card-ver {{
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid #e6edf9;
  color: {BLUE} !important;
  font-weight: 700;
  font-size: .8rem;
}}
.side-title {{
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: .82rem;
  font-weight: 700;
  color: {BLUE_DARK};
  margin: 8px 0 6px 0;
}}

/* Typography */
h1, h2, h3 {{ font-family: 'Wix Madefor Display', 'Instrument Sans', sans-serif; color: {BLUE_DARK}; }}

/* Hero */
.hero {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 24px;
  padding: 26px 30px;
  margin-bottom: 16px;
  border-radius: 20px;
  background: linear-gradient(135deg, {BLUE_DARK} 0%, {BLUE} 62%, #4a6fc4 100%);
  border: 1px solid #2e51a2;
  box-shadow: 0 8px 24px rgba(29, 53, 115, 0.16);
  animation: knFadeUp 220ms ease-out;
}}
.hero .tag {{
  display: inline-block;
  background: rgba(255, 255, 255, 0.16);
  color: #ffffff;
  border: 1px solid rgba(255, 255, 255, 0.25);
  border-radius: 999px;
  padding: 4px 12px;
  font-size: .76rem;
  font-weight: 700;
  letter-spacing: .2px;
  margin-bottom: 10px;
}}
.hero h1 {{
  font-size: 1.65rem;
  line-height: 1.22;
  margin: 0 0 8px 0;
  padding: 0;
  font-weight: 700;
  letter-spacing: -.25px;
  color: #ffffff !important;
}}
.hero p {{
  color: rgba(255, 255, 255, 0.88);
  margin: 0;
  font-size: .94rem;
  max-width: 720px;
  line-height: 1.55;
}}
.hero svg {{ flex: 0 0 auto; }}

/* Filter bar labels & widgets in content area */
.filter-head {{
  display: flex;
  align-items: center;
  gap: 8px;
  font-family: 'Wix Madefor Display', 'Instrument Sans', sans-serif;
  font-size: .86rem;
  font-weight: 700;
  color: {BLUE_DARK};
  margin-bottom: 8px;
}}
div[data-testid="stWidgetLabel"] label,
div[data-testid="stWidgetLabel"] p {{
  color: {BLUE_DARK} !important;
  font-weight: 600 !important;
  font-size: .84rem !important;
}}
.stButton > button {{
  border-radius: 10px !important;
  transition: background 180ms ease, border-color 180ms ease, transform 150ms ease !important;
}}
.stButton > button:hover {{
  transform: translateY(-1px);
}}

/* KPI Grid */
.kgrid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
  gap: 16px;
  margin: 8px 0 16px 0;
}}
.kcard {{
  background: #ffffff;
  border: 1px solid #d5dff2;
  border-radius: 16px;
  padding: 18px 20px;
  box-shadow: 0 2px 10px rgba(29, 53, 115, 0.04);
  transition: transform 180ms ease, box-shadow 180ms ease, border-color 180ms ease, background 180ms ease;
  animation: knFadeUp 220ms ease-out;
}}
.kcard:hover {{
  transform: translateY(-2px);
  background: linear-gradient(135deg, #ffffff 0%, #eef3fc 100%);
  box-shadow: 0 8px 20px rgba(29, 53, 115, 0.09);
  border-color: #b9c9ee;
}}
.khead {{
  display: flex;
  align-items: center;
  gap: 8px;
  color: {MUTED};
  font-size: .8rem;
  font-weight: 600;
  letter-spacing: .15px;
  line-height: 1.3;
}}
.dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; flex: 0 0 auto; }}
.kval {{
  font-family: 'Wix Madefor Display', 'Instrument Sans', sans-serif;
  font-size: 1.85rem;
  font-weight: 700;
  color: {INK};
  margin: 10px 0 4px 0;
  line-height: 1.15;
  letter-spacing: -.4px;
  font-variant-numeric: tabular-nums;
}}
.ksub {{ color: {MUTED}; font-size: .82rem; line-height: 1.35; }}

/* Panels & Containers */
.ptitle {{
  font-family: 'Wix Madefor Display', 'Instrument Sans', sans-serif;
  font-size: 1.08rem;
  font-weight: 700;
  color: {BLUE_DARK};
  margin: 0 0 2px 0;
}}
.psub {{ color: {MUTED}; font-size: .84rem; margin-bottom: 12px; line-height: 1.4; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{
  border-radius: 18px !important;
  border: 1px solid #d5dff2 !important;
  background: #ffffff !important;
  padding: 16px 20px !important;
  box-shadow: 0 2px 12px rgba(29, 53, 115, 0.04);
  animation: knFadeUp 220ms ease-out;
}}

/* Callout */
.callout {{
  background: #e6eefb;
  border-left: 4px solid {BLUE};
  border-radius: 12px;
  padding: 14px 18px;
  color: {BLUE_DARK};
  font-size: .92rem;
  margin: 4px 0 18px 0;
  line-height: 1.55;
}}

/* Tables inside cards: safe padding, no overlap with card border */
.tbl-wrap {{
  overflow-x: auto;
  overflow-y: auto;
  border: 1px solid #d5dff2;
  border-radius: 12px;
  background: #ffffff;
  margin: 4px 0 4px 0;
}}
table.tbl {{ border-collapse: collapse; width: 100%; font-size: .85rem; background: #ffffff; }}
table.tbl th {{
  background: #eef3fc;
  color: {BLUE_DARK};
  text-align: left;
  padding: 10px 12px;
  font-weight: 700;
  white-space: nowrap;
  position: sticky;
  top: 0;
  z-index: 2;
  border-bottom: 1px solid #d5dff2;
}}
table.tbl td {{
  padding: 10px 12px;
  border-top: 1px solid #e6edf9;
  color: {INK};
  vertical-align: middle;
  background: #ffffff;
}}
table.tbl tr:hover td {{ background: #f8faff; }}
table.tbl td.num, table.tbl th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.tbl td.c, table.tbl th.c {{ text-align: center; }}

/* Badges */
.badge {{ display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: .74rem; font-weight: 700; white-space: nowrap; }}
.b-ok {{ background: #dff5eb; color: #0d5738; }}
.b-warn {{ background: #fdf3d7; color: #614200; }}
.b-bad {{ background: #fbe4e8; color: #8c1d31; }}
.b-info {{ background: #dbe4f7; color: {BLUE_DARK}; }}
.b-orange {{ background: #ffede5; color: #7a3606; }}

/* Flow steps & legend */
.flow {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 20px; }}
.step {{
  background: #ffffff;
  border: 1px solid #d5dff2;
  border-radius: 16px;
  padding: 18px 20px;
  box-shadow: 0 2px 10px rgba(29, 53, 115, 0.04);
}}
.step .num {{ display: inline-block; background: {BLUE}; color: #fff; border-radius: 999px; font-size: .75rem; font-weight: 700; padding: 2px 10px; margin-bottom: 8px; }}
.step h4 {{ margin: 0 0 2px 0; color: {BLUE_DARK}; font-family: 'Wix Madefor Display', sans-serif; font-size: 1rem; }}
.step small {{ color: {BLUE}; font-weight: 600; }}
.step p {{ margin: 8px 0 0 0; color: {MUTED}; font-size: .86rem; line-height: 1.5; }}
.legend {{ display: flex; align-items: center; gap: 8px; color: {MUTED}; font-size: .78rem; font-weight: 600; }}
.legend .bar {{ width: 120px; height: 10px; border-radius: 6px; background: linear-gradient(90deg, #f3f6fc, {BLUE}); border: 1px solid #d5dff2; }}
.panel-head-row {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 12px; flex-wrap: wrap; margin-bottom: 10px; }}

/* Mobile & small laptop responsiveness (390px - 768px) */
@media (max-width: 768px) {{
  .block-container,
  div[data-testid="stMainBlockContainer"] {{ padding: 4.2rem .85rem 2.5rem .85rem !important; }}
  .upd-bar {{ top: 3.7rem; padding: 8px 12px; border-radius: 12px; }}
  .upd-brand {{ font-size: .85rem; }}
  .upd-pill {{ font-size: .76rem; padding: 4px 10px; }}
  .hero {{ flex-direction: column; align-items: flex-start; padding: 18px 16px; gap: 12px; border-radius: 16px; }}
  .hero h1 {{ font-size: 1.35rem; }}
  .hero svg {{ display: none; }}
  .kgrid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
  .kcard {{ padding: 14px 14px; }}
  .kval {{ font-size: 1.45rem; }}
  .flow {{ grid-template-columns: 1fr; }}
  div[data-testid="stVerticalBlockBorderWrapper"] {{ padding: 16px 14px !important; }}
}}
@media (max-width: 400px) {{
  .kgrid {{ grid-template-columns: 1fr; }}
}}
</style>
"""

HERO_ART = """<svg width="160" height="104" viewBox="0 0 160 104" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M18 22C18 17.5817 21.5817 14 26 14H74C77.3137 14 80 16.6863 80 20V88C80 84.6863 77.3137 82 74 82H26C21.5817 82 18 78.4183 18 74V22Z" fill="rgba(255,255,255,0.14)" stroke="rgba(255,255,255,0.55)" stroke-width="2"/>
  <path d="M142 22C142 17.5817 138.418 14 134 14H86C82.6863 14 80 16.6863 80 20V88C80 84.6863 82.6863 82 86 82H134C138.418 82 142 78.4183 142 74V22Z" fill="rgba(255,255,255,0.22)" stroke="rgba(255,255,255,0.7)" stroke-width="2"/>
  <rect x="28" y="25" width="42" height="22" rx="4" fill="rgba(255,255,255,0.2)" stroke="rgba(255,255,255,0.45)" stroke-width="1.5"/>
  <rect x="28" y="54" width="19" height="18" rx="4" fill="rgba(240,138,75,0.85)"/>
  <rect x="51" y="54" width="19" height="18" rx="4" fill="rgba(255,255,255,0.2)" stroke="rgba(255,255,255,0.45)" stroke-width="1.5"/>
  <rect x="90" y="25" width="42" height="14" rx="4" fill="rgba(255,255,255,0.25)"/>
  <rect x="90" y="45" width="42" height="27" rx="4" fill="rgba(255,255,255,0.16)" stroke="rgba(255,255,255,0.45)" stroke-width="1.5"/>
  <path d="M146 8L148.2 13.8L154 16L148.2 18.2L146 24L143.8 18.2L138 16L143.8 13.8L146 8Z" fill="#f08a4b"/>
</svg>"""

def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)

def hero(tag, title, desc, art=True):
    svg = HERO_ART if art else ""
    st.markdown(f'<div class="hero"><div><span class="tag">{html.escape(tag)}</span><h1>{html.escape(title)}</h1>'
                f'<p>{html.escape(desc)}</p></div>{svg}</div>', unsafe_allow_html=True)

def kpi_cards(items):
    """items: list of (label, value, sub, color, highlight)"""
    h = '<div class="kgrid">'
    for label, value, sub, color, hl in items:
        h += (f'<div class="kcard{" hl" if hl else ""}"><div class="khead"><span class="dot" style="background:{color}"></span>'
              f'{html.escape(label)}</div><div class="kval">{html.escape(str(value))}</div><div class="ksub">{html.escape(str(sub))}</div></div>')
    st.markdown(h + "</div>", unsafe_allow_html=True)

def panel_title(title, sub=""):
    st.markdown(f'<div class="ptitle">{html.escape(title)}</div><div class="psub">{html.escape(sub)}</div>', unsafe_allow_html=True)

def filter_header(label="Filter Halaman"):
    st.markdown(f'<div class="filter-head">{html.escape(label)}</div>', unsafe_allow_html=True)

def sidebar_title(label):
    st.sidebar.markdown(f'<div class="side-title">{html.escape(label)}</div>', unsafe_allow_html=True)

def callout(text_):
    st.markdown(f'<div class="callout">{text_}</div>', unsafe_allow_html=True)

BADGE = {"PASS": "b-ok", "WARN": "b-warn", "FAIL": "b-bad", "COMPLETED": "b-ok", "ONGOING": "b-info", "HIATUS": "b-warn",
         "Webtoon": "b-orange", "MAL": "b-info", "Seimbang": "b-ok"}

def table(rows, cols, max_height=420, csv_name=None):
    """cols: list of (key, header, kind): text | int | dec | compact | badge | center."""
    if not rows:
        st.info("Tidak ada data untuk filter ini.")
        return
    if csv_name:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow([head for _, head, _ in cols])
        for r in rows:
            w.writerow([r.get(key) if r.get(key) is not None else "" for key, _, _ in cols])
        _, dl_col = st.columns([4, 1])
        with dl_col:
            st.download_button(
                "Unduh CSV",
                data=buf.getvalue().encode("utf-8-sig"),
                file_name=csv_name,
                mime="text/csv",
                key=f"dl_{csv_name}_{len(rows)}",
                use_container_width=True,
            )
    h = '<div class="tbl-wrap" style="max-height:%dpx"><table class="tbl"><thead><tr>' % max_height
    for _, head, kind in cols:
        cls = "num" if kind in ("int", "dec", "compact") else ("c" if kind in ("badge", "center") else "")
        h += f'<th class="{cls}">{html.escape(head)}</th>'
    h += "</tr></thead><tbody>"
    for r in rows:
        h += "<tr>"
        for key, _, kind in cols:
            v = r.get(key)
            if kind == "int": c, cls = n(v), "num"
            elif kind == "dec": c, cls = dec(v), "num"
            elif kind == "compact": c, cls = compact(v), "num"
            elif kind == "badge":
                c, cls = (f'<span class="badge {BADGE.get(str(v), "b-info")}">{html.escape(str(v))}</span>' if v else "-"), "c"
            elif kind == "center": c, cls = html.escape("-" if v is None else str(v)), "c"
            else: c, cls = html.escape("-" if v is None else str(v)), ""
            h += f'<td class="{cls}">{c}</td>'
        h += "</tr>"
    st.markdown(h + "</tbody></table></div>", unsafe_allow_html=True)

def style_fig(fig, height=380):
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Instrument Sans, Segoe UI, sans-serif", color=MUTED, size=12),
        legend=dict(orientation="h", y=1.08, x=0),
        dragmode=False,
    )
    fig.update_xaxes(gridcolor="#e6edf9", zeroline=False, fixedrange=True)
    fig.update_yaxes(gridcolor="#e6edf9", zeroline=False, fixedrange=True)
    return fig

def chart(fig):
    st.plotly_chart(fig, width="stretch", config=PLOT_CFG)

def hbar(labels, values, height=380, color=BLUE, fmt=compact):
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker=dict(color=color, cornerradius=6),
                           text=[fmt(v) for v in values], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{text}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(showticklabels=False, showgrid=False)
    fig.update_layout(margin=dict(l=8, r=28, t=8, b=8))
    mx = max([v or 0 for v in values] or [1]) or 1
    fig.update_xaxes(range=[0, mx * 1.4])
    return style_fig(fig, height)

def heat_color(t):
    a, b = (243, 246, 252), (46, 81, 162)
    rgb = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
    return "rgb(%d,%d,%d)" % rgb, ("#ffffff" if t > 0.5 else INK)
