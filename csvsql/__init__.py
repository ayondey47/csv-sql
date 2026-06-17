"""Run SQL queries directly against CSV files via in-memory SQLite."""

from .engine import (
    load_csvs,
    load_csv_to_table,
    run_query,
    infer_type,
    QueryResult,
)

__all__ = [
    "load_csvs",
    "load_csv_to_table",
    "run_query",
    "infer_type",
    "QueryResult",
]
__version__ = "1.0.0"
