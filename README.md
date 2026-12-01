# Synthetic DuckDB Reconciliation

Compare two synthetic datasets keyed by unique strings. Amounts are signed 64-bit integer cents. The example uses parameterized inserts and a full outer join in an in-memory DuckDB database. The JSON groups added, removed, and changed records and sorts IDs within each group.

With Python 3.11 and DuckDB 2.0.0 installed, run:

    python reconcile.py

The output matches [fixture.json](fixture.json). With pytest 8.3.5 installed, run:

    python -m pytest -q test_reconcile.py

The original study recorded 25 passing tests using the DuckDB 2.0.0 Linux wheel. The [DuckDB Python reference commit](https://github.com/duckdb/duckdb-python/commit/83c719961098611e769dc4bab0bda2bf149a2d1e) identifies the source reviewed for this study. The installed wheel is a separate release artifact with SHA-256 5a3601121c7cc50d0b70412995634682fafcb58a0156d5d663dfd0b3bbe30a33. The study does not establish a source-build or engine-gitlink match.

DuckDB is an external dependency. Its source is distributed by its authors under the [upstream MIT license](https://github.com/duckdb/duckdb-python/blob/83c719961098611e769dc4bab0bda2bf149a2d1e/LICENSE). Obtain the package from its distributor, which provides the applicable bundled notices.
