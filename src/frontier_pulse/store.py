import sqlite3
from pathlib import Path

from frontier_pulse.ingest import FeedEntry


SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY,
    url TEXT NOT NULL UNIQUE CHECK (length(trim(url)) > 0),
    title TEXT NOT NULL,
    published TEXT
)
"""


def initialize_database(database: str | Path) -> None:
    """Create the initial article table if it does not exist."""
    with sqlite3.connect(database) as connection:
        connection.execute(SCHEMA)


def store_entries(database: str | Path, entries: list[FeedEntry]) -> int:
    """Store new entries atomically; return the number of inserted rows."""
    with sqlite3.connect(database) as connection:
        cursor = connection.executemany(
            """
            INSERT INTO articles (url, title, published)
            VALUES (?, ?, ?)
            ON CONFLICT(url) DO NOTHING
            """,
            [(entry.link, entry.title, entry.published) for entry in entries],
        )
        return cursor.rowcount


def count_articles(database: str | Path) -> int:
    """Return the current number of stored articles."""
    with sqlite3.connect(database) as connection:
        (count,) = connection.execute("SELECT COUNT(*) FROM articles").fetchone()
        return count
