# Frontier Pulse Roadmap

The original four weekends at roughly five hours each are a prototype budget. For the full scope with learning exercises and evaluation, plan provisionally for 8–12 weeks at that pace, then re-estimate after the first two milestones. Acceptance gates determine progress; dates are not commitments. Weekly synthesis follows a reliable daily digest.

## Collaboration and session structure

Default to coach mode. You implement core behavior; the assistant explains unfamiliar concepts, reviews designs and code, provides hints, and helps debug. Full implementations are provided when requested.

Each 45–90 minute session follows this loop:

1. Choose one small outcome and review the previous result.
2. Discuss the concept, contract, failure behavior, and relevant trade-off.
3. You implement the exercise, with incremental hints when useful.
4. Run a focused check together and explain the observed behavior.
5. Record the result, decision, learning observation, and next exercise in PROGRESS.md.

Install dependencies when their milestone begins. Keep working increments small and reviewable.

## Detailed implementation sequence

### M0 — Reproducible foundation

**Learning:** environment isolation, dependency resolution, lockfiles, and system versus project Python.

**You implement:** initialize Git and a uv project with Python 3.12; create ignore rules and data directory; document setup. Add HTTPX and feedparser for ingestion, and pytest when the first behavior tests begin.

**Assistant support:** verify current dependency assumptions, explain generated files, and review repository boundaries.

**Acceptance:** project Python reports 3.12; dependencies import through uv; the lockfile can restore the environment; local data and secrets are ignored. Record versions and commit locally. Remote publication is a separate decision.

### M1 — One source through durable storage

**Learning:** adapter contracts, transactions, idempotency, and partial failure.

**You implement:** fetch one verified official feed with a timeout; parse entries into a small record; create SQLite storage with a unique URL constraint; report found/inserted/skipped counts. Add two sources after the first works.

**Acceptance:** real titles and original URLs exist in SQLite; an immediate rerun inserts no duplicate URLs; one failing source does not abort others. Use public feed fixtures for repeatable checks plus a live access check.

**Exercise:** explain what happens if ingestion stops between inserts. Choose and document per-source transaction behavior. Exact URL deduplication is sufficient initially.

### M2 — First local inference and useful digest

**Learning:** inference, quantization, context limits, and quality/latency/memory trade-offs.

**You implement:** verify Ollama setup and current model availability; try a small provisional model; send one bounded excerpt through the local HTTP interface; add keyword ranking and a Markdown digest with application-rendered URLs. Start with one item, then up to five.

**Acceptance:** local model responds; model failure does not lose articles; each item has its original link; compare every initial summary against the input and source. Label excerpt-only evidence and uncertainty.

**Exercise:** compare short and long excerpts with the same prompt. Record model identity, prompt version, input length, runtime, memory pressure, unsupported claims, and usefulness.

M0–M2 complete the original Day 1 slice, across multiple sessions if needed.

### M3 — Reliable collection and evidence

**Learning:** normalization, provenance, conditional HTTP, freshness, and retries.

**You implement:** source/interest configuration; stage modules; UTC date normalization with explicit missing-date handling; conservative canonicalization; content hashes; permitted extraction; source health and HTTP validators. Expand gradually toward 15 verified sources.

**Acceptance:** chosen tracking-parameter variants deduplicate while meaningful URL differences survive; malformed feeds/timeouts are isolated; missing dates follow a documented policy; evidence retains extraction provenance. Check retry bounds and unchanged responses with fixtures.

**Exercise:** find a canonicalization rule that would wrongly merge distinct articles. Explain why URL identity and content hashes solve different problems.

### M4 — Evaluated ranking and grounded analysis

**Learning:** precision@k, deterministic retrieval, structured output validation, prompt versioning, and evaluation bias.

**You implement:** freshness filters, explainable scores, diversity constraints, validated analysis records with evidence references, bounded inference retries, and versioned analysis reuse. Persist failures distinctly from successful output.

**Acceptance:** fewer than five qualifying items yield a smaller digest; scores explain selection; malformed output is rejected; weak evidence is flagged. Build 30–50 labeled articles over time and audit at least 20 summaries. Track usefulness, unsupported claims, duplicates, latency, and memory separately.

**Exercise:** compare two models on identical held-out inputs. Separate tuning articles from evaluation articles. Treat the initial scoring weights as hypotheses rather than calibrated probabilities.

### M5 — Personal feed and explicit feedback

**Learning:** UI/domain separation, FTS5 search, feedback semantics, and selection bias.

**You implement:** Streamlit list/detail views, topic filters, search, bookmarks, dismissals, and relevance ratings using existing pipeline/storage functions.

**Acceptance:** known search cases work; actions survive restart; UI refresh does not repeat ingestion or inference. Use the feed for three days and record ratings toward the four-of-five usefulness target.

**Exercise:** distinguish disliking an article from disliking a topic before changing weights automatically.

