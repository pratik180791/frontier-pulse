# Frontier Pulse Progress

## Completed

- Installed native Apple Silicon Homebrew at `/opt/homebrew` and configured the login shell to select it. Installed native `ripgrep` for general development use.
- Installed native `uv` 0.13.12 and Python 3.15.2 (`macos-aarch64`); initialized the project with `uv init --python 3.15`.
- Verified `uv run python --version` selects Python 3.15.2 and creates the project `.venv`.
- Initialized Git in the project root and created `.gitignore`; verified `.venv/`, Python cache/bytecode, `.env`, `data/`, and `.DS_Store` match the ignore rules.
- Configured OpenCode to use the Ollama model `llama3.2:3b` by default; preserved the original OpenCode config as `~/.config/opencode/opencode.json.bak`.
- First local OpenCode/Ollama run succeeded: the UI reported `llama3.2:3b`, 9.5 seconds, and 34.2 tokens/second. The observed response included repeated JSON-like `skill` text, which is evidence that successful generation does not guarantee valid tool behavior.
- Resolved and installed `feedparser` and `httpx` with uv under Python 3.15.2; `pyproject.toml` and `uv.lock` now declare the ingestion dependencies.
- User reports Ollama is now served locally and has tried local inference through OpenCode.
- Expanded ROADMAP.md with end-to-end learning milestones, user-owned exercises, acceptance checks, and post-MVP adoption gates.
- Added DESIGN.md covering component contracts, persistence, evidence, recovery, and architectural trade-offs.
- Adopted coach mode for implementation sessions; core ingestion and ranking code remains for the user to implement with guidance.
- Verified the official Hugging Face blog RSS feed with the project's locked environment (Python 3.15.2 arm64, HTTPX 0.29.0, feedparser 6.0.14). It returned HTTP 200 and parsed as RSS 2.0 with `bozo=False` and 922 entries at the time of the check. The first three entries had titles, links, and publication dates.
- Implemented `fetch_entries()` in `src/frontier_pulse/ingest.py` and verified that it returns three records from the live feed. Synthetic checks confirmed that HTTP 503 raises before parsing, entries without links are skipped, and missing publication dates stay `None`.
- Added SQLite persistence in `src/frontier_pulse/store.py` with unique article URLs, atomic per-batch inserts, and duplicate skipping. Added a CLI that fetches the default Hugging Face feed into the ignored `data/frontier-pulse.sqlite3` database, plus tests for idempotent reruns and rollback on a failed batch. End-to-end live runs reported `Found 3; inserted 3; skipped 0`, then `Found 3; inserted 0; skipped 3`. Verified the database path is ignored by Git. `uv run --locked pytest -q` passes (2 tests).
- Added `src/frontier_pulse/summarize.py`, an isolated Ollama integration with tools disabled, a 4,000-character excerpt cap, 4,096-token model context, structured output validation, and a verbatim evidence-quote check. Six unit tests pass using mocked HTTP for the model boundary.
- Upgraded Ollama from 0.40.19 to 0.40.21, pulled `qwen3.8:27b-q4_K_M` (about 17 GB on disk), and restarted Ollama as a Homebrew service. A live synthetic-excerpt smoke check succeeded in 91.13 seconds on the first run; Ollama reported 4,096 context and 8% CPU / 92% GPU. The summary kept the source's 20% p99 claim and stated uncertainty. This is a cold/single-request observation, not a model quality benchmark.
- Compared the same synthetic excerpt with `llama3.2:3b` at the same 4,096-token context: 3.44 seconds, 2.3 GB reported by `ollama ps`, and 100% GPU. Changed the summarizer's practical default back to Llama 3.2 3B; Qwen remains available for explicit comparison. This is a single sample, not a quality benchmark.
- Tested the summarizer on a 445-character excerpt from Anthropic's public Rust migration article. Llama 3.2 3B returned a structured summary with an exact supporting quote in 3.39 seconds. Manual review found a broader excerpt containing the article's unrelated "1,800 times" traffic-growth figure caused the model to incorrectly attribute that increase to the migration. The selected excerpt avoided that error. Prompt v2 now explicitly prohibits combining unrelated figures or making unstated causal claims, and scopes uncertainty to the supplied excerpt. This demonstrates that valid JSON and a matching quote do not by themselves guarantee a factually correct summary; source review remains necessary.
- Added `src/frontier_pulse/extraction.py` using Trafilatura for bounded HTML article extraction, explicit `article_page`/`feed_excerpt` provenance, visible-text fallback cleanup, and failure details. Feed entries now retain their optional summary. The summarizer accepts typed `EvidenceText` and returns provenance, evidence URL, fallback note, and truncation metadata. The 12-test suite passes across extraction, ingestion, summaries, and storage.
- Ran extraction against the requested Anthropic article. Trafilatura extracted 20,000 characters from the page; the summarizer consumed only the first 4,000 and produced a grounded process summary in 7.71 seconds. Its uncertainty said performance figures were absent from the excerpt, although they occur later in the article. This exposes the limitation of prefix truncation: evidence selection must target relevant article sections before we rely on generated summaries.
- Added section-preserving extraction and deterministic passage selection in `src/frontier_pulse/selection.py`. The selector scores whole paragraphs using title overlap, informative headings, and percentage figures; it retains provenance, marks selected evidence as truncated, and records a selection note. Added fixtures proving a relevant late Results passage is selected instead of a long irrelevant prefix. The full test suite passes (14 tests).
- Re-ran the requested article end-to-end: extracted 22,911 characters across 12 sections, selected 3,925 characters across four sections, and received a schema-valid summary in 4.58 seconds. It captured the 70% CPU and 20% time-to-first-token claims. However, the model still invented a generic generalizability caveat despite prompt v3 asking it not to. A verbatim quote and valid structure cannot validate all claims; this remains a quality/evaluation gate, not something solved by prompt wording alone.

