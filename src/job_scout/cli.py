"""Command line: `job-scout fetch | run | chats | ping`."""

import argparse
import asyncio
import logging
import sqlite3
from datetime import UTC, datetime, timedelta

import httpx

from job_scout import db, telegram
from job_scout.http import make_client
from job_scout.models import Job
from job_scout.profiles import Profile, load_profiles, matches
from job_scout.settings import Settings
from job_scout.sources import SOURCES

log = logging.getLogger("job_scout")

# Only notify about jobs first seen recently, so a new/changed profile doesn't
# get flooded with old offers.
NOTIFY_WINDOW = timedelta(days=14)


async def fetch_all(
    client: httpx.AsyncClient, conn: sqlite3.Connection, only: str | None = None
) -> list[Job]:
    """Run every source, store what's new, return the new jobs. One broken source
    doesn't stop the others."""
    new: list[Job] = []
    for name, fetch in SOURCES.items():
        if only and name != only:
            continue
        try:
            jobs = await fetch(client, db.known_ids(conn, name))
        except httpx.HTTPError as exc:
            log.warning("source %s failed: %s", name, exc)
            continue
        fresh = db.store_new(conn, jobs)
        log.info("%s: %d fetched, %d new", name, len(jobs), len(fresh))
        new.extend(fresh)
    return new


def _print_job(job: Job) -> None:
    salary = f" | {job.salary}" if job.salary else ""
    print(f"- {job.title} — {job.company} ({job.location or '?'}{salary})\n  {job.url}")


async def cmd_fetch(settings: Settings, source: str | None) -> None:
    conn = db.connect(settings.db_path)
    async with make_client() as client:
        new = await fetch_all(client, conn, source)
    print(f"{len(new)} new jobs")
    for job in new:
        _print_job(job)


def _token(settings: Settings) -> str:
    if not settings.telegram_bot_token:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set (.env). See README → Setup.")
    return settings.telegram_bot_token.get_secret_value()


def _profiles(settings: Settings) -> list[Profile]:
    profiles = load_profiles(settings.profiles_dir)
    if not profiles:
        raise SystemExit(f"No profiles in {settings.profiles_dir}/ (copy example.yaml).")
    return profiles


async def cmd_run(settings: Settings, dry_run: bool) -> None:
    profiles = _profiles(settings)
    token = None if dry_run else _token(settings)

    conn = db.connect(settings.db_path)
    since = datetime.now(UTC) - NOTIFY_WINDOW
    async with make_client() as client:
        await fetch_all(client, conn)
        for profile in profiles:
            picked = [j for j in db.unnotified(conn, profile.name, since) if matches(profile, j)]
            picked = picked[: profile.max_messages_per_run]
            print(f"\n[{profile.name}] {len(picked)} matching jobs")
            for job in picked:
                _print_job(job)
                if token is None:
                    continue
                try:
                    await telegram.notify(client, token, profile.telegram_chat_id, job)
                except (telegram.TelegramError, httpx.HTTPError) as exc:
                    # Usually a wrong chat id or the person blocked the bot: skip this
                    # profile, keep the job unnotified, carry on with the others.
                    log.error("telegram to %s failed: %s", profile.name, exc)
                    break
                db.mark_notified(conn, job.id, profile.name)
                await asyncio.sleep(1)  # stay far below Telegram's per-chat limit


async def cmd_ping(settings: Settings) -> None:
    """Send a test message to every profile's chat."""
    token = _token(settings)
    async with make_client() as client:
        for profile in _profiles(settings):
            try:
                await telegram.call(
                    client,
                    token,
                    "sendMessage",
                    chat_id=profile.telegram_chat_id,
                    text=f"✅ job-scout is connected — profile “{profile.name}”.",
                )
                print(f"[{profile.name}] OK")
            except (telegram.TelegramError, httpx.HTTPError) as exc:
                print(f"[{profile.name}] FAILED: {exc}")


async def cmd_chats(settings: Settings) -> None:
    async with make_client() as client:
        chats = await telegram.recent_chats(client, _token(settings))
    if not chats:
        print("No messages yet — send /start to the bot from Telegram, then run this again.")
    for chat_id, name in chats.items():
        print(f"{chat_id}\t{name}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="job-scout", description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    p_fetch = sub.add_parser("fetch", help="fetch sources, store and print new jobs")
    p_fetch.add_argument("--source", choices=sorted(SOURCES))
    p_run = sub.add_parser("run", help="fetch, filter per profile, send to Telegram")
    p_run.add_argument("--dry-run", action="store_true", help="print instead of sending")
    sub.add_parser("chats", help="show chat ids of people who wrote to the bot")
    sub.add_parser("ping", help="send a test message to every profile's chat")

    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    # httpx logs every request URL at INFO — and Telegram URLs contain the bot token.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    settings = Settings()
    if args.command == "fetch":
        asyncio.run(cmd_fetch(settings, args.source))
    elif args.command == "run":
        asyncio.run(cmd_run(settings, args.dry_run))
    elif args.command == "chats":
        asyncio.run(cmd_chats(settings))
    elif args.command == "ping":
        asyncio.run(cmd_ping(settings))
