import json

import httpx
import pytest

from frontier_pulse.summarize import (
    DEFAULT_NUM_CTX,
    MAX_EXCERPT_CHARS,
    ArticleEvidence,
    SummaryError,
    summarize,
)
from frontier_pulse.extraction import EvidenceProvenance, EvidenceText


def _evidence(title, url, text):
    return ArticleEvidence(
        title,
        url,
        EvidenceText(text, EvidenceProvenance.ARTICLE_PAGE, url),
    )


def _mock_client(content):
    def handler(request):
        payload = json.loads(request.content)
        assert request.url.path == "/api/chat"
        assert payload["stream"] is False
        assert "tools" not in payload
        assert payload["options"]["temperature"] == 0
        assert payload["options"]["num_ctx"] == DEFAULT_NUM_CTX
        body = {"message": {"content": json.dumps(content)}}
        return httpx.Response(200, json=body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_summary_is_structured_and_quote_must_be_supported():
    excerpt = "The service reduced p99 latency by 20 percent using request batching."
    content = {
        "summary": "The service reduced its p99 latency.",
        "takeaway": "Batching can improve tail latency.",
        "evidence_quote": "reduced p99 latency by 20 percent",
        "uncertainty": "The excerpt does not describe the workload.",
    }
    with _mock_client(content) as client:
        result = summarize(
            _evidence("Batching", "https://example.org/a", excerpt),
            model="test-model",
            client=client,
        )

    assert result.evidence_quote in excerpt
    assert result.model == "test-model"
    assert result.prompt_version == "summary-v3"
    assert result.input_chars == len(excerpt)
    assert result.evidence_provenance == "article_page"
    assert result.evidence_url == "https://example.org/a"
    assert result.evidence_truncated is False
    assert result.selection_note is None


def test_rejects_quote_not_found_in_excerpt():
    content = {
        "summary": "Summary.",
        "takeaway": "Takeaway.",
        "evidence_quote": "Invented benchmark result.",
        "uncertainty": "Unknown.",
    }
    with _mock_client(content) as client, pytest.raises(SummaryError, match="quote"):
        summarize(
            _evidence("Title", "https://example.org/a", "Only source text."),
            client=client,
        )


def test_caps_excerpt_before_sending():
    excerpt = "x" * (MAX_EXCERPT_CHARS + 500)
    content = {
        "summary": "Summary.",
        "takeaway": "Takeaway.",
        "evidence_quote": "x",
        "uncertainty": "Unknown.",
    }
    with _mock_client(content) as client:
        result = summarize(_evidence("Title", "https://example.org/a", excerpt), client=client)

    assert result.input_chars == MAX_EXCERPT_CHARS
    assert result.evidence_truncated is True


def test_empty_excerpt_is_rejected_without_model_call():
    with pytest.raises(SummaryError, match="empty"):
        summarize(_evidence("Title", "https://example.org/a", " \n "))
