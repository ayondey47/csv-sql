# csv-sql

[![tests](https://github.com/ayondey47/csv-sql/actions/workflows/tests.yml/badge.svg)](https://github.com/ayondey47/csv-sql/actions/workflows/tests.yml)

Run **real SQL** against CSV files. `csv-sql` loads one or more CSVs into an
in-memory SQLite database — each file becomes a table named after it — so you can
use JOINs, GROUP BY, aggregates, and subqueries to answer analyst questions about
flat files.

Column types are inferred (INTEGER / REAL / TEXT), so `SUM`, `AVG`, and numeric
`WHERE` comparisons behave correctly instead of treating everything as strings.

## Install

Python 3.10+ standard library only (uses the built-in `sqlite3`).

```bash
git clone https://github.com/ayondey47/csv-sql.git
cd csv-sql
```

## Usage

```bash
# List the tables and columns that were loaded
python cli.py sample_data/customers.csv sample_data/orders.csv --tables

# Join two CSVs and aggregate
python cli.py sample_data/customers.csv sample_data/orders.csv -q \
  "SELECT c.name, c.city, COUNT(o.id) AS orders, SUM(o.amount) AS total
   FROM customers c JOIN orders o ON o.customer_id = c.id
   GROUP BY c.id ORDER BY total DESC"
```

```
name           city      orders  total
-------------  --------  ------  ------
Alice Johnson  New York  3       635.75
David Park     Houston   1       500.0
Bob Smith      Chicago   2       445.0
Carol Lee      New York  2       180.0
```

File names become table names (`orders.csv` → `orders`); spaces and other unsafe
characters in file or column names are sanitized to underscores.

## Library use

```python
from csvsql import load_csvs, run_query

conn = load_csvs(["customers.csv", "orders.csv"])
result = run_query(conn, "SELECT city, COUNT(*) FROM customers GROUP BY city")
result.columns      # ['city', 'COUNT(*)']
result.rows         # [('Chicago', 2), ('Houston', 1), ('New York', 2)]
print(result.as_table())
```

## Tests

```bash
python -m pytest
```

14 tests cover type inference, table creation from filenames, simple SELECTs,
numeric aggregates, JOIN + GROUP BY, NULL handling for blanks, and identifier
sanitization.

## License

MIT — see [LICENSE](LICENSE).
