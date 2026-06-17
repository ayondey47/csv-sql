"""Command-line interface for csv-sql.

Usage:
    python cli.py sample_data/customers.csv sample_data/orders.csv \
        -q "SELECT c.name, SUM(o.amount) total
            FROM customers c JOIN orders o ON o.customer_id = c.id
            GROUP BY c.name ORDER BY total DESC"

    python cli.py data.csv --tables      # list tables and their columns
"""

from __future__ import annotations

import argparse
import sqlite3

from csvsql import load_csvs, run_query


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Query CSV files with SQL via in-memory SQLite."
    )
    parser.add_argument("csv_paths", nargs="+", help="CSV files to load as tables")
    parser.add_argument("-q", "--query", help="SQL query to run")
    parser.add_argument("--tables", action="store_true",
                        help="List the loaded tables and their columns, then exit")
    args = parser.parse_args(argv)

    try:
        conn = load_csvs(args.csv_paths)
    except FileNotFoundError as exc:
        print(f"File not found: {exc.filename}")
        return 2

    if args.tables or not args.query:
        names = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        for name in names:
            cols = [r[1] for r in conn.execute(f'PRAGMA table_info("{name}")')]
            print(f"{name}({', '.join(cols)})")
        if not args.query:
            return 0

    try:
        result = run_query(conn, args.query)
    except sqlite3.Error as exc:
        print(f"SQL error: {exc}")
        return 1

    print(result.as_table())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
