"""Load CSV files into SQLite and query them with SQL — standard library only.

Turns one or more CSV files into tables in an in-memory SQLite database so you
can run real SQL — JOINs, GROUP BY, aggregates, subqueries — against flat files.
Each file becomes a table named after the file (``orders.csv`` -> ``orders``),
and column types are inferred (INTEGER / REAL / TEXT) so numeric comparisons and
SUM/AVG behave correctly.

This is the bridge between "I have some CSVs" and "I can answer analyst
questions about them in SQL" — a core data-analytics skill.
"""

from __future__ import annotations

import csv
import os
import re
import sqlite3
from dataclasses import dataclass


def infer_type(values) -> str:
    """Infer a SQLite column type from sample string values.

    Returns "INTEGER", "REAL", or "TEXT". Blank values are ignored; a column
    that is entirely blank defaults to TEXT.
    """
    seen = False
    all_int = True
    all_float = True
    for v in values:
        v = (v or "").strip()
        if v == "":
            continue
        seen = True
        try:
            int(v)
        except ValueError:
            all_int = False
        try:
            float(v)
        except ValueError:
            all_float = False
    if not seen:
        return "TEXT"
    if all_int:
        return "INTEGER"
    if all_float:
        return "REAL"
    return "TEXT"


def _sanitize(name: str) -> str:
    """Make a safe SQL identifier from an arbitrary string."""
    cleaned = re.sub(r"\W", "_", name.strip())
    if not cleaned or cleaned[0].isdigit():
        cleaned = "_" + cleaned
    return cleaned


def _convert(value: str, sql_type: str):
    value = (value or "").strip()
    if value == "":
        return None
    if sql_type == "INTEGER":
        return int(value)
    if sql_type == "REAL":
        return float(value)
    return value


def load_csv_to_table(conn: sqlite3.Connection, path: str, table: str | None = None) -> str:
    """Load one CSV into a new table; return the table name used."""
    table = _sanitize(table or os.path.splitext(os.path.basename(path))[0])
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        header = next(reader, None)
        if header is None:
            raise ValueError(f"{path}: empty file (no header)")
        rows = list(reader)

    columns = [_sanitize(h) for h in header]
    types = [infer_type([r[i] if i < len(r) else "" for r in rows])
             for i in range(len(columns))]

    col_defs = ", ".join(f'"{c}" {t}' for c, t in zip(columns, types))
    conn.execute(f'CREATE TABLE "{table}" ({col_defs})')
    placeholders = ", ".join("?" for _ in columns)
    converted = [
        [_convert(r[i] if i < len(r) else "", types[i]) for i in range(len(columns))]
        for r in rows
    ]
    conn.executemany(
        f'INSERT INTO "{table}" VALUES ({placeholders})', converted
    )
    conn.commit()
    return table


def load_csvs(paths) -> sqlite3.Connection:
    """Load several CSVs into a fresh in-memory database."""
    conn = sqlite3.connect(":memory:")
    for path in paths:
        load_csv_to_table(conn, path)
    return conn


@dataclass
class QueryResult:
    """Columns and rows returned by a query."""

    columns: list[str]
    rows: list[tuple]

    def as_table(self, max_rows: int = 50) -> str:
        if not self.columns:
            return "(no result)"
        widths = [len(c) for c in self.columns]
        shown = self.rows[:max_rows]
        for row in shown:
            for i, cell in enumerate(row):
                widths[i] = max(widths[i], len(str(cell)))
        header = "  ".join(c.ljust(widths[i]) for i, c in enumerate(self.columns))
        sep = "  ".join("-" * widths[i] for i in range(len(self.columns)))
        lines = [header, sep]
        for row in shown:
            lines.append("  ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row)))
        if len(self.rows) > max_rows:
            lines.append(f"... {len(self.rows) - max_rows} more row(s)")
        return "\n".join(lines)


def run_query(conn: sqlite3.Connection, sql: str) -> QueryResult:
    """Execute a SQL query and return its columns and rows."""
    cur = conn.execute(sql)
    columns = [d[0] for d in cur.description] if cur.description else []
    rows = cur.fetchall()
    return QueryResult(columns=columns, rows=rows)
