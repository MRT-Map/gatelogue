from pathlib import Path

import duckdb
from duckdb import DuckDBPyConnection


def create(database: Path | str = ":memory:") -> DuckDBPyConnection:
    con = duckdb.connect(database)
    con.execute((Path(__file__).parent / "create.sql").read_text())
    return con
