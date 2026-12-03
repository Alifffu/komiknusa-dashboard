"""Utilitas bersama: koneksi database (hanya skema mart), format angka, CSS, dan komponen tampilan."""
import html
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
html, body, [class*="css"], .stApp {{ font-family: 'Instrument Sans', 'Segoe UI', system-ui, sans-serif; color:{INK}; }}
.stApp {{ background:#f3f6fc; }}
.block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1360px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
section[data-testid="stSidebar"] {{ background:#eef3fc; border-right:1px solid #d5dff2; }}
section[data-testid="stSidebar"] a[aria-current="page"], section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{
  background:{BLUE} !important; border-radius:12px; }}
section[data-testid="stSidebar"] a[aria-current="page"] *, section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] * {{
  color:#ffffff !important; font-weight:600; }}
section[data-testid="stSidebar"] a {{ border-radius:12px; }}
h1, h2, h3 {{ font-family:'Wix Madefor Display','Instrument Sans',sans-serif; color:{BLUE_DARK}; }}
.hero {{ display:flex; justify-content:space-between; align-items:center; gap:24px; padding:26px 32px; margin-bottom:20px;
  border-radius:20px; background:#ffffff; border:1px solid #d5dff2; }}
.hero .tag {{ display:block; color:{BLUE}; font-size:.78rem; font-weight:600; letter-spacing:.2px; margin-bottom:6px; }}
.hero h1 {{ font-size:1.7rem; line-height:1.2; margin:0 0 8px 0; padding:0; font-weight:700; letter-spacing:-.25px; color:{BLUE_DARK}; }}
.hero p {{ color:{MUTED}; margin:0; font-size:.95rem; max-width:680px; line-height:1.5; }}
.hero svg {{ flex:0 0 auto; }}
.kgrid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap:16px; margin-bottom:20px; }}
.kcard {{ background:#fff; border:1px solid #d5dff2; border-radius:16px; padding:18px 20px; }}
.kcard.hl {{ background:#eef3fc; border-color:#b9c9ee; }}
.khead {{ display:flex; align-items:center; gap:8px; color:{MUTED}; font-size:.8rem; font-weight:600; letter-spacing:.2px; }}
.dot {{ width:10px; height:10px; border-radius:50%; display:inline-block; flex:0 0 auto; }}
.kval {{ font-family:'Wix Madefor Display','Instrument Sans',sans-serif; font-size:1.9rem; font-weight:700; color:{INK};
  margin:10px 0 2px 0; line-height:1.15; letter-spacing:-.5px; font-variant-numeric: tabular-nums; }}
.ksub {{ color:{MUTED}; font-size:.82rem; }}
.ptitle {{ font-family:'Wix Madefor Display','Instrument Sans',sans-serif; font-size:1.1rem; font-weight:600; color:{BLUE_DARK}; margin:2px 0 2px 0; }}
.psub {{ color:{MUTED}; font-size:.84rem; margin-bottom:8px; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius:16px; border-color:#d5dff2; background:#fff; }}
.callout {{ background:#e6eefb; border-left:4px solid {BLUE}; border-radius:12px; padding:12px 16px; color:{BLUE_DARK}; font-size:.92rem; margin:4px 0 18px 0; line-height:1.5; }}
.tbl-wrap {{ overflow-x:auto; border:1px solid #d5dff2; border-radius:12px; background:#fff; }}
table.tbl {{ border-collapse:collapse; width:100%; font-size:.85rem; background:#fff; }}
table.tbl th {{ background:#eef3fc; color:{MUTED}; text-align:left; padding:10px 12px; font-weight:600; white-space:nowrap; }}
table.tbl td {{ padding:9px 12px; border-top:1px solid #e6edf9; color:{INK}; vertical-align:top; background:#fff; }}
table.tbl td.num, table.tbl th.num {{ text-align:right; font-variant-numeric: tabular-nums; }}
table.tbl td.c, table.tbl th.c {{ text-align:center; }}
.badge {{ display:inline-block; padding:2px 10px; border-radius:999px; font-size:.74rem; font-weight:700; }}
.b-ok {{ background:#dff5eb; color:#0d5738; }} .b-warn {{ background:#fdf3d7; color:#614200; }}
.b-bad {{ background:#fbe4e8; color:#8c1d31; }} .b-info {{ background:#dbe4f7; color:{BLUE_DARK}; }}
.b-orange {{ background:#ffede5; color:#7a3606; }}
.side-card {{ background:#fff; border:1px solid #d5dff2; border-radius:14px; padding:14px 16px; font-size:.82rem; color:{MUTED}; margin-top:18px; line-height:1.5; }}
.side-card b {{ color:{BLUE_DARK}; }}
.side-title {{ display:flex; align-items:center; gap:8px; font-size:.82rem; font-weight:700; color:{BLUE_DARK}; margin:8px 0 6px 0; }}
.flow {{ display:grid; grid-template-columns: repeat(3, 1fr); gap:16px; margin-bottom:20px; }}
.step {{ background:#fff; border:1px solid #d5dff2; border-radius:16px; padding:18px 20px; }}
.step .num {{ display:inline-block; background:{BLUE}; color:#fff; border-radius:999px; font-size:.75rem; font-weight:700; padding:2px 10px; margin-bottom:8px; }}
.step h4 {{ margin:0 0 2px 0; color:{BLUE_DARK}; font-family:'Wix Madefor Display',sans-serif; font-size:1rem; }}
.step small {{ color:{BLUE}; font-weight:600; }}
.step p {{ margin:8px 0 0 0; color:{MUTED}; font-size:.86rem; line-height:1.5; }}
.upd {{ display:flex; justify-content:flex-end; margin:-6px 0 12px 0; }}
.upd span {{ display:inline-flex; align-items:center; gap:8px; background:#e6eefb; color:{BLUE_DARK}; border-radius:999px; padding:6px 14px; font-size:.82rem; font-weight:600; }}
.upd svg {{ width:16px; height:16px; }}
.legend {{ display:flex; align-items:center; gap:8px; color:{MUTED}; font-size:.78rem; margin-top:8px; }}
.legend .bar {{ width:120px; height:10px; border-radius:6px; background:linear-gradient(90deg,#f3f6fc,{BLUE}); border:1px solid #d5dff2; }}
</style>
"""

HERO_ART = """<svg width="150" height="96" viewBox="0 0 150 96" fill="none"><rect x="2" y="4" width="60" height="88" rx="14" fill="#dbe4f7" stroke="#6f8ed0" stroke-width="2"/><circle cx="32" cy="34" r="9" fill="#2e51a2"/><rect x="16" y="52" width="32" height="6" rx="3" fill="#6f8ed0"/><rect x="16" y="64" width="22" height="6" rx="3" fill="#6f8ed0"/><rect x="70" y="4" width="46" height="34" rx="12" fill="#2e51a2"/><rect x="70" y="46" width="46" height="46" rx="12" fill="#eef3fc" stroke="#dbe4f7" stroke-width="2"/><rect x="122" y="4" width="26" height="88" rx="12" fill="#ffede5" stroke="#f08a4b" stroke-width="2"/><circle cx="135" cy="48" r="8" fill="#f08a4b"/></svg>"""

def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)

def hero(tag, title, desc):
    st.markdown(f'<div class="hero"><div><span class="tag">{html.escape(tag)}</span><h1>{html.escape(title)}</h1>'
                f'<p>{html.escape(desc)}</p></div>{HERO_ART}</div>', unsafe_allow_html=True)

def kpi_cards(items):
    """items: list of (label, value, sub, color, highlight)"""
    h = '<div class="kgrid">'
    for label, value, sub, color, hl in items:
        h += (f'<div class="kcard{" hl" if hl else ""}"><div class="khead"><span class="dot" style="background:{color}"></span>'
              f'{html.escape(label)}</div><div class="kval">{html.escape(str(value))}</div><div class="ksub">{html.escape(str(sub))}</div></div>')
    st.markdown(h + "</div>", unsafe_allow_html=True)

def panel_title(title, sub=""):
    st.markdown(f'<div class="ptitle">{html.escape(title)}</div><div class="psub">{html.escape(sub)}</div>', unsafe_allow_html=True)

def sidebar_title(label):
    st.sidebar.markdown(f'<div class="side-title">{html.escape(label)}</div>', unsafe_allow_html=True)

def callout(text_):
    st.markdown(f'<div class="callout">{text_}</div>', unsafe_allow_html=True)

BADGE = {"PASS": "b-ok", "WARN": "b-warn", "FAIL": "b-bad", "COMPLETED": "b-ok", "ONGOING": "b-info", "HIATUS": "b-warn",
         "Webtoon": "b-orange", "MAL": "b-info", "Seimbang": "b-ok"}

def table(rows, cols, max_height=460):
    """cols: list of (key, header, kind): text | int | dec | compact | badge | center."""
    if not rows:
        st.info("Tidak ada data untuk filter ini.")
        return
    h = '<div class="tbl-wrap" style="max-height:%dpx; overflow-y:auto"><table class="tbl"><tr>' % max_height
    for _, head, kind in cols:
        cls = "num" if kind in ("int", "dec", "compact") else ("c" if kind in ("badge", "center") else "")
        h += f'<th class="{cls}">{html.escape(head)}</th>'
    h += "</tr>"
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
    st.markdown(h + "</table></div>", unsafe_allow_html=True)

def style_fig(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Instrument Sans, Segoe UI, sans-serif", color=MUTED, size=12),
                      legend=dict(orientation="h", y=1.08, x=0))
    fig.update_xaxes(gridcolor="#e6edf9", zeroline=False)
    fig.update_yaxes(gridcolor="#e6edf9", zeroline=False)
    return fig

def hbar(labels, values, height=380, color=BLUE, fmt=compact):
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker=dict(color=color, cornerradius=6),
                           text=[fmt(v) for v in values], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{text}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(showticklabels=False, showgrid=False)
    fig.update_layout(margin=dict(l=8, r=24, t=8, b=8))
    mx = max([v or 0 for v in values] or [1]) or 1
    fig.update_xaxes(range=[0, mx * 1.4])
    return style_fig(fig, height)

def heat_color(t):
    a, b = (243, 246, 252), (46, 81, 162)
    rgb = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
    return "rgb(%d,%d,%d)" % rgb, ("#ffffff" if t > 0.5 else INK)