- Read the Frontier Pulse Project Plan and its complete Day 1 implementation guide from the available project document.
- Confirmed the project checkout at `/Users/pratiktamhankar/practice/frontier-pulse` was empty and was not yet a Git repository.
- Inspected the Mac: Apple M5, 10-core CPU, 24 GB unified memory, arm64, macOS 27.2, and approximately 797 GiB available on the root volume.
- Confirmed Homebrew, `uv`, Git, and Xcode Command Line Tools are installed. The system `python3` is 3.9.6; `uv` can manage the project’s planned Python 3.12 runtime.
- Confirmed Ollama is not currently on PATH.
- Created the initial working principles, product/architecture overview, roadmap, and progress log.

## Decisions and assumptions

- Follow the plan’s local-first approach and avoid paid cloud services for the MVP.
- Use `uv`-managed Python 3.15.2 rather than the system Python 3.9.6; initial ingestion dependencies resolved successfully on 3.15.
- Start with the verified Hugging Face feed at `https://huggingface.co/blog/feed.xml`.
- Keep `data/` and local model artifacts out of Git.
- 6:30 AM Central weekday delivery and Sunday synthesis remain proposed defaults, not confirmed requirements.
- The initial checkout was empty; it now has context documents, a uv project, Git, ignore rules, and ingestion dependencies. It has not yet been committed.

## Current Day 1 status

Hardware inspection is complete. The project environment uses native Python 3.15.2 through `uv` and `.venv`. Native Homebrew and ripgrep are available. Git is initialized and ignore behavior was verified. The existing Intel Homebrew under `/usr/local` contains many unrelated developer tools; its package listing fails because its bundled Ruby cannot execute, so do not purge that installation wholesale. A uv-managed Intel Python 3.10 was removed, while old Intel packages and binaries remain for deliberate migration review. The `sysctl hw.memsize` command was blocked by the environment; memory was confirmed through System Profiler instead. Ollama and OpenCode are installed; a local generation succeeded. Ollama may need its server restarted with an increased context for Codex/OpenCode coding-agent requests.

## Next steps

1. Define the SQLite analysis record contract (article content hash, selected evidence and provenance, selection note, model, prompt/schema version, result, status, and bounded retry behavior). Decide which evidence fields belong on `articles` versus `analyses` before persisting model results.
2. Build a minimal web entry point and container image before configuring Fly.io; keep Fly summarization disabled until inference placement is explicitly decided.

- Inspected the HomeBrain deployment pattern: slim Python Docker image, application server bound on `0.0.0.0`, Fly HTTPS, and SQLite on a persistent `/data` volume. Do not copy its port or machine size without measuring Frontier Pulse. The HomeBrain checkout has pre-existing staged deletions and untracked replacements; it was inspected read-only.
- Updated this README with the proposed Docker/Fly target and local-Ollama boundary. Added a PR template and branch/PR workflow. Docker is not installed, and the existing Fly CLI is Intel-only. Installed native GitHub CLI 2.107.0, but its saved GitHub token is invalid; PR creation requires re-authentication. No deployment has been attempted.

## Learning journal

To fill in during the first run:

1. Where does ingestion fail, and how are failures isolated?
2. How does local inference latency change with excerpt length?
3. Does the model provide useful career relevance without inventing details?

Initial OpenCode smoke run: UI reported 9.5 seconds and 34.2 tokens/second. The response imitated a skill/tool call with repeated JSON-like text. Follow up by comparing plain-chat response quality with actual tool-call reliability; keep latency readings tied to the exact prompt and warm/cold state before treating them as benchmarks.

Ingestion baseline: HTTPX raised `HTTPStatusError` for a synthetic 503. Separately, feedparser returned a truthy `bozo` flag and no entries for truncated RSS. Check the HTTP status before parsing so an error response cannot be mistaken for an empty feed.

SQLite batch behavior: each call to `store_entries()` is one transaction. If a database constraint fails, SQLite rolls the batch back; URL conflicts are explicitly skipped. The CLI reports found, inserted, and skipped counts.

AI boundary baseline: Ollama serves both `llama3.2:3b` and `qwen3.8:27b-q4_K_M` locally. The summarizer defaults to Llama 3.2 3B, disables tools, caps input at 4,000 characters and context at 4,096 tokens, requests structured JSON, and rejects evidence quotes absent from the supplied excerpt. Qwen3.8 remains available via `summarize(..., model="qwen3.8:27b-q4_K_M")`; its first synthetic smoke check took 91.13 seconds versus 3.44 seconds for Llama on the same excerpt. A real public article excerpt exposed false causal attribution when an unrelated traffic-growth metric was included. Prompt v3 explicitly guards against this and generic uncertainty, but a later live summary still invented a generic caveat. Section-based evidence selection is now implemented; exact quotes and valid structure still do not replace factual review. The catalog's newer Qwen4 35B variant is about 37 GB and does not fit this 24 GB machine. These few requests are not a quality benchmark.
