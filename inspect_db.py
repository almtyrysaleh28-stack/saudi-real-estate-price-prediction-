"""Writes db_report.txt describing a SQLite file: tables, columns, row counts, nulls,
value counts for small categorical columns, numeric ranges, and a few sample rows.
Personal columns (user.*, phone, names) are never printed.
Usage:  python inspect_db.py   (finds the file by itself)  or  python inspect_db.py path\\to\\file
"""
import sqlite3
import sys

PRIVATE = ("user.", "phone", "rega")
SKIP_PROFILE = ("description", "title", "uri", "url", "image", "img", "logo", "name")


def q(name):
    return '"' + name.replace('"', '""') + '"'


def is_private(col):
    c = col.lower()
    return any(k in c for k in PRIVATE)


import zipfile
from pathlib import Path

SQLITE_MAGIC = b"SQLite format 3\x00"


def looks_like_sqlite(p):
    try:
        with open(p, "rb") as f:
            return f.read(16) == SQLITE_MAGIC
    except OSError:
        return False


def find_db():
    """Look in ./data and the Downloads folders for a SQLite file (also inside a .zip)."""
    home = Path.home()
    dirs = [Path("data"), home / "Downloads", home / "OneDrive" / "Downloads", home / "Desktop", Path(".")]
    found = []
    for d in dirs:
        if not d.is_dir():
            continue
        for p in d.glob("*"):
            if p.is_file() and p.stat().st_size > 5_000_000 and looks_like_sqlite(p):
                found.append(p)
    if not found:
        for d in dirs:
            if not d.is_dir():
                continue
            for z in d.glob("*.zip"):
                try:
                    with zipfile.ZipFile(z) as zf:
                        for info in zf.infolist():
                            if info.file_size > 5_000_000 and info.filename.lower().endswith((".sqlite", ".sqlite3", ".db")):
                                Path("data").mkdir(exist_ok=True)
                                print("Extracting", info.filename, "from", z.name, "... please wait")
                                found.append(Path(zf.extract(info, "data")))
                except (zipfile.BadZipFile, OSError):
                    pass
    return max(found, key=lambda p: p.stat().st_size) if found else None


def main(path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    out = []
    w = out.append
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    w(f"FILE: {path}")
    w(f"TABLES: {tables}\n")
    for t in tables:
        cols = con.execute(f"PRAGMA table_info({q(t)})").fetchall()  # cid, name, type, ...
        n = con.execute(f"SELECT COUNT(*) FROM {q(t)}").fetchone()[0]
        w("=" * 70)
        w(f"TABLE {t}: {n} rows, {len(cols)} columns")
        w("=" * 70)
        if n == 0:
            continue
        names = [c[1] for c in cols]
        nulls = con.execute("SELECT " + ", ".join(f"SUM({q(c)} IS NULL)" for c in names) + f" FROM {q(t)}").fetchone()
        w("\nCOLUMNS (name | declared type | % null):")
        for c, nn in zip(cols, nulls):
            w(f"  {c[1]} | {c[2]} | {100.0 * (nn or 0) / n:.1f}%")

        num = [c[1] for c in cols if (c[2] or "").upper().startswith(("INT", "REAL", "FLOAT", "NUM", "DOUBLE")) and not is_private(c[1])]
        if num:
            sel = []
            for c in num:
                sel += [f"MIN({q(c)})", f"MAX({q(c)})", f"AVG({q(c)})"]
            vals = con.execute("SELECT " + ", ".join(sel) + f" FROM {q(t)}").fetchone()
            w("\nNUMERIC COLUMNS (min | max | average):")
            for i, c in enumerate(num):
                mn, mx, av = vals[3 * i: 3 * i + 3]
                av = f"{av:,.2f}" if av is not None else None
                w(f"  {c} | {mn} | {mx} | {av}")

        w("\nSMALL CATEGORICAL COLUMNS (value: count):")
        for c in names:
            if is_private(c) or any(k in c.lower() for k in SKIP_PROFILE):
                continue
            distinct = con.execute(f"SELECT DISTINCT {q(c)} FROM {q(t)} LIMIT 16").fetchall()
            if len(distinct) <= 15:
                rows = con.execute(f"SELECT {q(c)}, COUNT(*) FROM {q(t)} GROUP BY {q(c)} ORDER BY 2 DESC").fetchall()
                w(f"  {c}: " + ", ".join(f"{v!r}: {k}" for v, k in rows))

        safe = [c for c in names if not is_private(c)]
        w("\nSAMPLE ROWS (private columns hidden, long text cut):")
        cur = con.execute(f"SELECT {', '.join(q(c) for c in safe)} FROM {q(t)} LIMIT 5")
        for row in cur.fetchall():
            w("  " + " | ".join(f"{c}={str(v)[:40]}" for c, v in zip(safe, row)))
        w("")

    with open("db_report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("Done. Open db_report.txt and send it (or a screenshot of it).")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("Usage: python inspect_db.py [path\\to\\file.sqlite3]")
    db = sys.argv[1] if len(sys.argv) == 2 else find_db()
    if not db:
        sys.exit("Could not find the database file. Put it in the data folder, or run: python inspect_db.py path\\to\\file")
    print("Using:", db)
    main(str(db))
