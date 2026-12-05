#!/usr/bin/env python3
"""Membuat schema, role, tabel, dan data mart dengan menjalankan file SQL di folder sql/.
Jalankan sekali:  python init_db.py   (aman dijalankan ulang)
"""
import os, sys
from pathlib import Path
import psycopg2

BASE = Path(__file__).resolve().parent
for line in (BASE / ".env").read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

conn = psycopg2.connect(host=os.getenv("DB_HOST", "localhost"), port=os.getenv("DB_PORT", "5432"),
                        dbname=os.getenv("DB_NAME", "komiknusa"), user=os.getenv("DB_ADMIN_USER", "postgres"),
                        password=os.getenv("DB_ADMIN_PASSWORD", ""),
                        **({"sslmode": os.getenv("DB_SSLMODE")} if os.getenv("DB_SSLMODE") else {}))
conn.autocommit = True
cur = conn.cursor()
for f in (sys.argv[1:] or ["00_setup.sql", "01_ddl.sql", "02_mart.sql", "03_info_etl.sql"]):
    sql = (BASE.parent / "sql" / f).read_text(encoding="utf-8")
    sql = sql.replace("ganti_password_etl", os.getenv("DB_PASSWORD", "")).replace("ganti_password_bi", os.getenv("BI_PASSWORD", ""))
    cur.execute(sql)
    print("OK  ", f)
cur.execute("SELECT table_schema, COUNT(*) FROM information_schema.tables WHERE table_schema IN ('stg','dw','mart') GROUP BY 1 ORDER BY 1")
for r in cur.fetchall():
    print(f"schema {r[0]}: {r[1]} objek")
conn.close()
