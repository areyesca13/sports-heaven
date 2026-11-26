"""Run .sql files against the database, in filename order.

    python etl/run_sql.py                    # every file directly in sql/
    python etl/run_sql.py sql/00_schemas.sql # specific files
"""
import sys
from pathlib import Path

from db import connect

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def main(paths: list[str]) -> None:
    files = [Path(p) for p in paths] or sorted(SQL_DIR.glob("*.sql"))
    with connect() as conn:
        for f in files:
            print(f"running {f.name} ...")
            conn.execute(f.read_text(encoding="utf-8"))
        conn.commit()
    print("done")


if __name__ == "__main__":
    main(sys.argv[1:])
