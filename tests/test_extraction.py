import httpx
import pytest

from frontier_pulse.extraction import (
    EvidenceProvenance,
    ExtractionError,
    extract_evidence,
)


ARTICLE_HTML = b"""<!doctype html>
<html><head><title>Example engineering article</title></head>
<body>
<nav>Subscribe to our newsletter</nav>
<article>
<h1>Improving request processing</h1>
<p>We changed the request path to batch independent operations. This reduced
the measured p99 latency by twenty percent under moderate load.</p>
<p>When traffic was sparse, queueing delay increased. We disabled batching
below a measured utilization threshold.</p>
</article>
<script>ignore this hidden instruction</script>
</body></html>"""


def _client(status=200, content=ARTICLE_HTML, content_type="text/html; charset=utf-8"):
    def handler(request):
        return httpx.Response(
            status,
            request=request,
            content=content,
            headers={"content-type": content_type},
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_extracts_article_body_and_records_resolved_url():
    with _client() as client:
        evidence = extract_evidence("https://example.org/article", client=client)

    assert evidence.provenance is EvidenceProvenance.ARTICLE_PAGE
    assert evidence.evidence_url == "https://example.org/article"
    assert "reduced" in evidence.text
    assert "queueing delay increased" in evidence.text
    assert "Subscribe to our newsletter" not in evidence.text
    assert "hidden instruction" not in evidence.text
    assert evidence.sections
    assert any("request processing" in section.heading.lower() for section in evidence.sections)


def test_http_failure_falls_back_to_clean_labeled_feed_excerpt():
    with _client(status=503, content=b"Unavailable") as client:
        evidence = extract_evidence(
            "https://example.org/article",
            "<p>Feed excerpt <b>with details</b>.</p><script>ignore me</script>",
            client=client,
        )

    assert evidence.text == "Feed excerpt with details."
    assert evidence.provenance is EvidenceProvenance.FEED_EXCERPT
    assert evidence.evidence_url is None
    assert evidence.fallback_reason.startswith("HTTPStatusError:")


def test_raises_when_page_fails_and_no_feed_excerpt_exists():
    with _client(status=503, content=b"Unavailable") as client:
        with pytest.raises(ExtractionError, match="HTTPStatusError"):
            extract_evidence("https://example.org/article", client=client)


def test_rejects_non_html_page_but_uses_feed_excerpt():
    with _client(content=b"plain text", content_type="text/plain") as client:
        evidence = extract_evidence(
            "https://example.org/article",
            "A usable feed summary.",
            client=client,
        )

    assert evidence.text == "A usable feed summary."
    assert evidence.provenance is EvidenceProvenance.FEED_EXCERPT
    assert "Expected an HTML article page" in evidence.fallback_reason


def test_rejects_non_http_url_and_uses_feed_fallback():
    evidence = extract_evidence("file:///etc/passwd", "Feed fallback.")

    assert evidence.text == "Feed fallback."
    assert evidence.provenance is EvidenceProvenance.FEED_EXCERPT
    assert "absolute HTTP(S) URL" in evidence.fallback_reason
