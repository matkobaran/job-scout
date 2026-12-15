# job-scout

> **Work in progress.** Phase 0: project skeleton only — nothing useful runs yet.

A personal job-search assistant. It regularly collects new job offers, filters them by
each person's criteria, asks an LLM to compare every promising offer with that person's CV,
and sends the best matches to their Telegram chat — with a fit score, matching and missing
skills, and what to emphasize in the application.

Works for any profession, not only IT.

## Status

| Part | State |
| --- | --- |
| Project skeleton, lint, tests, CI | done |
| Job sources + dedupe | planned |
| Telegram notifications | planned |
| CV understanding (LLM) | planned |
| Fit evaluation (LLM) | planned |
| Scheduled runs + evals | planned |

## Stack

Python 3.12 · uv · Pydantic v2 · httpx (async) · SQLite · OpenAI-compatible LLM API
(cloud or local Ollama) · Telegram Bot API · pytest · ruff · GitHub Actions.
No LLM frameworks — every prompt and parsing step is explicit.

## Job sources

Only sources that allow automated access (checked against their terms and robots.txt).

- [Arbeitnow](https://www.arbeitnow.com) — jobs from the free public
  [Arbeitnow Job Board API](https://www.arbeitnow.com/blog/job-board-api).

## Privacy

CVs and personal profiles never enter the repo (`private/` and `profiles/*.yaml` are
gitignored). Point `LLM_BASE_URL` at a local [Ollama](https://ollama.com) server and the CV
never leaves your machine.

## Development

```bash
uv sync                  # create .venv and install dependencies
uv run job-scout         # run the CLI
uv run pytest            # tests
uv run ruff check .      # lint
uv run ruff format .     # format
```

Copy `.env.example` to `.env` and `profiles/example.yaml` to `profiles/<name>.yaml`.
