import argparse
from pathlib import Path

from frontier_pulse.ingest import fetch_entries
from frontier_pulse.store import initialize_database, store_entries

DEFAULT_FEED_URL = "https://huggingface.co/blog/feed.xml"
DEFAULT_DATABASE = Path("data/frontier-pulse.sqlite3")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch a feed into local SQLite storage.")
    parser.add_argument("--feed-url", default=DEFAULT_FEED_URL)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    args = parser.parse_args()

    args.database.parent.mkdir(parents=True, exist_ok=True)
    initialize_database(args.database)
    entries = fetch_entries(args.feed_url)
    inserted = store_entries(args.database, entries)
    print(f"Found {len(entries)} entries; inserted {inserted}; skipped {len(entries) - inserted}.")
