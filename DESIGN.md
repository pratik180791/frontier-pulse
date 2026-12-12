# Frontier Pulse high-level design

## Boundaries and data flow

One user, one local Python application, one SQLite database, and a separate Ollama process. Public feeds/pages are external read dependencies. Gmail becomes an external write dependency after digest quality is established. CLI, Streamlit, and launchd invoke the same application functions.

```mermaid
flowchart TD
    Sources[Public feeds and permitted article pages] --> Ingest[Fetch, parse, normalize, deduplicate]
    Config[Sources and interests] --> Ingest
    Ingest --> DB[(SQLite and FTS5)]
    DB --> Rank[Eligibility and ranking]
    Rank --> Analyze[Bounded evidence and output validation]
    Analyze <--> Model[Local Ollama]
    Analyze --> DB
    DB --> Digest[Freeze selection and render snapshot]
    Digest --> Preview[Markdown and HTML preview]
    Preview --> Send[Delivery ledger and Gmail adapter]
    UI[Streamlit and feedback] <--> DB
```

## Component contracts

| Component | Input | Output | Failure behavior |
| --- | --- | --- | --- |
| Registry | Source configuration | Valid enabled sources | Reject invalid configuration before a run |
| Fetch/parse | Feed URL and validators | Entries or unchanged result | Per-source timeout/failure; continue other sources |
| Normalize/store | Parsed entries | Article IDs and counts | Skip invalid entries visibly; fail stage on storage errors |
| Extract | Article URL or feed excerpt | Text and evidence provenance | Labeled excerpt fallback or omit; never imply unavailable full text |
| Rank | Eligible records and interest version | Scores and selection reasons | Reproducible for fixed inputs |
| Analyze | Bounded evidence, model, prompt version | Validated result or failure | Bounded retry; invalid output is not success |
| Assemble/render | Eligible analyses and digest date | Persisted selection and snapshot | Explicit empty result when nothing qualifies |
| Deliver | Snapshot and recipient | Sent, failed, or unknown attempt | Ambiguity blocks automatic resend |

Begin with typed records and ordinary functions. Isolate fetching, inference, and email behind small boundaries that can be replaced in focused tests. Avoid building a general plugin framework early.

### Evidence extraction contract

`extract_evidence()` attempts a bounded HTTP(S) article fetch (15-second timeout, redirects, 2 MB response cap) and main-text extraction. Its result labels evidence as `article_page` or `feed_excerpt`, records the resolved page URL when applicable, marks truncation, and includes a fallback reason if page extraction failed. Feed HTML fragments are reduced to visible text; scripts/styles are discarded. If neither article text nor a usable feed excerpt is available, extraction fails visibly. Summaries receive this typed evidence object and retain provenance; they must not imply feed excerpts are full article text.

Long article text is split into heading-based sections and paragraphs. `select_evidence()` deterministically ranks passages using title-token overlap, informative section headings, and explicit percentage figures, then selects whole passages up to the model input limit. When structure is unavailable, it uses a labeled bounded-prefix fallback. This is an explainable baseline, not semantic retrieval; retain the selection note and selected evidence so the choice is reviewable.

## Persistence direction

The initial SQLite learning slice uses an `articles` table with a unique URL and stores the feed's title and optional publication date. Each batch insert runs in one SQLite transaction: either all valid entries are inserted or the batch rolls back. A URL conflict is an idempotent skip. Evolve this table with versioned migrations before UI and delivery.

| Entity | Fields and constraints |
| --- | --- |
| sources | ID, unique configured URL, type, enabled, last success, ETag, Last-Modified |
| articles | ID, source ID, unique canonical URL, original URL, title, nullable publication time, fetched time, content hash, text, extraction status |
| analyses | Article ID, content hash, model identity, prompt/schema version, result, status; unique versioned analysis identity |
| feedback | Article ID, action, optional rating, timestamp; define current bookmark/dismiss state separately from rating events |
| digests | ID, kind, local date, timezone, status, rendered snapshot; unique kind/date for one user |
| digest_items | Digest ID, article/analysis IDs, position; unique article per digest |
| delivery_attempts | Digest ID, attempt ID, timestamps, outcome, provider ID when available, error category |
| runs | Run ID, stage, timestamps, counts, outcome; source details can start in structured logs |

