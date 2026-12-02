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
html, body, [class*="css"] {{ font-family: 'Segoe UI', Inter, system-ui, sans-serif; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1280px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
section[data-testid="stSidebar"] {{ background: #f3f6fc; border-right: 1px solid #e1e8f6; }}
.hero {{ display:flex; justify-content:space-between; align-items:center; gap:24px; padding:30px 36px; margin-bottom:22px;
  border-radius:22px; background: linear-gradient(120deg, {BLUE_DARK} 0%, {BLUE} 55%, #4a6fc4 100%); color:#fff; overflow:hidden; }}
.hero h1 {{ color:#fff; font-size:2.1rem; line-height:1.15; margin:0 0 8px 0; padding:0; font-weight:750; }}
.hero p {{ color:#e3eafb; margin:0; font-size:1.02rem; max-width:640px; line-height:1.5; }}
.hero .tag {{ display:inline-block; background:rgba(255,255,255,.18); color:#fff; border-radius:999px; padding:3px 12px; font-size:.74rem; letter-spacing:.06em; font-weight:700; margin-bottom:12px; }}
.hero svg {{ flex:0 0 auto; opacity:.95; }}
.kgrid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap:16px; margin-bottom:22px; }}
.kcard {{ background:#fff; border:1px solid #dfe6f5; border-radius:18px; padding:18px 20px; box-shadow:0 1px 2px rgba(30,50,110,.04); }}
.kcard.hl {{ background:#eef3fd; border-color:#c9d7f3; }}
.khead {{ display:flex; align-items:center; gap:8px; color:#51608a; font-size:.88rem; font-weight:600; }}
.dot {{ width:10px; height:10px; border-radius:50%; display:inline-block; }}
.kval {{ font-size:2rem; font-weight:760; color:#14204a; margin:10px 0 2px 0; line-height:1.1; }}
.ksub {{ color:#6a7699; font-size:.84rem; }}
.ptitle {{ font-size:1.08rem; font-weight:700; color:#14204a; margin:2px 0 2px 0; }}
.psub {{ color:#6a7699; font-size:.86rem; margin-bottom:6px; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius:18px; border-color:#dfe6f5; background:#fff; }}
.callout {{ background:#eef3fd; border-left:4px solid {BLUE}; border-radius:10px; padding:12px 16px; color:#1c2a5a; font-size:.94rem; margin:6px 0 16px 0; line-height:1.5; }}
.tbl-wrap {{ overflow-x:auto; border:1px solid #e1e8f6; border-radius:14px; }}
table.tbl {{ border-collapse:collapse; width:100%; font-size:.86rem; }}
table.tbl th {{ background:#f3f6fc; color:#41507a; text-align:left; padding:10px 12px; font-weight:650; white-space:nowrap; }}
table.tbl td {{ padding:9px 12px; border-top:1px solid #edf1fa; color:#1c2540; vertical-align:top; }}
table.tbl td.num, table.tbl th.num {{ text-align:right; font-variant-numeric: tabular-nums; }}
.badge {{ display:inline-block; padding:2px 10px; border-radius:999px; font-size:.74rem; font-weight:700; }}
.b-ok {{ background:#dff3ea; color:#17734f; }} .b-warn {{ background:#fdf0d2; color:#8a6000; }}
.b-bad {{ background:#fbe0e5; color:#a3283e; }} .b-info {{ background:#dbe4f7; color:#1d3573; }}
.side-card {{ background:#fff; border:1px solid #dfe6f5; border-radius:14px; padding:14px 16px; font-size:.84rem; color:#41507a; margin-top:18px; line-height:1.45; }}
.side-card b {{ color:#14204a; }}
</style>
"""

HERO_ART = """<svg width="190" height="120" viewBox="0 0 190 120" fill="none"><rect x="6" y="10" width="84" height="100" rx="10" fill="#ffffff" fill-opacity=".16"/><rect x="100" y="10" width="84" height="46" rx="10" fill="#ffffff" fill-opacity=".26"/><rect x="100" y="64" width="40" height="46" rx="10" fill="#ffffff" fill-opacity=".2"/><rect x="144" y="64" width="40" height="46" rx="10" fill="#ffffff" fill-opacity=".34"/><path d="M26 44h44M26 60h44M26 76h28" stroke="#fff" stroke-opacity=".7" stroke-width="5" stroke-linecap="round"/><path d="M118 33h48" stroke="#fff" stroke-opacity=".8" stroke-width="5" stroke-linecap="round"/><circle cx="162" cy="87" r="9" fill="#fff" fill-opacity=".75"/></svg>"""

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

def callout(text_):
    st.markdown(f'<div class="callout">{text_}</div>', unsafe_allow_html=True)

BADGE = {"PASS": "b-ok", "WARN": "b-warn", "FAIL": "b-bad", "COMPLETED": "b-ok", "ONGOING": "b-info", "HIATUS": "b-warn"}

def table(rows, cols, max_height=460):
    """cols: list of (key, header, kind) dengan kind: text | int | dec | compact | badge."""
    if not rows:
        st.info("Tidak ada data untuk filter ini.")
        return
    h = '<div class="tbl-wrap" style="max-height:%dpx; overflow-y:auto"><table class="tbl"><tr>' % max_height
    for _, head, kind in cols:
        h += f'<th class="{"num" if kind in ("int", "dec", "compact") else ""}">{html.escape(head)}</th>'
    h += "</tr>"
    for r in rows:
        h += "<tr>"
        for key, _, kind in cols:
            v = r.get(key)
            if kind == "int": c, cls = n(v), "num"
            elif kind == "dec": c, cls = dec(v), "num"
            elif kind == "compact": c, cls = compact(v), "num"
            elif kind == "badge":
                c, cls = (f'<span class="badge {BADGE.get(str(v), "b-info")}">{html.escape(str(v))}</span>' if v else "-"), ""
            else: c, cls = html.escape("-" if v is None else str(v)), ""
            h += f'<td class="{cls}">{c}</td>'
        h += "</tr>"
    st.markdown(h + "</table></div>", unsafe_allow_html=True)

def style_fig(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Segoe UI, Inter, sans-serif", color="#41507a", size=12),
                      legend=dict(orientation="h", y=1.08, x=0))
    fig.update_xaxes(gridcolor="#edf1fa", zeroline=False)
    fig.update_yaxes(gridcolor="#edf1fa", zeroline=False)
    return fig

def hbar(labels, values, height=380, color=BLUE, hover="%{y}: %{x:,.0f}"):
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker=dict(color=color, cornerradius=6), hovertemplate=hover + "<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    return style_fig(fig, height)
