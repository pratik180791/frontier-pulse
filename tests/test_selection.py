from frontier_pulse.extraction import (
    EvidenceProvenance,
    EvidenceSection,
    EvidenceText,
)
from frontier_pulse.selection import select_evidence


def test_selects_later_relevant_section_instead_of_long_prefix():
    filler = "General background about the company and its history. " * 25
    evidence = EvidenceText(
        text=filler + "Later benchmark: latency fell by 20%.",
        provenance=EvidenceProvenance.ARTICLE_PAGE,
        evidence_url="https://example.org/article",
        sections=(
            EvidenceSection("Background", (filler,)),
            EvidenceSection(
                "Results and performance",
                ("The Rust migration reduced p99 latency by 20% under moderate load.",),
            ),
        ),
    )

    selected = select_evidence(evidence, title="Migrating the API to Rust", max_chars=250)

    assert "Results and performance" in selected.text
    assert "reduced p99 latency by 20%" in selected.text
    assert "company and its history" not in selected.text
    assert len(selected.text) <= 250
    assert selected.truncated
    assert "title/heading/metric cues" in selected.selection_note
    assert selected.evidence_url == evidence.evidence_url
    assert selected.provenance is evidence.provenance


def test_uses_bounded_prefix_when_section_structure_is_unavailable():
    evidence = EvidenceText(
        text="feed " * 100,
        provenance=EvidenceProvenance.FEED_EXCERPT,
        evidence_url=None,
    )

    selected = select_evidence(evidence, title="Title", max_chars=50)

    assert len(selected.text) <= 50
    assert selected.text.startswith("feed")
    assert selected.selection_note == "No section structure; used bounded prefix."
    assert selected.provenance is EvidenceProvenance.FEED_EXCERPT
