# Frontier Pulse

A private, local-first engineering intelligence reader. Frontier Pulse collects
public technical articles, selects useful evidence, and uses a local model to
produce source-linked summaries and learning takeaways.

See [PROJECT.md](PROJECT.md) for product scope, [DESIGN.md](DESIGN.md) for
architecture, [ROADMAP.md](ROADMAP.md) for milestones, and
[PROGRESS.md](PROGRESS.md) for current status.

## Current status

The repository currently has a working RSS ingestion CLI, SQLite storage,
article extraction and evidence selection, and a local Ollama summarizer.
It does **not** yet have a web UI, Docker image, or Fly.io deployment.

## Draft MVP deployment target

The intended deployment pattern follows the HomeBrain Docker/Fly.io setup:

- Build one Python application image from a repository `Dockerfile`.
- Bind the app to `0.0.0.0` on the port configured in `fly.toml`.
- Use Fly.io HTTPS and a persistent volume mounted at `/data` for SQLite.
- Keep the database and other runtime data out of the image and Git.
- Deploy from the reviewed `main` branch after the feature PR is merged.

The Fly region, machine size, app port, and volume size must be chosen for
Frontier Pulse and measured usage; HomeBrain's values are examples, not defaults
to copy. The Docker/Fly target is a plan, not a claim that deployment is already
configured or running.

### Local model boundary

Ollama currently runs on the development Mac. `localhost` inside a Fly Machine
would refer to that Fly Machine, not the Mac. The draft deployment must not
silently depend on the developer's Ollama server or send article content to a
hosted model. Before enabling summarization in Fly, explicitly choose and
document where inference runs, its privacy implications, and its cost. Until
then, keep local inference local or leave deployed summarization disabled.

## Development and pull requests

Track MVP work in [GitHub Issues](https://github.com/pratik180791/frontier-pulse/issues),
grouped under the **Local MVP** and **Fly.io draft deployment** milestones. Keep
each issue small enough to have independently verifiable acceptance criteria.

Work on one issue, branch, and PR at a time:

1. Pick the next unblocked issue in milestone order and start from an up-to-date
   `main` branch.
2. Create a scoped branch that references the issue, such as
   `feat/7-persist-article-evidence` or `fix/NN-feed-timeout`.
3. Make focused changes and add or update tests.
4. Run `uv run --locked pytest -q` and any relevant smoke checks.
5. Open a PR that references and closes its issue, with the problem,
   implementation summary, test evidence, risks, and follow-up work. Keep
   unrelated work out of the PR.
6. Merge only after review and passing checks. Deploy separately from `main`.

Do not include secrets, local databases, model artifacts, or private data in a
branch, Docker image, or PR.

## Local development

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked frontier-pulse
```

The default CLI fetches the Hugging Face blog RSS feed and writes to the
Git-ignored `data/frontier-pulse.sqlite3` database. Local inference uses Ollama;
see `src/frontier_pulse/summarize.py` for the current model and request boundary.
