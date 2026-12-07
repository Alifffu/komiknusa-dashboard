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
  padding-top: 4.2rem !important;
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

/* KPI Grid + Flip-Card */
.kgrid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
  gap: 16px;
  margin: 8px 0 16px 0;
  align-items: stretch;
}}
.kflip {{
  display: block;
  height: 100%;
  perspective: 1000px;
  cursor: pointer;
  margin: 0;
  transition: transform 180ms ease;
  animation: knFadeUp 220ms ease-out;
}}
.kflip:hover {{
  transform: translateY(-3px);
}}
.kflip-cb {{
  position: absolute;
  opacity: 0;
  pointer-events: none;
}}
.kflip-inner {{
  position: relative;
  display: grid;
  height: 100%;
  transform-style: preserve-3d;
  transition: transform 380ms cubic-bezier(0.22, 1, 0.36, 1);
}}
.kflip-cb:checked + .kflip-inner {{
  transform: rotateY(180deg);
}}
.kcard,
.kcard-back {{
  grid-area: 1 / 1;
  backface-visibility: hidden;
  -webkit-backface-visibility: hidden;
  background: #ffffff;
  border: 1px solid #d5dff2;
  border-radius: 16px;
  padding: 16px 18px;
  box-shadow: 0 2px 10px rgba(29, 53, 115, 0.04);
  transition: box-shadow 180ms ease, border-color 180ms ease, background 180ms ease;
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 142px;
}}
.kcard-back {{
  transform: rotateY(180deg);
  background: linear-gradient(135deg, #f8faff 0%, #eef3fc 100%);
  border-color: #b9c9ee;
}}
.kcard-bar {{
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
}}
.kflip:hover .kcard {{
  background: linear-gradient(135deg, #ffffff 0%, #f4f7fe 100%);
  box-shadow: 0 8px 20px rgba(29, 53, 115, 0.09);
  border-color: #b9c9ee;
}}
.khead {{
  display: flex;
  align-items: center;
  gap: 8px;
  color: {MUTED};
  font-size: .82rem;
  font-weight: 600;
  letter-spacing: .1px;
  line-height: 1.3;
}}
.dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; flex: 0 0 auto; }}
.kval {{
  font-family: 'Wix Madefor Display', 'Instrument Sans', sans-serif;
  font-size: 1.85rem;
  font-weight: 700;
  color: {INK};
  margin: 8px 0 4px 0;
  line-height: 1.15;
  letter-spacing: -.4px;
  font-variant-numeric: tabular-nums;
}}
.ksub {{ color: {MUTED}; font-size: .81rem; line-height: 1.35; margin-bottom: 10px; }}
.kfoot {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: auto;
}}
.khint {{
  font-size: .72rem;
  font-weight: 600;
  color: {BLUE_MID};
}}
.kback-title {{
  font-family: 'Wix Madefor Display', 'Instrument Sans', sans-serif;
  font-size: .84rem;
  font-weight: 700;
  color: {BLUE_DARK};
  margin-bottom: 6px;
}}
.kback-desc {{
  font-size: .8rem;
  color: {MUTED};
  line-height: 1.45;
  margin-bottom: 10px;
}}
.src-pill {{
  display: inline-block;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: .69rem;
  font-weight: 700;
  letter-spacing: .2px;
  white-space: nowrap;
  flex: 0 0 auto;
}}
.src-mal {{ background: #dbe4f7; color: {BLUE_DARK}; }}
.src-wt {{ background: #ffede5; color: #8c3d08; }}
.src-mix {{ background: #e8ecfa; color: {BLUE}; }}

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
  border-radius: 20px !important;
  border: 1px solid #d5dff2 !important;
  background: #ffffff !important;
  padding: 16px 20px 20px 20px !important;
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

/* Tables inside cards: R_outer (20px) = R_inner (8px) + padding (12px), always-visible scrollbar */
.tbl-wrap {{
  overflow-x: auto;
  overflow-y: auto;
  border: 1px solid #d5dff2;
  border-radius: 8px;
  background: #ffffff;
  margin: 4px 0 0 0;
  scrollbar-width: thin;
  scrollbar-color: #b9c9ee #eef3fc;
}}
.tbl-wrap::-webkit-scrollbar {{
  width: 8px;
  height: 8px;
}}
.tbl-wrap::-webkit-scrollbar-track {{
  background: #eef3fc;
  border-radius: 8px;
}}
.tbl-wrap::-webkit-scrollbar-thumb {{
  background: #b9c9ee;
  border-radius: 8px;
}}
.tbl-wrap::-webkit-scrollbar-thumb:hover {{
  background: {BLUE_MID};
}}
table.tbl {{ border-collapse: collapse; width: 100%; font-size: .85rem; background: #ffffff; margin: 0 !important; }}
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

HERO_ARTS = {
    "book": """<svg width="160" height="96" viewBox="0 0 160 96" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M18 18C18 13.5817 21.5817 10 26 10H74C77.3137 10 80 12.6863 80 16V84C80 80.6863 77.3137 78 74 78H26C21.5817 78 18 74.4183 18 70V18Z" fill="rgba(255,255,255,0.12)" stroke="rgba(255,255,255,0.5)" stroke-width="1.8"/>
  <path d="M142 18C142 13.5817 138.418 10 134 10H86C82.6863 10 80 12.6863 80 16V84C80 80.6863 82.6863 78 86 78H134C138.418 78 142 74.4183 142 70V18Z" fill="rgba(255,255,255,0.18)" stroke="rgba(255,255,255,0.65)" stroke-width="1.8"/>
  <rect x="28" y="21" width="42" height="22" rx="4" fill="rgba(255,255,255,0.18)"/>
  <rect x="28" y="50" width="19" height="18" rx="4" fill="rgba(240,138,75,0.85)"/>
  <rect x="51" y="50" width="19" height="18" rx="4" fill="rgba(255,255,255,0.18)"/>
  <rect x="90" y="21" width="42" height="14" rx="4" fill="rgba(255,255,255,0.22)"/>
  <rect x="90" y="41" width="42" height="27" rx="4" fill="rgba(255,255,255,0.14)"/>
</svg>""",
    "radar": """<svg width="160" height="96" viewBox="0 0 160 96" fill="none" xmlns="http://www.w3.org/2000/svg">
  <circle cx="88" cy="48" r="36" stroke="rgba(255,255,255,0.22)" stroke-width="1.5" stroke-dasharray="4 4"/>
  <circle cx="88" cy="48" r="22" stroke="rgba(255,255,255,0.35)" stroke-width="1.5"/>
  <path d="M56 64L88 48L122 26M88 48L118 68" stroke="rgba(255,255,255,0.45)" stroke-width="1.5"/>
  <circle cx="88" cy="48" r="5" fill="#f08a4b"/>
  <circle cx="56" cy="64" r="4" fill="rgba(255,255,255,0.85)"/>
  <circle cx="122" cy="26" r="4.5" fill="rgba(255,255,255,0.85)"/>
  <circle cx="118" cy="68" r="3.5" fill="rgba(255,255,255,0.7)"/>
</svg>""",
    "orbit": """<svg width="160" height="96" viewBox="0 0 160 96" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M12 68C44 26 96 20 148 44" stroke="rgba(255,255,255,0.4)" stroke-width="1.8" stroke-dasharray="5 5"/>
  <path d="M18 32C58 68 106 72 146 30" stroke="rgba(240,138,75,0.8)" stroke-width="2"/>
  <circle cx="58" cy="42" r="5" fill="#ffffff"/>
  <circle cx="106" cy="54" r="5.5" fill="#f08a4b"/>
  <circle cx="132" cy="38" r="3" fill="rgba(255,255,255,0.65)"/>
</svg>""",
    "spark": """<svg width="160" height="96" viewBox="0 0 160 96" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="28" y="18" width="94" height="18" rx="6" fill="rgba(255,255,255,0.14)" stroke="rgba(255,255,255,0.35)" stroke-width="1.4"/>
  <rect x="28" y="42" width="108" height="18" rx="6" fill="rgba(255,255,255,0.22)" stroke="rgba(255,255,255,0.55)" stroke-width="1.4"/>
  <rect x="28" y="66" width="82" height="18" rx="6" fill="rgba(255,255,255,0.12)" stroke="rgba(255,255,255,0.3)" stroke-width="1.4"/>
  <circle cx="122" cy="51" r="4" fill="#f08a4b"/>
  <path d="M142 14L144.2 19.8L150 22L144.2 24.2L142 30L139.8 24.2L134 22L139.8 19.8L142 14Z" fill="#f08a4b"/>
</svg>""",
    "layers": """<svg width="160" height="96" viewBox="0 0 160 96" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M80 14L130 32L80 50L30 32L80 14Z" fill="rgba(255,255,255,0.22)" stroke="rgba(255,255,255,0.65)" stroke-width="1.6"/>
  <path d="M30 48L80 66L130 48" stroke="rgba(255,255,255,0.45)" stroke-width="1.6" stroke-linecap="round"/>
  <path d="M30 64L80 82L130 64" stroke="rgba(240,138,75,0.8)" stroke-width="1.8" stroke-linecap="round"/>
</svg>""",
}

def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)

def hero(title, desc, art="book"):
    svg = HERO_ARTS.get(art, "") if art else ""
    st.markdown(f'<div class="hero"><div><h1>{html.escape(title)}</h1>'
                f'<p>{html.escape(desc)}</p></div>{svg}</div>', unsafe_allow_html=True)

KPI_INFO = {
    "Total Judul": "Jumlah seluruh judul manga dan manhwa yang tercatat di katalog MyAnimeList.",
    "Total Manhwa": "Jumlah judul bertipe manhwa di MAL yang menjadi populasi kandidat lisensi.",
    "Manhwa di Webtoon": "Estimasi jumlah manhwa MAL yang judulnya cocok dengan katalog Webtoon Originals.",
    "Rata-rata Score": "Rerata skor pembaca MAL (skala 0–10) dengan mengabaikan nilai kosong.",
    "Total Members": "Akumulasi pengguna MAL yang menambahkan judul ke daftar baca mereka.",
    "Demografi Terpilih": "Segmen demografi pembaca MAL yang sedang dianalisis.",
    "Genre Teratas": "Genre dengan nilai metrik tertinggi pada demografi terpilih di MAL.",
    "Members Genre Teratas": "Total pembaca MAL pada genre peringkat #1 di demografi terpilih.",
    "Genre Dianalisis": "Jumlah genre yang memiliki data aktif di MAL maupun Webtoon Originals.",
    "Lebih Kuat di Webtoon": "Genre dengan pangsa subscriber Webtoon lebih besar dibanding pangsa members MAL.",
    "Lebih Kuat di MAL": "Genre dengan pangsa members MAL lebih besar dibanding pangsa subscriber Webtoon.",
    "Kandidat Memenuhi Filter": "Jumlah manhwa MAL yang lolos seluruh kriteria filter saat ini.",
    "Subscriber": "Total pelanggan pada halaman seri Webtoon Originals untuk kandidat terfilter.",
    "Score": "Skor rata-rata judul ini dari penilai di MyAnimeList.",
    "Members": "Jumlah pembaca yang menyimpan judul ini di daftar MyAnimeList.",
    "Favorited": "Jumlah pengguna MyAnimeList yang menandai judul ini sebagai favorit.",
    "Subscribers": "Total pelanggan seri ini di platform Webtoon Originals.",
    "Views": "Total tayangan episode seri ini di Webtoon Originals.",
    "Likes": "Total suka (likes) pada seri ini di Webtoon Originals.",
    "Aturan PASS": "Jumlah aturan kualitas data ETL yang lolos pemeriksaan tanpa kendala.",
    "Aturan WARN": "Jumlah aturan kualitas data yang berstatus peringatan dan perlu dipantau.",
    "Aturan FAIL": "Jumlah aturan kualitas data yang gagal dan memerlukan tindakan segera.",
    "Score Kosong": "Persentase judul di katalog MAL yang belum memiliki nilai skor.",
}

def kpi_cards(items):
    """items: list of (label, value, sub, color, highlight[, src])"""
    h = '<div class="kgrid">'
    for it in items:
        label, value, sub, color, _hl = it[:5]
        src = it[5] if len(it) > 5 else None
        src_cls = "src-wt" if src == "Webtoon" else ("src-mix" if src and "×" in src else "src-mal")
        badge = f'<span class="src-pill {src_cls}">{html.escape(src)}</span>' if src else "<span></span>"
        desc = KPI_INFO.get(label, str(sub))
        h += (
            '<label class="kflip">'
            '<input type="checkbox" class="kflip-cb">'
            '<div class="kflip-inner">'
            f'<div class="kcard"><div class="kcard-bar" style="background:{color}"></div>'
            f'<div class="khead"><span class="dot" style="background:{color}"></span>{html.escape(label)}</div>'
            f'<div class="kval">{html.escape(str(value))}</div>'
            f'<div class="ksub">{html.escape(str(sub))}</div>'
            f'<div class="kfoot">{badge}<span class="khint">ⓘ Definisi</span></div></div>'
            f'<div class="kcard-back"><div class="kcard-bar" style="background:{color}"></div>'
            f'<div><div class="kback-title">{html.escape(label)}</div>'
            f'<div class="kback-desc">{html.escape(desc)}</div></div>'
            f'<div class="kfoot">{badge}<span class="khint">↺ Kembali</span></div></div>'
            '</div></label>'
        )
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
