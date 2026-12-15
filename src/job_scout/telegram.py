"""Telegram Bot API over plain HTTP — https://core.telegram.org/bots/api"""

import asyncio
from html import escape

import httpx

from job_scout.models import Job

API = "https://api.telegram.org/bot{token}/{method}"


class TelegramError(RuntimeError):
    pass


async def call(client: httpx.AsyncClient, token: str, method: str, **params: object) -> object:
    """One Bot API call. Retries once on 429 (rate limit) after the wait Telegram asks for."""
    url = API.format(token=token, method=method)
    for attempt in range(2):
        response = await client.post(url, json=params)
        data = response.json()
        if data.get("ok"):
            return data["result"]
        retry_after = (data.get("parameters") or {}).get("retry_after")
        if response.status_code == 429 and retry_after and attempt == 0:
            await asyncio.sleep(retry_after)
            continue
        # Never put the URL in the error: it contains the token.
        raise TelegramError(f"{method} failed: {data.get('error_code')} {data.get('description')}")
    raise AssertionError("unreachable")


def format_job(job: Job) -> str:
    """Short HTML message. Everything from the job is escaped: it's untrusted text."""
    lines = [f"<b>{escape(job.title)}</b>", escape(job.company)]
    where = job.location + (" · remote" if job.remote else "")
    if where:
        lines.append(f"📍 {escape(where)}")
    if job.salary:
        lines.append(f"💰 {escape(str(job.salary))}")
    lines.append(f'<a href="{escape(str(job.url))}">Open offer</a> · {escape(job.source)}')
    return "\n".join(lines)


async def notify(client: httpx.AsyncClient, token: str, chat_id: str, job: Job) -> None:
    await call(
        client,
        token,
        "sendMessage",
        chat_id=chat_id,
        text=format_job(job),
        parse_mode="HTML",
        link_preview_options={"is_disabled": True},
    )


async def recent_chats(client: httpx.AsyncClient, token: str) -> dict[str, str]:
    """chat_id → name of people who recently wrote to the bot (setup helper)."""
    updates = await call(client, token, "getUpdates")
    chats: dict[str, str] = {}
    for update in updates if isinstance(updates, list) else []:
        chat = (update.get("message") or {}).get("chat")
        if chat:
            name = " ".join(filter(None, [chat.get("first_name"), chat.get("last_name")]))
            chats[str(chat["id"])] = name or chat.get("title", "")
    return chats
