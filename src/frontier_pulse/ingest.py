from dataclasses import dataclass

import feedparser
import httpx


@dataclass(frozen=True)
class FeedEntry:
    title: str
    link: str
    published: str | None
    summary: str | None = None


def fetch_entries(url: str) -> list[FeedEntry]:
    """Fetch a feed and return up to three entries in feed order."""
    response = httpx.get(url, timeout=10.0, follow_redirects=True)
    response.raise_for_status()

    feed = feedparser.parse(response.content)
    entries: list[FeedEntry] = []
    for entry in feed.entries:
        title = entry.get("title")
        link = entry.get("link")
        if not title or not link:
            continue
        entries.append(FeedEntry(title, link, entry.get("published"), entry.get("summary")))
        if len(entries) == 3:
            break
    return entries
