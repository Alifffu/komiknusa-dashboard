#!/usr/bin/env python3
"""
KomikNusa ETL (UAS Business Intelligence)
Alur: Extract (Excel -> stg)  ->  Transform (aturan T1-T13)  ->  Load (dw)  ->  Refresh mart  ->  Validasi

Jalankan:  python etl.py
Konfigurasi (host, user, password, lokasi file) dibaca dari file .env (lihat .env.example).
"""
import os
import re
import signal
import sys
import shutil
import logging
import smtplib
import traceback
from datetime import datetime, date
from email.message import EmailMessage
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

def _sigterm_handler(*_):
    raise KeyboardInterrupt()

signal.signal(signal.SIGTERM, _sigterm_handler)

BASE = Path(__file__).resolve().parent
RUN_TS = datetime.now()
RUN_TAG = RUN_TS.strftime("%Y%m%d_%H%M%S")

# --------------------------------------------------------------------------
# Konfigurasi (.env)
# --------------------------------------------------------------------------
def load_env(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env(BASE / ".env")
CFG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "komiknusa"),
    "user": os.getenv("DB_USER", "etl_user"),
    "password": os.getenv("DB_PASSWORD", ""),
    "mal_file": BASE / os.getenv("MAL_FILE", "../data/raw/MAL_Final_Manga_Manhwa.xlsx"),
    "wt_file": BASE / os.getenv("WEBTOON_FILE", "../data/raw/webtoon_originals_en.xlsx"),
    "fail_threshold_pct": float(os.getenv("FAIL_THRESHOLD_PCT", "5")),
}

# --------------------------------------------------------------------------
# Logging (file + layar)
# --------------------------------------------------------------------------
(BASE / "logs").mkdir(exist_ok=True)
LOG_FILE = BASE / "logs" / f"etl_{RUN_TAG}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("etl")


class ETLError(Exception):
    """Error terkontrol: membawa jenis error untuk dicatat di etl_error_log."""

    def __init__(self, error_type: str, message: str):
        super().__init__(message)
        self.error_type = error_type


MAL_COLS = ["id", "title", "item_type", "score", "scored_by", "ranked", "popularity", "members",
            "favorited", "chapters", "volumes", "status", "start_date", "end_date", "authors",
            "serialization", "genres", "themes", "demographic", "in_webtoon", "mal_link"]
WT_COLS = ["title_id", "title", "genre", "authors", "weekdays", "length", "subscribers",
           "rating", "views", "likes", "status", "synopsis"]
MAL_SHEETS = {"titles": "titles_clean", "genre": "bridge_genre", "theme": "bridge_theme",
              "demographic": "bridge_demographic"}

# Pemetaan genre Webtoon -> genre MAL (T10). Tanpa padanan -> Other.
WT_GENRE_MAP = {
    "ROMANCE": "Romance", "FANTASY": "Fantasy", "ACTION": "Action", "DRAMA": "Drama",
    "COMEDY": "Comedy", "THRILLER": "Suspense", "SLICE_OF_LIFE": "Slice of Life",
    "SUPERNATURAL": "Supernatural", "SF": "Sci-Fi", "HORROR": "Horror",
    "SPORTS": "Sports", "MYSTERY": "Mystery",
}

# --------------------------------------------------------------------------
# Util
# --------------------------------------------------------------------------
def db_engine():
    url = URL.create("postgresql+psycopg2", username=CFG["user"], password=CFG["password"],
                     host=CFG["host"], port=CFG["port"], database=CFG["dbname"],
                     query=({"sslmode": os.getenv("DB_SSLMODE")} if os.getenv("DB_SSLMODE") else {}))
    return create_engine(url, future=True)


def clean_df(df: pd.DataFrame) -> pd.DataFrame:
    """DataFrame -> object dengan None untuk nilai kosong (agar menjadi NULL di database)."""
    return df.astype(object).where(df.notna(), None)


def to_db(df, table, conn, schema=None, chunksize=1000):
    """Muat DataFrame ke tabel dalam paket besar (execute_values) agar cepat, termasuk ke database cloud."""
    from psycopg2.extras import execute_values
    d = clean_df(df)
    tgt = f'"{schema}"."{table}"' if schema else f'"{table}"'
    cols = ", ".join('"%s"' % c for c in d.columns)
    rows = list(d.itertuples(index=False, name=None))
    cur = conn.connection.cursor()  # koneksi DBAPI pada transaksi yang sama
    try:
        execute_values(cur, f"INSERT INTO {tgt} ({cols}) VALUES %s", rows, page_size=max(chunksize, 2000))
    finally:
        cur.close()


def read_db(sql, conn):
    """Baca hasil query menjadi DataFrame tanpa pandas.read_sql."""
    res = conn.execute(sql)
    return pd.DataFrame(res.fetchall(), columns=list(res.keys()))


