# Frontier Pulse

See [DESIGN.md](DESIGN.md) for component contracts and recovery design, and [ROADMAP.md](ROADMAP.md) for the collaborative learning sequence and acceptance gates. The four-week schedule is a prototype target; full learning scope may take longer. Weekly synthesis follows a reliable daily digest.

## Vision

Frontier Pulse is a private, personalized engineering intelligence platform that monitors leading engineering and research publications, finds substantive developments, and explains what a senior distributed-systems engineer can learn or apply from them while moving toward Staff or Engineering Lead responsibilities.

It should answer:

1. What are frontier teams building?
2. How are they building it?
3. What can I learn or apply from it?

## MVP outcomes

- A weekday digest of up to five useful items, with original links, concise summaries, technical takeaways, and career relevance. Quiet days should not be padded with filler.
- A local searchable feed with topic filters, bookmarks, dismissals, article history, and explicit feedback.
- A weekly synthesis of recurring architectural patterns, emerging tools, and one practical experiment.
- Personalization that favors technical depth and concrete implementation details over popularity or marketing.

Initial targets: at least 15 working sources; no duplicate digest items; at least four of five items rated useful on typical reading days; every factual summary linked to its source; manually audit 20 summaries; keep daily reading under 10 minutes and development near five hours per week.

## User interests

Initial profile: agentic AI, distributed systems, system design, AI infrastructure, healthcare interoperability, and engineering leadership. Prefer implementations, benchmarks, trade-offs, and lessons. Downrank generic announcements and promotional content.

## MVP boundaries

This is a local-first personal tool. The MVP excludes a public newsletter, monetization, model training, Kubernetes, autonomous web agents, and employer data. Cloud inference is optional only after an explicit privacy and budget decision.

## Architecture

```text
Source registry
  -> fetch and extract
  -> normalize and deduplicate
  -> deterministic filtering and ranking
  -> local model summarization
  -> SQLite persistence and FTS5 search
  -> local web feed and/or email digest
```

Keep the stages independently testable in a single Python application.

### Runtime and components

- Python 3.12, `uv`, Git, and pytest.
- Native Apple Silicon inference through Ollama. Select an exact model after checking memory and benchmarking; MLX can be evaluated later.
- HTTPX, feedparser, and Trafilatura for collection and extraction. Prefer RSS/Atom, then official APIs or sitemaps, then permitted HTML extraction.
- SQLite with FTS5 initially; local embeddings only when semantic ranking is introduced and shown to help.
- Streamlit for the MVP interface. Add FastAPI only when a separate client or API becomes useful.
- Jinja2 for email rendering, Gmail API with minimum send scope, Keychain for credentials, and `launchd` for local scheduling.

### Data model direction

- `sources`: identity, URL, type, enabled state, and last successful fetch.
- `articles`: source, canonical URL, publication/fetch timestamps, content hash, and extracted text.
- `analyses`: article, model, prompt version, topics, score, summary, and evidence.
- `feedback`: article, rating, and user action.
- `digests`: date, selected article IDs, status, and sent time. Track delivery attempts separately.

Enforce unique canonical article URLs and one digest per date. Preserve a durable delivery ledger to avoid duplicate sends.

## Collection and trust

Candidate sources include official publications from OpenAI, Anthropic, Google DeepMind, Hugging Face, NVIDIA, vLLM, PyTorch, Uber, Netflix, Cloudflare, Meta, Databricks, Confluent, Stripe, Airbnb, Microsoft Research, Google Research, and public technical material from Tempus. These are candidates, not verified RSS endpoints; validate feed availability, terms, and access before enabling each adapter.

Use conditional requests, bounded concurrency, timeouts, and backoff. Respect robots directives and terms; do not bypass paywalls. Store canonical URLs, timestamps, hashes, and limited extracted text for private use. Link back to originals and track source health.

Treat source text as untrusted data. Ignore embedded instructions, disable tool execution during summarization, validate structured output, and sanitize HTML. Never include PHI, proprietary code, or employer logs.

## Ranking and AI quality

Apply deterministic filtering before inference: remove stale, duplicate, or inaccessible items. Rank by topic relevance, technical depth, novelty, and recency; use source diversity during selection. Initial heuristic weights are 40% relevance, 25% depth, 20% novelty, and 15% recency. These are tunable scores, not probabilities.

Summaries should include the original title, publisher, publication date, URL, topics, two-sentence summary, what was built, how it works, key trade-off or limitation, relevance to engineering work, a learning question, and supporting excerpts or section references. Flag uncertainty when evidence is incomplete. Do not infer implementation details from a headline.

Build a labeled set of 30–50 articles when evaluation begins. Compare precision@5, duplicate rate, summary factuality, latency, and memory use across ranking and model versions. Start with keywords before comparing embeddings against manually labeled articles.

## Operations and growth

The proposed delivery time is 6:30 AM Central on weekdays, with a Sunday weekly synthesis; these are defaults to confirm, not commitments. The Mac must be awake and online for local collection and delivery. Use a last-run watermark and digest ledger to handle wake and retry behavior. Consider an always-on host only if reliability needs justify it.

The MVP cost target is no recurring paid infrastructure, using local models and an existing email account, subject to electricity, storage, and provider limits.

Career development beyond the MVP can include semantic retrieval, feedback-driven ranking, model comparisons, trend synthesis, an optional inference gateway, hybrid routing, durable execution, and observability. Add agents only for a defined research task with measurable benefit.

Useful portfolio evidence includes architecture decision records, reproducible benchmarks, evaluation results, failure-recovery tests, and a case study explaining trade-offs, all using public or synthetic data.
