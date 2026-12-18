"""Runs sql/queries.sql on the real database and writes reports/sql_results.md.  python -m src.run_sql"""
import sqlite3

import pandas as pd

from . import config as C
from .data import find_db


def main():
    db = C.DB_PATH or find_db()
    if not db:
        raise SystemExit("Database not found. Put it in the data folder.")
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    text = (C.ROOT / "sql" / "queries.sql").read_text(encoding="utf-8")
    out = ["# SQL results (sale listings, asking prices)\n"]
    for chunk in text.split(";"):
        if "SELECT" not in chunk.upper():
            continue
        before = chunk.upper().split("SELECT")[0]
        comments = [l.strip("- ").strip() for l in chunk[: len(before)].splitlines() if l.strip().startswith("--")]
        title = comments[-1] if comments else "Query"
        df = pd.read_sql_query(chunk, con)
        out.append(f"## {title}\n")
        out.append("| " + " | ".join(df.columns) + " |")
        out.append("|" + "---|" * len(df.columns))
        for row in df.itertuples(index=False):
            out.append("| " + " | ".join(f"{v:,.0f}" if isinstance(v, float) else str(v) for v in row) + " |")
        out.append("")
    C.REPORTS_DIR.mkdir(exist_ok=True)
    (C.REPORTS_DIR / "sql_results.md").write_text("\n".join(out), encoding="utf-8")
    print("Wrote reports/sql_results.md")


if __name__ == "__main__":
    main()
