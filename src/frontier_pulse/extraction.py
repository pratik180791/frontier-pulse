"""Fetch article text with explicit provenance and a feed-excerpt fallback."""

from dataclasses import dataclass
from enum import StrEnum
from html.parser import HTMLParser
import re
from urllib.parse import urlparse
from xml.etree import ElementTree

import httpx
import trafilatura

MAX_PAGE_BYTES = 2_000_000
MAX_EVIDENCE_CHARS = 30_000
PAGE_TIMEOUT_SECONDS = 15.0


class EvidenceProvenance(StrEnum):
    ARTICLE_PAGE = "article_page"
    FEED_EXCERPT = "feed_excerpt"


class ExtractionError(RuntimeError):
    """No usable article text or feed excerpt could be extracted."""


@dataclass(frozen=True)
class EvidenceSection:
    heading: str
    paragraphs: tuple[str, ...]


@dataclass(frozen=True)
class EvidenceText:
    text: str
    provenance: EvidenceProvenance
    evidence_url: str | None
    fallback_reason: str | None = None
    truncated: bool = False
    sections: tuple[EvidenceSection, ...] = ()
    selection_note: str | None = None


class _VisibleTextParser(HTMLParser):
    """Small HTML-to-text converter for feed-provided summary fragments."""

    _HIDDEN_TAGS = {"script", "style", "noscript"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._hidden_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self._HIDDEN_TAGS:
            self._hidden_depth += 1
        elif tag in {"p", "div", "br", "li"} and not self._hidden_depth:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self._HIDDEN_TAGS and self._hidden_depth:
            self._hidden_depth -= 1
        elif tag in {"p", "div", "li"} and not self._hidden_depth:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._hidden_depth:
            self.parts.append(data)


def _feed_text(fragment: str | None) -> str:
    if not fragment:
        return ""
    parser = _VisibleTextParser()
    parser.feed(fragment)
    text = " ".join(" ".join(parser.parts).split())
    return re.sub(r"\s+([,.;:!?])", r"\1", text)


def _download_html(
    client: httpx.Client,
    url: str,
) -> tuple[str, str]:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Article URL must be an absolute HTTP(S) URL.")

    with client.stream(
        "GET",
        url,
        follow_redirects=True,
        timeout=PAGE_TIMEOUT_SECONDS,
        headers={"User-Agent": "FrontierPulse/0.1 (personal research reader)"},
    ) as response:
        response.raise_for_status()
        content_type = response.headers.get("content-type", "").lower()
        if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
            raise ValueError(f"Expected an HTML article page, got {content_type or 'unknown content type'}.")

        chunks: list[bytes] = []
        size = 0
        for chunk in response.iter_bytes():
            if size + len(chunk) > MAX_PAGE_BYTES:
                raise ValueError(f"Article page exceeds the {MAX_PAGE_BYTES}-byte limit.")
            chunks.append(chunk)
            size += len(chunk)
        html = b"".join(chunks).decode(response.encoding or "utf-8", errors="replace")
        return html, str(response.url)


def _extract_structured(html: str, url: str) -> tuple[str, tuple[EvidenceSection, ...]]:
    xml = trafilatura.extract(
        html,
        url=url,
        output_format="xml",
        include_comments=False,
        include_tables=False,
        favor_precision=True,
    )
    if not xml:
        return "", ()

    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError:
        return "", ()

    sections: list[EvidenceSection] = []
    heading = "Introduction"
    paragraphs: list[str] = []

    def flush() -> None:
        nonlocal paragraphs
        if paragraphs:
            sections.append(EvidenceSection(heading, tuple(paragraphs)))
            paragraphs = []

    main = root.find(".//main")
    for element in list(main) if main is not None else []:
        text = " ".join(" ".join(element.itertext()).split())
        if element.tag == "head":
            flush()
            heading = text or "Section"
        elif text:
            paragraphs.append(text)
    flush()

    rendered = "\n\n".join(
        f"## {section.heading}\n" + "\n\n".join(section.paragraphs)
        for section in sections
    )
    return rendered, tuple(sections)


def extract_evidence(
    article_url: str,
    feed_excerpt: str | None = None,
    *,
    client: httpx.Client | None = None,
) -> EvidenceText:
    """Extract bounded article text, or use a clearly labeled feed fallback.

    Network and extraction errors are retained as a short fallback reason when
    feed text is available; otherwise they are surfaced as ExtractionError.
    """
    owned_client = client is None
    session = client or httpx.Client(follow_redirects=True, timeout=PAGE_TIMEOUT_SECONDS)
    failure: str | None = None
    try:
        html, resolved_url = _download_html(session, article_url)
        text, sections = _extract_structured(html, resolved_url)
        if not text:
            text = trafilatura.extract(
                html,
                url=resolved_url,
                include_comments=False,
                include_tables=False,
                favor_precision=True,
            )
            sections = ()
        if text and text.strip():
            normalized = text.strip()
            return EvidenceText(
                text=normalized[:MAX_EVIDENCE_CHARS],
                provenance=EvidenceProvenance.ARTICLE_PAGE,
                evidence_url=resolved_url,
                truncated=len(normalized) > MAX_EVIDENCE_CHARS,
                sections=sections,
            )
        failure = "Article page returned HTML, but no main text was extracted."
    except (httpx.HTTPError, UnicodeError, ValueError) as error:
        failure = f"{type(error).__name__}: {error}"
    finally:
        if owned_client:
            session.close()

    normalized_fallback = _feed_text(feed_excerpt)
    fallback = normalized_fallback[:MAX_EVIDENCE_CHARS]
    if fallback:
        return EvidenceText(
            text=fallback,
            provenance=EvidenceProvenance.FEED_EXCERPT,
            evidence_url=None,
            fallback_reason=failure,
            truncated=len(normalized_fallback) > MAX_EVIDENCE_CHARS,
        )
    raise ExtractionError(failure or "No article text or feed excerpt was available.")