Store event timestamps in UTC; use America/Chicago explicitly for delivery dates and daylight saving. Missing publication dates remain unknown under a documented eligibility policy. Fetched time does not silently become publication time.

Preserve source evidence independently of generated output. JSON validation proves shape, not truth. Preserve analyses and rendered snapshots referenced by sent digests so reprocessing does not rewrite delivery history.

## Orchestration and recovery

Fetch and persist first. Ranking and inference consume durable records, allowing model outages to recover without refetching. Start sequentially with explicit limits; add bounded concurrent fetches after correctness. Begin with one inference request at a time.

Skip successful analyses matching article content, model identity, and prompt/schema version. Changed inputs create a new analysis identity. Persist explicit failures and retry under a bounded policy. This provides resumability without an agent framework or broker.

Proposed delivery states: `draft -> ready -> sending -> sent`, plus `failed` for known failures and `unknown` for ambiguous outcomes. Persist intent before calling Gmail. Interrupted sending becomes unknown on restart. Reconcile available provider evidence before retrying. Local uniqueness prevents duplicate intent but cannot guarantee exactly-once email across a network boundary.

## Ranking and evidence flow

1. Filter disabled, duplicate, unavailable, and stale items under the chosen policy.
2. Compute explainable keyword scores against versioned interests.
3. Select a bounded candidate pool with source diversity.
4. Summarize available evidence with explicit excerpt/full-text provenance and input limits.
5. Validate shape and evidence references; flag insufficient support.
6. Freeze up to five qualified items before rendering or delivery.

Keep URLs and metadata controlled by application code. Do not summarize the entire corpus by default; measure selection misses before expanding inference work.

## Local model boundary

The summarizer is a replaceable application boundary, not an agent. It sends one bounded excerpt to Ollama's local chat API with no tools enabled and requests a fixed JSON shape. It validates required fields and requires the returned evidence quote to occur verbatim in the supplied excerpt. The application retains ownership of article title and URL. This check catches unsupported citations, not every hallucination; summaries still require evaluation against their source. Model name, prompt version, input length, and evidence-selection metadata accompany the result for reproducibility. Model unavailability or invalid output raises a stage error and must not undo ingestion. Default to Llama 3.2 3B at a 4,096-token context for practical local use; retain Qwen3.8 27B Q4_K_M as an explicitly selected comparison model on the 24 GB Mac.

## Decisions and trade-offs

| Choice | Reason | Revisit when |
| --- | --- | --- |
| Single application | Simple debugging, development, and transactions | Independent scaling/deployment becomes necessary |
| SQLite/FTS5 | Low operational burden and initial search | Measured concurrency or retrieval limits emerge |
| Explicit pipeline | Predictable steps, inspectable evidence, recovery | A bounded task requires dynamic tool selection |
| Keyword baseline | Explainable, inexpensive evaluation reference | Held-out evidence favors semantic retrieval |
| Local inference | Privacy control and no per-request API bill | Measured quality/latency falls short |
| Streamlit | Fast personal workflow and feedback | Required interactions outgrow its model |
| launchd | Native local scheduling | Sleeping laptop creates unacceptable availability |

## Repository evolution

```text
src/frontier_pulse/
  cli.py          # entry points and orchestration
  ingest.py       # fetch, parse, normalize
  store.py        # schema, migrations, persistence
  rank.py         # eligibility, scoring, selection
  summarize.py    # inference boundary and validation
  delivery.py     # rendering, ledger, Gmail boundary
app.py            # Streamlit entry point
config/           # sources and interests, no secrets
tests/            # behavior checks, public/synthetic fixtures
evals/            # labels, benchmark definitions, reviewed results
docs/decisions/   # consequential architecture choices
data/             # ignored database, previews, run artifacts
```

This is a destination. Begin with small scripts and refactor when the next milestone benefits.

## Verification and open decisions

Use fixture tests for parsing, normalization, ranking, and rendering; temporary SQLite databases for constraints and recovery; substitutes for model/email failure behavior. Live smoke checks verify feed access, installed model behavior, and explicitly authorized self-email delivery. Evaluate relevance and factuality separately from software correctness.

Decisions still open: verified feed endpoints, exact model/runtime versions, recency window, missing-date rules, evidence adequacy threshold, final email time/recipient, and missed-run behavior. Verify dependency compatibility before implementation. No need for embeddings or agents has yet been demonstrated.
