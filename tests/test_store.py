import sqlite3

import pytest

from frontier_pulse.ingest import FeedEntry
from frontier_pulse.store import count_articles, initialize_database, store_entries


def test_rerun_does_not_insert_duplicate_urls(tmp_path):
    database = tmp_path / "articles.sqlite3"
    entries = [
        FeedEntry("First", "https://example.org/first", "Mon, 01 Dec 2026 00:00:00 GMT"),
        FeedEntry("Second", "https://example.org/second", None),
    ]
    initialize_database(database)

    assert store_entries(database, entries) == 2
    assert store_entries(database, entries) == 0
    assert count_articles(database) == 2


def test_batch_rolls_back_if_an_insert_fails(tmp_path):
    database = tmp_path / "articles.sqlite3"
    initialize_database(database)
    entries = [
        FeedEntry("First", "https://example.org/first", None),
        FeedEntry("Invalid", "", None),
    ]

    with pytest.raises(sqlite3.IntegrityError):
        store_entries(database, entries)

    assert count_articles(database) == 0
