import os
import sqlite3
import subprocess
import sys

from contextlib import closing
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_default_database_location():

    environment = os.environ.copy()

    environment.pop(
        "TRADING_JOURNAL_DATABASE_PATH",
        None
    )

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import database; print(database.DATABASE_NAME)",
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )

    expected = PROJECT_ROOT / "trading_journal.db"

    assert Path(result.stdout.strip()).resolve() == (
        expected.resolve()
    )


def test_custom_database_location(tmp_path):

    custom_database = tmp_path / "custom_journal.db"

    environment = os.environ.copy()

    environment["TRADING_JOURNAL_DATABASE_PATH"] = str(
        custom_database
    )

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import database; "
                "database.initialize_database(); "
                "print(database.DATABASE_NAME)"
            ),
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )

    assert Path(result.stdout.strip()).resolve() == (
        custom_database.resolve()
    )

    assert custom_database.is_file()

    with closing(
        sqlite3.connect(custom_database)
    ) as connection:

        tables = {
            row[0]
            for row in connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
            """).fetchall()
        }

    assert "users" in tables

    assert "trades" in tables