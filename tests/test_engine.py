"""Tests for the csv-sql engine."""

import sqlite3

import pytest

from csvsql import (
    infer_type,
    load_csv_to_table,
    load_csvs,
    run_query,
)


@pytest.mark.parametrize(
    "values,expected",
    [
        (["1", "2", "3"], "INTEGER"),
        (["1.5", "2", "3"], "REAL"),
        (["1", "x", "3"], "TEXT"),
        (["", "", ""], "TEXT"),
        (["10", "", "20"], "INTEGER"),
    ],
)
def test_infer_type(values, expected):
    assert infer_type(values) == expected


def _write(path, text):
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def db(tmp_path):
    _write(tmp_path / "customers.csv",
           "id,name\n1,Alice\n2,Bob\n3,Carol\n")
    _write(tmp_path / "orders.csv",
           "id,customer_id,amount\n1,1,100.0\n2,1,50.5\n3,2,25.0\n")
    return load_csvs([str(tmp_path / "customers.csv"),
                      str(tmp_path / "orders.csv")])


def test_tables_created_from_filenames(db):
    names = {r[0] for r in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert names == {"customers", "orders"}


def test_simple_select(db):
    result = run_query(db, "SELECT name FROM customers ORDER BY id")
    assert result.columns == ["name"]
    assert [r[0] for r in result.rows] == ["Alice", "Bob", "Carol"]


def test_numeric_aggregate(db):
    # amount must be REAL for SUM to work numerically.
    result = run_query(db, "SELECT SUM(amount) FROM orders")
    assert result.rows[0][0] == pytest.approx(175.5)


def test_join_and_group_by(db):
    result = run_query(db, """
        SELECT c.name, SUM(o.amount) AS total
        FROM customers c JOIN orders o ON o.customer_id = c.id
        GROUP BY c.name ORDER BY total DESC
    """)
    assert result.rows[0] == ("Alice", 150.5)


def test_where_with_numeric_comparison(db):
    result = run_query(db, "SELECT COUNT(*) FROM orders WHERE amount > 40")
    assert result.rows[0][0] == 2


def test_blank_becomes_null(tmp_path):
    _write(tmp_path / "t.csv", "a,b\n1,\n2,5\n")
    conn = sqlite3.connect(":memory:")
    load_csv_to_table(conn, str(tmp_path / "t.csv"))
    nulls = run_query(conn, "SELECT COUNT(*) FROM t WHERE b IS NULL")
    assert nulls.rows[0][0] == 1


def test_sanitizes_bad_identifiers(tmp_path):
    _write(tmp_path / "weird name.csv", "first col,2nd\nx,y\n")
    conn = sqlite3.connect(":memory:")
    table = load_csv_to_table(conn, str(tmp_path / "weird name.csv"))
    assert table == "weird_name"
    # Columns were sanitized too and the row is queryable.
    result = run_query(conn, 'SELECT first_col FROM weird_name')
    assert result.rows[0][0] == "x"


def test_as_table_renders(db):
    text = run_query(db, "SELECT * FROM customers").as_table()
    assert "name" in text
    assert "Alice" in text


def test_empty_file_raises(tmp_path):
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    conn = sqlite3.connect(":memory:")
    with pytest.raises(ValueError):
        load_csv_to_table(conn, str(tmp_path / "empty.csv"))
