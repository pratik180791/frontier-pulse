"""Deterministic selection of bounded evidence passages from article sections."""

from dataclasses import dataclass
import re

from frontier_pulse.extraction import EvidenceSection, EvidenceText

_TOKEN = re.compile(r"[a-z0-9]+")
_STOP_WORDS = {
    "about", "after", "also", "and", "are", "from", "into", "its", "that",
    "the", "their", "there", "this", "through", "using", "were", "what",
    "when", "which", "with", "would",
}
_HEADING_SIGNALS = (
    "benchmark", "conclusion", "impact", "implementation", "lesson",
    "limit", "outcome", "performance", "result", "trade-off", "verif",
)


@dataclass(frozen=True)
class _Passage:
    section_index: int
    paragraph_index: int
    heading: str
    text: str
    score: int


def _tokens(text: str) -> set[str]:
    return {
        token for token in _TOKEN.findall(text.lower())
        if len(token) > 2 and token not in _STOP_WORDS
    }


def _score_passage(
    section: EvidenceSection,
    paragraph: str,
    title_tokens: set[str],
    paragraph_index: int,
) -> int:
    heading_tokens = _tokens(section.heading)
    paragraph_tokens = _tokens(paragraph)
    score = 4 * len(title_tokens & paragraph_tokens)
    score += 2 * len(title_tokens & heading_tokens)
    if any(signal in section.heading.lower() for signal in _HEADING_SIGNALS):
        score += 4
    if re.search(r"\d+(?:\.\d+)?\s*%", paragraph):
        score += 2
    if paragraph_index == 0:
        score += 1
    return score


def select_evidence(
    evidence: EvidenceText,
    *,
    title: str,
    max_chars: int = 4_000,
) -> EvidenceText:
    """Select whole relevant passages while retaining headings and provenance.

    If no section structure is available, the bounded prefix is retained and
    labeled accordingly. This is a deterministic baseline, not semantic search.
    """
    if max_chars <= 0:
        raise ValueError("max_chars must be positive.")
    if len(evidence.text) <= max_chars:
        return evidence
    if not evidence.sections:
        return EvidenceText(
            text=evidence.text[:max_chars],
            provenance=evidence.provenance,
            evidence_url=evidence.evidence_url,
            fallback_reason=evidence.fallback_reason,
            truncated=True,
            selection_note="No section structure; used bounded prefix.",
        )

    title_tokens = _tokens(title)
    passages = [
        _Passage(
            section_index=section_index,
            paragraph_index=paragraph_index,
            heading=section.heading,
            text=paragraph,
            score=_score_passage(section, paragraph, title_tokens, paragraph_index),
        )
        for section_index, section in enumerate(evidence.sections)
        for paragraph_index, paragraph in enumerate(section.paragraphs)
        if paragraph.strip()
    ]
    passages.sort(key=lambda passage: (-passage.score, passage.section_index, passage.paragraph_index))
    strongest_score = passages[0].score if passages else 0
    minimum_score = max(2, strongest_score // 3)

    selected: list[_Passage] = []
    used_chars = 0
    used_headings: set[int] = set()
    for passage in passages:
        if passage.score < minimum_score:
            continue
        heading_cost = len(passage.heading) + 5 if passage.section_index not in used_headings else 0
        separator_cost = 2 if selected else 0
        available = max_chars - used_chars - heading_cost - separator_cost
        if available <= 0 or len(passage.text) > available:
            continue
        text = passage.text
        selected.append(_Passage(
            passage.section_index,
            passage.paragraph_index,
            passage.heading,
            text,
            passage.score,
        ))
        used_chars += heading_cost + separator_cost + len(text)
        used_headings.add(passage.section_index)
        if used_chars >= max_chars:
            break

    selected.sort(key=lambda passage: (passage.section_index, passage.paragraph_index))
    rendered: list[str] = []
    last_section = -1
    for passage in selected:
        if passage.section_index != last_section:
            rendered.append(f"## {passage.heading}")
            last_section = passage.section_index
        rendered.append(passage.text)

    if not selected:
        return EvidenceText(
            text=evidence.text[:max_chars],
            provenance=evidence.provenance,
            evidence_url=evidence.evidence_url,
            fallback_reason=evidence.fallback_reason,
            truncated=True,
            sections=evidence.sections,
            selection_note="No passages selected; used bounded prefix.",
        )

    return EvidenceText(
        text="\n\n".join(rendered),
        provenance=evidence.provenance,
        evidence_url=evidence.evidence_url,
        fallback_reason=evidence.fallback_reason,
        truncated=True,
        sections=evidence.sections,
        selection_note=f"Selected {len(selected)} passages across {len(used_headings)} sections by title/heading/metric cues.",
    )
