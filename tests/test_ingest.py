from unittest.mock import patch

import httpx

from frontier_pulse.ingest import fetch_entries


def test_fetch_entries_retains_feed_summary_as_fallback_evidence():
    url = "https://example.org/feed.xml"
    body = b"""<?xml version="1.0"?>
    <rss version="2.0"><channel><title>Example</title>
    <link>https://example.org/</link><description>Feed</description>
    <item><title>Article</title><link>https://example.org/article</link>
    <description><![CDATA[<p>Feed excerpt with <b>technical detail</b>.</p>]]></description>
    <pubDate>Mon, 07 Dec 2026 12:00:00 GMT</pubDate></item>
    </channel></rss>"""
    request = httpx.Request("GET", url)
    response = httpx.Response(200, request=request, content=body)

    with patch("frontier_pulse.ingest.httpx.get", return_value=response):
        entries = fetch_entries(url)

    assert len(entries) == 1
    assert entries[0].title == "Article"
    assert entries[0].summary == "<p>Feed excerpt with <b>technical detail</b>.</p>"