### M6 — Email and operations

**Learning:** OAuth scope, durable intent, ambiguous external effects, time zones, and recovery.

**You implement:** deterministic HTML/text rendering, preview, minimum necessary Gmail send scope, digest and attempt ledger, authorized self-send, then launchd scheduling. Confirm recipient and delivery time here.

**Acceptance:** rendering escapes untrusted text; one self-email succeeds; confirmed sends are not repeated; ambiguous timeouts require reconciliation before retry. Exercise failed authentication, interrupted runs, and missed schedules after sleep. Document recovery and avoid automatically sending a burst of stale digests.

**Exercise:** explain why a local database transaction cannot guarantee exactly-once email delivery across Gmail.

### M7 — Weekly synthesis and MVP review

**Learning:** cross-document grounding and evaluating patterns rather than isolated summaries.

**You implement:** weekly grouping of stored evidence, recurring patterns, and one practical experiment, with original citations.

**Acceptance:** trend claims link to supporting items; thin evidence is flagged; review value, source health, ratings, latency, and maintenance effort before expanding scope.

**Artifacts:** reviewed weekly report, short architecture decisions, benchmark/evaluation results, recovery runbook, and a portfolio case study explaining trade-offs using public or synthetic data.

## Post-MVP experiments and adoption gates

| Experiment | Learning | Adoption gate |
| --- | --- | --- |
| Local embeddings | Semantic retrieval, chunking, similarity | Better held-out relevance than keyword baseline at acceptable latency |
| Hybrid ranking | Combining lexical and semantic retrieval | Improvement over both individual baselines |
| MLX comparison | Local inference runtime behavior | Repeatable quality, latency, and memory measurements |
| Durable workflows | Checkpoints, retries, replay | A measured recovery problem beyond simple persisted stages |
| Bounded research agent | Tool contracts, budgets, traces, stopping | Defined task with measurable benefit over the fixed pipeline |
| Cloud routing/gateway | Routing, privacy, budgets | Demonstrated local limitation and explicit budget/privacy decision |

Start agent experiments on synthetic data with restricted read-only tools. Introduce queues, separate services, or Kubernetes only when workload/deployment evidence warrants them.

## Immediate next session

Begin M0: inspect `uv --version` and `uv python list --only-installed`; review what the output means, then initialize this existing project with Python 3.12 and Git. Review generated files and ignore rules before adding dependencies. The checklist below preserves the original prototype plan; the milestones above define our learning sequence.

## Day 1: first local vertical slice

**Goal:** Fetch public engineering feeds, store unique articles in SQLite, and print a source-linked digest from a repeatable local workflow.

- Inspect chip, memory, storage, developer tools, and Python environment.
- Create or initialize the private/local repository; use `uv` with Python 3.12.
- Install feedparser and HTTPX; create the initial project layout and ignore local data.
- Install Ollama and try a small quantized model after confirming available memory.
- Implement a small RSS ingestion script for three candidate feeds. Isolate failures and use a unique URL constraint.
- Implement a first digest with keyword ranking and excerpts. Keep URLs outside model-generated output and compare each summary with its source.
- Verify successful ingestion, idempotent reruns, local model response, source links, and a clean Git status. Record runtime and memory observations.

**Learning focus:** Feed ingestion failure modes, SQLite idempotency, local inference latency versus excerpt length, and evidence-grounded summarization.

**Not in this slice:** production newsletter guarantees, date normalization, full-text extraction, structured model enforcement, semantic embeddings, UI, Gmail delivery, or scheduling.

## Weekend 1: ingestion and storage

- Initialize repository, `uv` environment, SQLite schema, and source registry.
- Implement RSS adapter, canonicalization, and idempotent fetch.
- Validate 15 sources.
- **Exit:** CLI lists newest unique articles and reports per-source failures.

## Weekend 2: local intelligence

- Install Ollama and benchmark two models that fit available memory.
- Add topic filtering, ranking, structured summaries, and a small evaluation set.
- **Exit:** Generate a cited five-item Markdown digest and inspect 20 summaries.

## Weekend 3: personal feed

- Build a Streamlit feed with search, bookmarks, dismissals, and topic settings.
- Record feedback and compare ranking variants.
- **Exit:** Use the feed for three days and record relevance ratings.

## Weekend 4: delivery

- Render an HTML email, configure Gmail OAuth, send a test to yourself, add `launchd` scheduling, and maintain a delivery ledger.
- **Exit:** One scheduled digest succeeds, retry does not send duplicates, and manual recovery is documented.

## Later: only after MVP evidence

- Months 2–3: semantic retrieval, feedback-driven ranking, model comparisons, and weekly trend synthesis.
- Months 4–6: optional inference gateway, hybrid routing, durable execution, and observability.
- Introduce agents only when a defined task has measurable value. Consider always-on infrastructure only if local scheduling does not meet a demonstrated reliability need.