def date_key(ts) -> int:
    return -1 if pd.isna(ts) else int(ts.strftime("%Y%m%d"))


def parse_count(v):
    """T7: ubah angka bersatuan K/M/B atau berpemisah ribuan menjadi bilangan bulat."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    s = str(v).strip().replace(",", "").replace(" ", "")
    m = re.fullmatch(r"([0-9]*\.?[0-9]+)([KMBkmb]?)", s)
    if not m:
        return None
    mult = {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[m.group(2).upper()]
    return int(round(float(m.group(1)) * mult))


def fix_text(s):
    """T8: perbaiki karakter rusak (mojibake) bila ditemukan."""
    if s is None or not isinstance(s, str):
        return s
    if any(c in s for c in ("Ã", "Â", "â€", "�")):
        try:
            return s.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return s
    return s


def norm_title(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


# --------------------------------------------------------------------------
# Pencatatan ke database (run log, error log, data quality log)
# --------------------------------------------------------------------------
def start_run(eng) -> int:
    with eng.begin() as c:
        return c.execute(text("INSERT INTO dw.etl_run_log(status, current_stage) "
                              "VALUES ('RUNNING','START') RETURNING run_id")).scalar()


def set_stage(eng, run_id, stage):
    log.info("=== TAHAP: %s ===", stage)
    with eng.begin() as c:
        c.execute(text("UPDATE dw.etl_run_log SET current_stage=:s WHERE run_id=:r"), {"s": stage, "r": run_id})


def finish_run(eng, run_id, status, note=None):
    with eng.begin() as c:
        c.execute(text("UPDATE dw.etl_run_log SET status=:s, finished_at=now(), note=:n WHERE run_id=:r"),
                  {"s": status, "n": note, "r": run_id})


def log_error(eng, run_id, stage, etype, message):
    try:
        with eng.begin() as c:
            c.execute(text("INSERT INTO dw.etl_error_log(run_id,stage,error_type,message) VALUES (:r,:s,:t,:m)"),
                      {"r": run_id, "s": stage, "t": etype, "m": message[:4000]})
    except Exception as e:  # pragma: no cover
        log.error("Gagal menulis etl_error_log: %s", e)


def dq(conn, run_id, dimension, rule, checked, failed, status, action=""):
    pct = round(100.0 * failed / checked, 2) if checked else 0
    conn.execute(text("""INSERT INTO dw.etl_dq_log(run_id,dimension,rule_name,rows_checked,rows_failed,metric_pct,status,action_taken)
                         VALUES (:r,:d,:n,:c,:f,:p,:s,:a)"""),
                 {"r": run_id, "d": dimension, "n": rule, "c": int(checked), "f": int(failed),
                  "p": pct, "s": status, "a": action})
    level = logging.INFO if status == "PASS" else logging.WARNING
    log.log(level, "DQ [%s] %s: %s dari %s baris (%.2f%%) -> %s %s", dimension, rule, failed, checked, pct, status, action)


def notify(subject: str, body: str) -> None:
    """Notifikasi email bila SMTP dikonfigurasi di .env; bila tidak, hanya dicatat di log."""
    host = os.getenv("SMTP_HOST")
    to = os.getenv("NOTIFY_TO")
    if not host or not to:
        log.info("Notifikasi email dilewati (SMTP_HOST/NOTIFY_TO belum diisi di .env). Subjek: %s", subject)
        return
    try:
        msg = EmailMessage()
        msg["Subject"], msg["From"], msg["To"] = subject, os.getenv("SMTP_USER", "etl@komiknusa.local"), to
        msg.set_content(body)
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=20) as s:
            s.starttls()
            if os.getenv("SMTP_USER"):
                s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD", ""))
            s.send_message(msg)
        log.info("Email notifikasi terkirim ke %s", to)
    except Exception as e:
        log.error("Gagal mengirim email: %s", e)


# --------------------------------------------------------------------------
# EXTRACT: Excel -> stg (apa adanya)
# --------------------------------------------------------------------------
def read_sources():
    for label, f in (("MAL", CFG["mal_file"]), ("Webtoon", CFG["wt_file"])):
        if not Path(f).exists():
            raise ETLError("FILE_NOT_FOUND", f"File sumber {label} tidak ditemukan: {f}")
    try:
        xl = pd.ExcelFile(CFG["mal_file"])
        missing = [s for s in MAL_SHEETS.values() if s not in xl.sheet_names]
        if missing:
            raise ETLError("SCHEMA_CHANGED", f"Sheet MAL hilang: {missing}")
        mal = {k: pd.read_excel(xl, sheet_name=s, dtype=str) for k, s in MAL_SHEETS.items()}
        wt = pd.read_excel(CFG["wt_file"], dtype=str)
    except ETLError:
        raise
    except Exception as e:
        raise ETLError("FILE_UNREADABLE", f"File sumber rusak atau tidak bisa dibaca: {e}")

    miss = [c for c in MAL_COLS if c not in mal["titles"].columns]
    if miss:
        raise ETLError("SCHEMA_CHANGED", f"Kolom titles_clean berubah/hilang: {miss}")
    miss = [c for c in WT_COLS if c not in wt.columns]
    if miss:
        raise ETLError("SCHEMA_CHANGED", f"Kolom Webtoon berubah/hilang: {miss}")
    return mal, wt


def archive_raw():
    dest = BASE / "archive" / RUN_TAG
    dest.mkdir(parents=True, exist_ok=True)
    for f in (CFG["mal_file"], CFG["wt_file"]):
        shutil.copy2(f, dest / Path(f).name)
    log.info("File mentah diarsipkan ke %s", dest)


def extract_to_stg(eng, run_id):
    mal, wt = read_sources()
    archive_raw()
    src = {
        "mal_titles": len(mal["titles"]),
        "mal_bridge": sum(len(mal[k]) for k in ("genre", "theme", "demographic")),
        "webtoon": len(wt),
    }
    bridge = pd.concat(
        [pd.DataFrame({"bridge_type": k, "id": mal[k]["id"], "value": mal[k][k]})
         for k in ("genre", "theme", "demographic")], ignore_index=True)
    ts = datetime.now()
    with eng.begin() as c:  # satu transaksi: gagal = rollback
        for table, df, fname in (
            ("stg_mal_titles", mal["titles"][MAL_COLS], Path(CFG["mal_file"]).name),
            ("stg_mal_bridge", bridge, Path(CFG["mal_file"]).name),
            ("stg_webtoon", wt[WT_COLS], Path(CFG["wt_file"]).name),
        ):
            d = clean_df(df)
            d["load_ts"], d["source_file"], d["run_id"] = ts, fname, run_id
            c.execute(text(f"TRUNCATE stg.{table}"))
            to_db(d, table, c, schema="stg", chunksize=500)
            n = c.execute(text(f"SELECT COUNT(*) FROM stg.{table}")).scalar()
            log.info("Extract: stg.%s dimuat %s baris", table, n)
    return src, mal, wt


# --------------------------------------------------------------------------
# TRANSFORM (T1-T13) dari data staging
# --------------------------------------------------------------------------
def transform(eng, run_id):
    with eng.connect() as c:
        titles = read_db(text("SELECT * FROM stg.stg_mal_titles"), c)
        bridge = read_db(text("SELECT bridge_type,id,value FROM stg.stg_mal_bridge"), c)
        wt = read_db(text("SELECT * FROM stg.stg_webtoon"), c)

    out = {}
    with eng.begin() as c:  # DQ log ditulis dalam satu transaksi
        # ---- Kelengkapan: id dan title tidak boleh kosong -> tolak baris
        n0 = len(titles)
        bad = titles["id"].isna() | titles["title"].isna() | (titles["title"].astype(str).str.strip() == "")
        dq(c, run_id, "Kelengkapan", "id dan title tidak boleh kosong", n0, int(bad.sum()),
           "PASS" if bad.sum() == 0 else "WARN", "Tolak baris" if bad.sum() else "")
        titles = titles[~bad].copy()

        # ---- Keunikan: id unik -> tolak duplikat
        dup = titles["id"].duplicated(keep="first")
        dq(c, run_id, "Keunikan", "id pada titles_clean unik", len(titles), int(dup.sum()),
           "PASS" if dup.sum() == 0 else "WARN", "Tolak duplikat id" if dup.sum() else "")
        titles = titles[~dup].copy()

        # ---- T1: tipe numerik + validasi rentang
        for col in ("score", "scored_by", "ranked", "popularity", "members", "favorited", "chapters", "volumes"):
            titles[col] = pd.to_numeric(titles[col], errors="coerce")
        titles["id"] = pd.to_numeric(titles["id"]).astype("int64")
        bad_score = titles["score"].notna() & ~titles["score"].between(0, 10)
        bad_members = titles["members"].isna() | (titles["members"] < 300)
        invalid = bad_score | bad_members
        pct = 100.0 * invalid.sum() / max(len(titles), 1)
        dq(c, run_id, "Validitas", "score 0-10 dan members >= 300", len(titles), int(invalid.sum()),
           "PASS" if invalid.sum() == 0 else ("WARN" if pct <= CFG["fail_threshold_pct"] else "FAIL"),
           "Tandai dan catat" if invalid.sum() else "")
        if pct > CFG["fail_threshold_pct"]:
            raise ETLError("VALIDATION_THRESHOLD",
                           f"Baris tidak valid {pct:.1f}% melebihi ambang {CFG['fail_threshold_pct']}%")
        titles.loc[bad_score, "score"] = None  # skor di luar rentang tidak dipercaya

        # ---- T4: kolom teks kosong -> Unknown
        for col in ("serialization", "status"):
            titles[col] = titles[col].fillna("Unknown")

        # ---- T5: tanggal -> date_key
        titles["start_dt"] = pd.to_datetime(titles["start_date"], errors="coerce")
        titles["end_dt"] = pd.to_datetime(titles["end_date"], errors="coerce")
        titles["start_date_key"] = titles["start_dt"].map(date_key)
        titles["end_date_key"] = titles["end_dt"].map(date_key)

        # ---- T2/T3/T4: bridge genre, tema, demografi (nilai kosong = Unknown)
        bridges = {}
        ids_set = set(titles["id"])
        bridge["id"] = pd.to_numeric(bridge["id"], errors="coerce")
        bridge["value"] = bridge["value"].astype(str).str.strip()
        orphans = ~bridge["id"].isin(ids_set)
        dq(c, run_id, "Konsistensi", "semua id bridge ada pada titles_clean", len(bridge), int(orphans.sum()),
           "PASS" if orphans.sum() == 0 else "FAIL", "Rollback load" if orphans.sum() else "")
        if orphans.sum():
            raise ETLError("FK_VIOLATION", f"{int(orphans.sum())} baris bridge tidak punya judul induk")
        for kind in ("genre", "theme", "demographic"):
            b = bridge[bridge["bridge_type"] == kind][["id", "value"]].drop_duplicates()
            missing = sorted(ids_set - set(b["id"]))
            if missing:  # judul tanpa nilai -> Unknown
                b = pd.concat([b, pd.DataFrame({"id": missing, "value": "Unknown"})], ignore_index=True)
            bridges[kind] = b

        # ---- T3: authors -> daftar penulis (pisah ';')
        arows = []
        for mid, a in zip(titles["id"], titles["authors"]):
            names = [x.strip() for x in str(a).split(";") if x.strip()] if a is not None and not pd.isna(a) else []
            for n in (dict.fromkeys(names) or ["Unknown"]):
                arows.append((mid, n))
        bridges["author"] = pd.DataFrame(arows, columns=["id", "value"]).drop_duplicates()

        # ---- Kelengkapan atribut (dilaporkan)
        n_t = len(titles)
        dq(c, run_id, "Kelengkapan atribut", "score kosong", n_t, int(titles["score"].isna().sum()), "WARN", "Dilaporkan")
        n_unk = int((bridges["demographic"]["value"] == "Unknown").sum())
        dq(c, run_id, "Kelengkapan atribut", "demografi Unknown", n_t, n_unk, "WARN", "Dilaporkan")

        # ---------------- Webtoon ----------------
        wt["title_id"] = pd.to_numeric(wt["title_id"], errors="coerce")
        wt = wt[wt["title_id"].notna()].copy()
        wt["title_id"] = wt["title_id"].astype("int64")
        before = wt["title"].copy()
        wt["title"] = wt["title"].map(fix_text)                      # T8
        n_fixed = int((before != wt["title"]).sum())
        dq(c, run_id, "Validitas", "karakter rusak pada judul Webtoon diperbaiki", len(wt), n_fixed,
           "PASS", "Perbaikan encoding" if n_fixed else "")
        for col in ("subscribers", "views", "likes"):               # T7
            wt[col] = wt[col].map(parse_count)
        wt["episode_length_est"] = pd.to_numeric(wt["length"], errors="coerce")  # T12
        # T9: kolom rating tidak dimuat (semua 0.0)
        wt["genre_name"] = wt["genre"].astype(str).str.strip().str.upper().map(WT_GENRE_MAP).fillna("Other")  # T10
        for col in ("status", "weekdays"):
            wt[col] = wt[col].fillna("Unknown")

        # T11: title matching Webtoon <-> MAL (Manhwa)
        manhwa = titles[titles["item_type"] == "Manhwa"].copy()
        manhwa["n"] = manhwa["title"].map(norm_title)
        manhwa = manhwa[manhwa["n"] != ""]
        wt["n"] = wt["title"].map(norm_title)
        wt_norms = set(wt.loc[wt["n"] != "", "n"])
        flagged_ids = set(manhwa.loc[manhwa["n"].isin(wt_norms), "id"])      # penanda in_webtoon (estimasi)
        best = manhwa.sort_values("members", ascending=False).drop_duplicates("n").set_index("n")["id"]
        wt["mal_id"] = wt["n"].map(best)
        titles["in_webtoon_flag"] = titles["id"].isin(flagged_ids)
        n_manhwa = len(manhwa)
        dq(c, run_id, "Ketepatan pencocokan", "manhwa MAL yang cocok dengan Webtoon (estimasi)", n_manhwa,
           len(flagged_ids), "WARN", "Tinjau sampel manual (false positive)")
        src_flag = (titles["in_webtoon"].astype(str).str.lower() == "true").sum()
        log.info("Pembanding: kolom in_webtoon pada sumber = %s, hasil title matching = %s", src_flag, len(flagged_ids))

    out.update(titles=titles, bridges=bridges, wt=wt)
    log.info("Transform selesai: %s judul MAL, %s judul Webtoon", len(titles), len(wt))
    return out


# --------------------------------------------------------------------------
# LOAD ke data warehouse (satu transaksi; gagal = rollback)
# --------------------------------------------------------------------------
def build_dim_date(titles, load_date: date) -> pd.DataFrame:
    years = [load_date.year]
    for col in ("start_dt", "end_dt"):
        s = titles[col].dropna()
        if len(s):
            years += [int(s.min().year), int(s.max().year)]
    rng = pd.date_range(f"{min(years)}-01-01", f"{max(years)}-12-31", freq="D")
    d = pd.DataFrame({"full_date": rng})
    d["date_key"] = d["full_date"].dt.strftime("%Y%m%d").astype(int)
    d["month"], d["quarter"], d["year"] = d["full_date"].dt.month, d["full_date"].dt.quarter, d["full_date"].dt.year
    d["decade"] = d["year"] // 10 * 10
    d["full_date"] = d["full_date"].dt.date
    unknown = pd.DataFrame([{"date_key": -1, "full_date": None, "month": None, "quarter": None, "year": None, "decade": None}])
    return pd.concat([unknown, d[["date_key", "full_date", "month", "quarter", "year", "decade"]]], ignore_index=True)


def insert_df(conn, df, table, schema="dw"):
    to_db(df, table, conn, schema=schema, chunksize=1000)


def upsert_names(conn, table, col, names):
    names = sorted({str(n) for n in names})
    conn.execute(text(f"INSERT INTO dw.{table}({col}) SELECT unnest(CAST(:n AS text[])) ON CONFLICT({col}) DO NOTHING"),
                 {"n": names})
    return dict(conn.execute(text(f"SELECT {col}, {col.replace('_name','_key')} FROM dw.{table}")).all())


def load_dw(eng, t, run_id):
    titles, bridges, wt = t["titles"], t["bridges"], t["wt"]
    load_date = date.today()
    snapshot_key = int(load_date.strftime("%Y%m%d"))
    with eng.begin() as c:
        # 1. Bersihkan fakta dan bridge (full reload), lalu muat dimensi (SCD Type 1)
        c.execute(text("TRUNCATE dw.fact_title_stats, dw.fact_genre_demographic, dw.fact_webtoon_stats, "
                       "dw.bridge_title_genre, dw.bridge_title_theme, dw.bridge_title_demographic, "
                       "dw.bridge_title_author RESTART IDENTITY"))
        dd = build_dim_date(titles, load_date)
        c.execute(text("CREATE TEMP TABLE tmp_date ON COMMIT DROP AS SELECT * FROM dw.dim_date WITH NO DATA"))
        to_db(dd, "tmp_date", c)
        c.execute(text("INSERT INTO dw.dim_date SELECT * FROM tmp_date ON CONFLICT (date_key) DO NOTHING"))

        genre_names = set(bridges["genre"]["value"]) | set(wt["genre_name"]) | {"Unknown", "Other"}
        gmap = upsert_names(c, "dim_genre", "genre_name", genre_names)
        tmap = upsert_names(c, "dim_theme", "theme_name", set(bridges["theme"]["value"]) | {"Unknown"})
        dmap = upsert_names(c, "dim_demographic", "demographic_name", set(bridges["demographic"]["value"]) | {"Unknown"})
        amap = upsert_names(c, "dim_author", "author_name", set(bridges["author"]["value"]) | {"Unknown"})

        # 2. dim_title (upsert berdasarkan mal_id)
        dt = titles[["id", "title", "item_type", "status", "serialization", "in_webtoon_flag", "mal_link"]].rename(
            columns={"id": "mal_id"})
        c.execute(text("CREATE TEMP TABLE tmp_title ON COMMIT DROP AS SELECT mal_id,title,item_type,status,"
                       "serialization,in_webtoon_flag,mal_link FROM dw.dim_title WITH NO DATA"))
        to_db(dt, "tmp_title", c)
        c.execute(text("""
            INSERT INTO dw.dim_title(mal_id,title,item_type,status,serialization,in_webtoon_flag,mal_link)
            SELECT mal_id,title,item_type,status,serialization,in_webtoon_flag,mal_link FROM tmp_title
            ON CONFLICT (mal_id) DO UPDATE SET title=EXCLUDED.title, item_type=EXCLUDED.item_type,
              status=EXCLUDED.status, serialization=EXCLUDED.serialization,
              in_webtoon_flag=EXCLUDED.in_webtoon_flag, mal_link=EXCLUDED.mal_link"""))
        title_key = dict(c.execute(text("SELECT mal_id, title_key FROM dw.dim_title")).all())

        # 3. dim_webtoon (upsert berdasarkan webtoon_title_id)
        dw_ = pd.DataFrame({
            "webtoon_title_id": wt["title_id"], "title": wt["title"], "status": wt["status"], "weekdays": wt["weekdays"],
            "title_key": wt["mal_id"].map(lambda m: title_key.get(int(m)) if pd.notna(m) else None)})
        c.execute(text("CREATE TEMP TABLE tmp_wt ON COMMIT DROP AS SELECT webtoon_title_id,title,status,weekdays,"
                       "title_key FROM dw.dim_webtoon WITH NO DATA"))
        to_db(dw_, "tmp_wt", c)
        c.execute(text("""
            INSERT INTO dw.dim_webtoon(webtoon_title_id,title,status,weekdays,title_key)
            SELECT webtoon_title_id,title,status,weekdays,title_key FROM tmp_wt
            ON CONFLICT (webtoon_title_id) DO UPDATE SET title=EXCLUDED.title, status=EXCLUDED.status,
              weekdays=EXCLUDED.weekdays, title_key=EXCLUDED.title_key"""))
        web_key = dict(c.execute(text("SELECT webtoon_title_id, webtoon_key FROM dw.dim_webtoon")).all())

        # 4. Bridge
        for kind, tbl, keymap, kcol in (("genre", "bridge_title_genre", gmap, "genre_key"),
                                        ("theme", "bridge_title_theme", tmap, "theme_key"),
                                        ("demographic", "bridge_title_demographic", dmap, "demographic_key"),
                                        ("author", "bridge_title_author", amap, "author_key")):
            b = bridges[kind]
            df = pd.DataFrame({"title_key": b["id"].map(title_key), kcol: b["value"].map(keymap)})
            if df.isna().any().any():
                raise ETLError("FK_VIOLATION", f"Kunci tidak ditemukan saat memuat {tbl}")
            insert_df(c, df.drop_duplicates(), tbl)
            log.info("Load: dw.%s %s baris", tbl, len(df.drop_duplicates()))

        # 5. fact_title_stats
        ft = pd.DataFrame({
            "title_key": titles["id"].map(title_key), "start_date_key": titles["start_date_key"],
            "end_date_key": titles["end_date_key"], "score": titles["score"], "scored_by": titles["scored_by"],
            "ranked": titles["ranked"], "popularity": titles["popularity"], "members": titles["members"],
            "favorited": titles["favorited"], "chapters": titles["chapters"], "volumes": titles["volumes"]})
        for col in ("scored_by", "ranked", "popularity", "members", "favorited", "chapters", "volumes"):
            ft[col] = ft[col].round().astype("Int64")
        insert_df(c, ft, "fact_title_stats")
        log.info("Load: dw.fact_title_stats %s baris", len(ft))

        # 6. fact_genre_demographic (agregasi bridge x fakta)
        c.execute(text("""
            INSERT INTO dw.fact_genre_demographic(genre_key,demographic_key,title_count,total_members,total_favorited,avg_score)
            SELECT bg.genre_key, bd.demographic_key, COUNT(DISTINCT f.title_key), SUM(f.members),
                   SUM(f.favorited), ROUND(AVG(f.score),2)
            FROM dw.bridge_title_genre bg
            JOIN dw.bridge_title_demographic bd USING (title_key)
            JOIN dw.fact_title_stats f USING (title_key)
            GROUP BY bg.genre_key, bd.demographic_key"""))
        log.info("Load: dw.fact_genre_demographic %s baris",
                 c.execute(text("SELECT COUNT(*) FROM dw.fact_genre_demographic")).scalar())

        # 7. fact_webtoon_stats (snapshot = tanggal muat)
        fw = pd.DataFrame({
            "webtoon_key": wt["title_id"].map(web_key), "genre_key": wt["genre_name"].map(gmap),
            "snapshot_date_key": snapshot_key, "subscribers": wt["subscribers"], "views": wt["views"],
            "likes": wt["likes"], "episode_length_est": wt["episode_length_est"]})
        fw["episode_length_est"] = fw["episode_length_est"].round().astype("Int64")
        for col in ("subscribers", "views", "likes"):
            fw[col] = fw[col].astype("Int64")
        insert_df(c, fw, "fact_webtoon_stats")
        log.info("Load: dw.fact_webtoon_stats %s baris", len(fw))


def refresh_mart(eng):
    with eng.begin() as c:
        views = [r[0] for r in c.execute(text(
            "SELECT matviewname FROM pg_matviews WHERE schemaname='mart' ORDER BY matviewname")).all()]
        if not views:
            log.warning("Belum ada materialized view di schema mart. Jalankan sql/02_mart.sql terlebih dahulu.")
        # urutan: view dasar dulu, mv_data_quality terakhir
        for v in sorted(views, key=lambda x: x == "mv_data_quality"):
            c.execute(text(f"REFRESH MATERIALIZED VIEW mart.{v}"))
            log.info("Mart: refresh mart.%s", v)


# --------------------------------------------------------------------------
# VALIDASI Source -> stg -> DWH -> mart
# --------------------------------------------------------------------------
def validate(eng, run_id, src_counts, mal, wt_src, t):
    titles_src = mal["titles"]
    num = lambda s: pd.to_numeric(s, errors="coerce")
    rows = []

    def add(name, a, b, tol=0):
        ok = (a is not None and b is not None and abs(float(a) - float(b)) <= tol)
        rows.append((name, a, b, "PASS" if ok else "FAIL"))

    with eng.connect() as c:
        q = lambda sql: c.execute(text(sql)).scalar()
        have_mart = q("SELECT COUNT(*) FROM pg_matviews WHERE schemaname='mart'") > 0
        add("Jumlah judul MAL: Excel vs stg", len(titles_src), q("SELECT COUNT(*) FROM stg.stg_mal_titles"))
        add("Jumlah judul MAL: Excel vs dw.dim_title", len(titles_src), q("SELECT COUNT(*) FROM dw.dim_title"))
        add("Jumlah judul MAL: Excel vs dw.fact_title_stats", len(titles_src), q("SELECT COUNT(*) FROM dw.fact_title_stats"))
        add("Total members: Excel vs fact_title_stats", num(titles_src["members"]).sum(), q("SELECT SUM(members) FROM dw.fact_title_stats"))
        add("Total favorited: Excel vs fact_title_stats", num(titles_src["favorited"]).sum(), q("SELECT SUM(favorited) FROM dw.fact_title_stats"))
        add("Judul dengan skor: Excel vs fact_title_stats", int(num(titles_src["score"]).notna().sum()), q("SELECT COUNT(score) FROM dw.fact_title_stats"))
        add("Total skor: Excel vs fact_title_stats", round(num(titles_src["score"]).sum(), 2), q("SELECT ROUND(SUM(score),2) FROM dw.fact_title_stats"), tol=0.01)
        add("Baris bridge (genre+tema+demografi): Excel vs stg", src_counts["mal_bridge"], q("SELECT COUNT(*) FROM stg.stg_mal_bridge"))
        for kind, tbl in (("genre", "bridge_title_genre"), ("theme", "bridge_title_theme"), ("demographic", "bridge_title_demographic")):
            add(f"Baris {tbl}: Excel vs dw", len(mal[kind]), q(f"SELECT COUNT(*) FROM dw.{tbl}"))
        add("Judul Webtoon: Excel vs stg", len(wt_src), q("SELECT COUNT(*) FROM stg.stg_webtoon"))
        add("Judul Webtoon: Excel vs dw.dim_webtoon", len(wt_src), q("SELECT COUNT(*) FROM dw.dim_webtoon"))
        add("Judul Webtoon: Excel vs dw.fact_webtoon_stats", len(wt_src), q("SELECT COUNT(*) FROM dw.fact_webtoon_stats"))
        for col in ("subscribers", "views", "likes"):
            add(f"Total {col} Webtoon: Excel vs fact_webtoon_stats", wt_src[col].map(parse_count).sum(), q(f"SELECT SUM({col}) FROM dw.fact_webtoon_stats"))
        add("Manhwa cocok Webtoon: kolom in_webtoon sumber vs hasil matching",
            int((titles_src["in_webtoon"].astype(str).str.lower() == "true").sum()), q("SELECT COUNT(*) FROM dw.dim_title WHERE in_webtoon_flag"))
        add("Orphan foreign key (bridge tanpa judul)", 0, q("SELECT COUNT(*) FROM dw.bridge_title_genre b LEFT JOIN dw.dim_title t USING(title_key) WHERE t.title_key IS NULL"))
        exp_gd = len(set(map(tuple, pd.merge(t["bridges"]["genre"], t["bridges"]["demographic"], on="id")[["value_x", "value_y"]].values)))
        add("Kombinasi genre x demografi: hitung ulang vs fact_genre_demographic", exp_gd, q("SELECT COUNT(*) FROM dw.fact_genre_demographic"))
        if have_mart:
            add("Mart: mv_title_detail vs dim_title", q("SELECT COUNT(*) FROM dw.dim_title"), q("SELECT COUNT(*) FROM mart.mv_title_detail"))
            add("Mart: mv_overview_kpi.total_titles vs dim_title", q("SELECT COUNT(*) FROM dw.dim_title"), q("SELECT total_titles FROM mart.mv_overview_kpi"))
            add("Mart: total members mv_genre_demographic (per demografi Seinen) vs fact",
                q("SELECT COALESCE(SUM(total_members),0) FROM dw.fact_genre_demographic f JOIN dw.dim_demographic d USING(demographic_key) WHERE d.demographic_name='Seinen'"),
                q("SELECT COALESCE(SUM(total_members),0) FROM mart.mv_genre_demographic WHERE demographic_name='Seinen'"))
            add("Mart: mv_webtoon_title vs fact_webtoon_stats", q("SELECT COUNT(*) FROM dw.fact_webtoon_stats"), q("SELECT COUNT(*) FROM mart.mv_webtoon_title"))
        else:
            log.warning("Validasi mart dilewati: mart belum dibuat.")

    with eng.begin() as c:
        for name, a, b, st in rows:
            c.execute(text("INSERT INTO dw.etl_validation_log(run_id,check_name,source_value,target_value,status) VALUES (:r,:n,:a,:b,:s)"),
                      {"r": run_id, "n": name, "a": None if a is None else float(a), "b": None if b is None else float(b), "s": st})
    width = max(len(r[0]) for r in rows)
    report = ["", "HASIL VALIDASI SOURCE -> STG -> DW -> MART", "-" * (width + 40)]
    for name, a, b, st in rows:
        report.append(f"{name:<{width}} | {a!s:>14} | {b!s:>14} | {st}")
    failed = [r for r in rows if r[3] != "PASS"]
    report.append(f"Ringkasan: {len(rows) - len(failed)} PASS, {len(failed)} FAIL")
    text_report = "\n".join(report)
    (BASE / "logs" / f"validation_{RUN_TAG}.txt").write_text(text_report, encoding="utf-8")
    for line in report:
        log.info(line)
    return failed


# --------------------------------------------------------------------------
def main() -> int:
    eng = db_engine()
    try:
        run_id = start_run(eng)
    except Exception as e:
        log.error("Tidak bisa terhubung ke database (%s). Periksa .env dan pastikan PostgreSQL berjalan.", e)
        return 2
    log.info("ETL KomikNusa dimulai | run_id=%s | log=%s", run_id, LOG_FILE.name)
    stage = "START"
    try:
        with eng.connect() as c:
            enc = c.execute(text("SHOW server_encoding")).scalar()
        if enc.upper() != "UTF8":
            raise ETLError("DB_ENCODING", f"Database harus berencoding UTF8 (sekarang {enc}). "
                           "Buat ulang database dengan: CREATE DATABASE komiknusa ENCODING 'UTF8' TEMPLATE template0;")
        stage = "EXTRACT"
        set_stage(eng, run_id, stage)
        src_counts, mal, wt_src = extract_to_stg(eng, run_id)

        stage = "TRANSFORM"
        set_stage(eng, run_id, stage)
        t = transform(eng, run_id)

        stage = "LOAD"
        set_stage(eng, run_id, stage)
        load_dw(eng, t, run_id)

        stage = "MART"
        set_stage(eng, run_id, stage)
        refresh_mart(eng)

        stage = "VALIDATE"
        set_stage(eng, run_id, stage)
        failed = validate(eng, run_id, src_counts, mal, wt_src, t)
        if failed:
            raise ETLError("VALIDATION_FAILED", f"{len(failed)} pemeriksaan validasi gagal: " + "; ".join(f[0] for f in failed))

        finish_run(eng, run_id, "SUCCESS", "Semua tahap selesai")
        log.info("ETL SELESAI dengan sukses | run_id=%s", run_id)
        return 0
    except ETLError as e:
        log.error("ETL GAGAL di tahap %s [%s]: %s", stage, e.error_type, e)
        log_error(eng, run_id, stage, e.error_type, str(e))
        finish_run(eng, run_id, "FAILED", str(e)[:500])
        notify(f"[KomikNusa ETL] GAGAL di tahap {stage}", f"{e.error_type}: {e}\nLog: {LOG_FILE}")
        return 1
    except Exception as e:
        log.error("ETL GAGAL di tahap %s: %s", stage, e)
        log.debug(traceback.format_exc())
        log_error(eng, run_id, stage, type(e).__name__, f"{e}\n{traceback.format_exc()}")
        finish_run(eng, run_id, "FAILED", str(e)[:500])
        notify(f"[KomikNusa ETL] GAGAL di tahap {stage}", f"{type(e).__name__}: {e}\nLog: {LOG_FILE}")
        return 1
    except KeyboardInterrupt:
        log.error("ETL dihentikan manual di tahap %s", stage)
        finish_run(eng, run_id, "FAILED", f"Dihentikan manual di tahap {stage}")
        return 130


if __name__ == "__main__":
    sys.exit(main())
