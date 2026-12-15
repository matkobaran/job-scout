# job-scout

> **Work in progress.** Jobs are collected, deduplicated, filtered per profile and sent to
> Telegram. LLM scoring against the CV is not built yet.

A personal job-search assistant. It regularly collects new job offers, filters them by
each person's criteria, asks an LLM to compare every promising offer with that person's CV,
and sends the best matches to their Telegram chat — with a fit score, matching and missing
skills, and what to emphasize in the application.

Works for any profession, not only IT.

## Status

| Part | State |
| --- | --- |
| Project skeleton, lint, tests, CI | done |
| Job sources + dedupe (SQLite) | done — StartupJobs.cz |
| Profiles + simple prefilter (city, keywords, salary) | done |
| Telegram notifications | done |
| CV understanding (LLM) | planned |
| Fit evaluation (LLM) | planned |
| Scheduled runs + evals | planned |

## Stack

Python 3.12 · uv · Pydantic v2 · httpx (async) · SQLite · OpenAI-compatible LLM API
(cloud or local Ollama) · Telegram Bot API · pytest · ruff · GitHub Actions.
No LLM frameworks — every prompt and parsing step is explicit.

## Job sources

Only sources that allow automated access (checked against their terms and robots.txt).

- [StartupJobs.cz](https://www.startupjobs.cz) — the public offers sitemap plus the
  schema.org `JobPosting` data on each offer page; only unseen offers, max 40 per run,
  1 request per second.

Sites whose terms forbid automated reading (e.g. jobs.cz, prace.cz, LinkedIn) are
not scraped.

## Privacy

CVs and personal profiles never enter the repo (`private/` and `profiles/*.yaml` are
gitignored). Point `LLM_BASE_URL` at a local [Ollama](https://ollama.com) server and the CV
never leaves your machine.

## Development

```bash
uv sync                  # create .venv and install dependencies
uv run job-scout fetch           # fetch sources, print new jobs
uv run job-scout run --dry-run   # fetch + filter per profile, print instead of sending
uv run job-scout run             # ... and send to Telegram
uv run job-scout chats           # chat ids of people who wrote to the bot
uv run job-scout ping            # test message to every profile's chat
uv run pytest            # tests
uv run ruff check .      # lint
uv run ruff format .     # format
```

Setup:
1. Copy `.env.example` to `.env`; create a bot with [@BotFather](https://t.me/BotFather) and
   put its token in `TELEGRAM_BOT_TOKEN`.
2. Each person sends `/start` to the bot; `uv run job-scout chats` prints their chat ids.
3. Copy `profiles/example.yaml` to `profiles/<name>.yaml` per person and fill it in.
4. `uv run job-scout ping`, then `uv run job-scout run --dry-run`, then `uv run job-scout run`.
5. Run it on a schedule (macOS launchd, also catches up after sleep):
   `scripts/schedule.sh install 3` (every 3 h) · `scripts/schedule.sh status` ·
   `scripts/schedule.sh uninstall`. Log: `data/job-scout.log`.
